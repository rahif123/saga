"""Telinga Tsumii: mendengar mik dan mengubah ucapan menjadi teks, seluruhnya di laptop.

Proses tersendiri, supaya memorinya kembali begitu mik dimatikan. Rekaman hanya ada di memori,
dan dibuang setelah menjadi teks.
  keluar (stdout): {"unduh": true} | {"siap": true} | {"bicara": true/false} | {"teks": "..."} | {"galat": "..."}
  masuk  (stdin) : {"bisu": true/false}   selama Tsumii bicara, supaya dia tidak mendengar dirinya sendiri
"""
import collections
import json
import queue
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MODEL = Path(__file__).resolve().parent.parent / ".model-telinga"
LAJU = 16000
POTONG = 480                    # 30 milidetik
AWAL = 10                       # potongan sebelum suara terdeteksi, supaya suku kata pertama tidak hilang
MULAI = 4                       # potongan keras berturut-turut (120 md) baru dianggap bicara
JEDA = 8                        # 0,24 detik diam: mulai menerjemahkan, siapa tahu kalimatnya memang sudah selesai
HENING = 24                     # 0,7 detik diam berarti kalimatnya selesai
TERPENDEK = 9                   # kurang dari ini cuma ketukan atau batuk
TERPANJANG = 20 * LAJU // POTONG
LANTAI = .0012                  # suara yang lebih pelan dari ini tidak pernah dianggap bicara

# Whisper mengarang kalimat penutup video saat hanya mendengar derau.
KARANGAN = re.compile(r"(terima kasih (telah|sudah) (menonton|menyaksikan)|sampai jumpa di (video|episode)|"
                      r"jangan lupa (like|subscribe)|subtitle by|amara\.org|^(sub|sulih) )", re.I)


class Pemenggal:
    """Memenggal aliran suara menjadi ucapan. Ambangnya mengikuti derau ruangan."""

    def __init__(self):
        self.derau = LANTAI
        self.ulang()

    def ulang(self):
        self.awal = collections.deque(maxlen=AWAL)
        self.isi = []
        self.keras = self.diam = self.bersuara = 0
        self.bicara = False

    def ambang(self):
        return max(LANTAI, self.derau * 3)

    def dengar(self, potongan, rms):
        """Kembalikan daftar potongan bila satu ucapan baru saja selesai."""
        lantang = rms > self.ambang() * (.6 if self.bicara else 1)
        if not self.bicara:
            # Derau turun cepat dan naik pelan, jadi ucapan tidak ikut dianggap derau.
            self.derau += (rms - self.derau) * (.2 if rms < self.derau else .01)
            self.awal.append(potongan)
            self.keras = self.keras + 1 if lantang else 0
            if self.keras >= MULAI:
                self.bicara, self.isi = True, list(self.awal)
                self.bersuara, self.diam = self.keras, 0
            return None
        self.isi.append(potongan)
        self.bersuara += lantang
        self.diam = 0 if lantang else self.diam + 1
        if self.diam < HENING and len(self.isi) < TERPANJANG:
            return None
        if len(self.isi) >= TERPANJANG:         # suara tanpa henti: kipas, musik; naikkan patokan deraunya
            self.derau = max(self.derau, rms * .5)
        isi, cukup = self.isi, self.bersuara >= TERPENDEK
        self.ulang()
        return isi if cukup else None


def layak(teks, yakin=0.0, kosong=0.0):
    """Buang hasil kosong, karangan, dan tebakan yang tidak meyakinkan."""
    huruf = re.sub(r"\W", "", teks)
    return len(huruf) >= 2 and yakin > -1.1 and kosong < .7 and not KARANGAN.search(teks)


def tanpa_ulangan(teks):
    """Whisper kadang mengulang kalimat pendek berkali-kali; sisakan satu."""
    hasil = []
    for k in re.findall(r"[^.!?]+[.!?]*", teks):
        if not hasil or re.sub(r"\W", "", k).lower() != re.sub(r"\W", "", hasil[-1]).lower():
            hasil.append(k)
    return "".join(hasil).strip()


def kabari(**data):
    print(json.dumps(data), flush=True)


class Pendengar:
    """Potongan suara masuk, kabar keluar. `tulis(daftar potongan)` mengubah ucapan menjadi teks."""

    def __init__(self, tulis, kabari=kabari):
        self.tulis, self.kabari = tulis, kabari
        self.pemenggal = Pemenggal()
        self.kerja = ThreadPoolExecutor(1)
        self.dini = None                # (jumlah potongan bersuara saat dimulai, hasilnya nanti)

    def dengar(self, potongan, rms):
        p = self.pemenggal
        tadi, bersuara = p.bicara, p.bersuara
        ucapan = p.dengar(potongan, rms)
        if p.bicara:
            if not tadi:
                self.kabari(bicara=True)
            if p.diam == JEDA and p.bersuara >= TERPENDEK and (self.dini is None or self.dini[1].done()):
                self.dini = p.bersuara, self.kerja.submit(self.tulis, list(p.isi))
        elif tadi:
            hasil, self.dini = self.dini, None
            if ucapan:
                # Terjemahan dini hanya sah kalau sesudahnya memang tidak ada ucapan lagi.
                sah = hasil and hasil[0] == bersuara
                (hasil[1] if sah else self.kerja.submit(self.tulis, ucapan)).add_done_callback(self.selesai)
            else:
                self.kabari(bicara=False)

    def selesai(self, hasil):
        if hasil.exception():
            self.kabari(galat=str(hasil.exception())[:200])
        elif hasil.result():
            self.kabari(teks=hasil.result())
        self.kabari(bicara=False)

    def lupakan(self):
        if self.pemenggal.bicara:
            self.kabari(bicara=False)
        self.pemenggal.ulang()
        self.dini = None


def muat(model, nama):
    """Muat pengenal suara; kembalikan fungsi potongan -> teks."""
    import ctranslate2
    import numpy as np
    from faster_whisper import WhisperModel, download_model
    from faster_whisper.tokenizer import Tokenizer
    from faster_whisper.vad import get_speech_timestamps

    folder = MODEL / model
    if not (folder / "model.bin").exists():
        kabari(unduh=True)
        download_model(model, output_dir=str(folder))
    otak = WhisperModel(str(folder), device="cpu", compute_type="int8", cpu_threads=4)
    kata = Tokenizer(otak.hf_tokenizer, True, task="transcribe", language="id")
    contoh = kata.encode(f" {nama}, aku lagi ngoding nih. Nggak apa-apa, bentar ya.")       # gaya bahasa yang diharapkan
    awalan = [kata.sot_prev, *contoh, *kata.sot_sequence, kata.no_timestamps]

    def tulis(ucapan):
        suara = np.concatenate(ucapan)
        suara = suara * min(30., .5 / max(float(np.abs(suara).max()), 1e-6))       # mik laptop sering pelan
        if not get_speech_timestamps(suara):
            return ""                                           # keras, tapi bukan suara orang
        # transcribe() bawaan selalu mengolah 30 detik. Mengolah sepanjang ucapannya saja sekitar lima kali lebih
        # cepat; sisipan hening 5 detik menjaga ketepatannya.
        detik = len(suara) / LAJU
        ciri = otak.feature_extractor(suara, padding=160)
        lebar = min(3000, int((detik + 5) * 50) * 2)
        ciri = np.pad(ciri[:, :lebar], ((0, 0), (0, max(0, lebar - ciri.shape[1])))).astype("f4")
        r = otak.model.generate(ctranslate2.StorageView.from_array(np.ascontiguousarray(ciri[None])), [awalan], beam_size=1,
                                max_length=min(440, len(awalan) + 20 + int(detik * 9)), return_scores=True, return_no_speech_prob=True)[0]
        teks = tanpa_ulangan(kata.decode(r.sequences_ids[0]))
        return teks if layak(teks, r.scores[0], r.no_speech_prob) else ""

    get_speech_timestamps(np.zeros(LAJU, "f4"))         # pemanasan, supaya ucapan pertama tidak lambat
    otak.encode(np.zeros((80, 800), "f4"))
    return tulis


def utama(model, nama):
    import miniaudio
    import numpy as np

    pendengar = Pendengar(muat(model, nama))
    masuk, bisu, tamat = queue.Queue(), threading.Event(), threading.Event()

    def perintah():
        for baris in sys.stdin:
            try:
                (bisu.set if json.loads(baris).get("bisu") else bisu.clear)()
            except (ValueError, AttributeError):
                pass
        tamat.set()

    def alir():
        while True:
            masuk.put(bytes((yield)))

    threading.Thread(target=perintah, daemon=True).start()
    mik = miniaudio.CaptureDevice(input_format=miniaudio.SampleFormat.SIGNED16, nchannels=1, sample_rate=LAJU, buffersize_msec=60)
    isi = alir()
    next(isi)
    mik.start(isi)
    kabari(siap=True)
    sisa, tuli_sampai = b"", 0
    while not tamat.is_set():
        try:
            sisa += masuk.get(timeout=.5)
        except queue.Empty:
            continue
        if bisu.is_set():
            tuli_sampai = time.monotonic() + .35        # gema terakhir dari pengeras suara
        if time.monotonic() < tuli_sampai:
            pendengar.lupakan()
            sisa = b""
        while len(sisa) >= POTONG * 2:
            potongan, sisa = np.frombuffer(sisa[:POTONG * 2], "<i2").astype("f4") / 32768, sisa[POTONG * 2:]
            pendengar.dengar(potongan, float(np.sqrt((potongan ** 2).mean())))
    mik.close()


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    try:
        utama(sys.argv[1], sys.argv[2])
    except Exception as e:
        kabari(galat=f"{type(e).__name__}: {e}"[:200])
