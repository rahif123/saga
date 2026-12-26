"""Telinga Tsumii: mendengar mik dan mengubah ucapan menjadi teks, seluruhnya di laptop.

Proses tersendiri, supaya memorinya kembali begitu mik dimatikan. Rekaman hanya ada di memori,
dan dibuang setelah menjadi teks.
  keluar (stdout): {"unduh": true} | {"siap": true} | {"bicara": true/false} | {"teks": "...", "lain": [tebakan lain]} | {"galat": "..."}
                   {"sela": true}   kamu bicara di tengah ucapannya | {"senyap": true}   miknya tidak mengirim suara apa pun
  masuk  (stdin) : {"bisu": true/false}   selama Tsumii bicara | {"mode": "panggil"/"bebas"} | {"obrolan": true}   dengarkan tanpa menyebut nama

Dalam mode "panggil" miknya terus menyala, tapi hanya ucapan yang menyebut namanya (dan obrolan sesudahnya) yang keluar
dari proses ini. Ucapan lain langsung dibuang di sini: tidak ditampilkan, tidak disimpan, tidak dikirim ke mana pun.

Yang keluar dari speaker ikut direkam (hanya di memori) lalu dikurangkan dari suara mik, seperti di aplikasi
telepon. Jadi dia tidak mendengar dirinya sendiri dan boleh disela. Tanpa peredam gema itu, telinganya ditutup
selama dia bicara.
"""
import collections
import json
import os
import queue
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MODEL = Path(__file__).resolve().parent.parent / ".model-telinga"
BESAR, KECIL = "large-v3-turbo", "small"        # untuk kartu grafis NVIDIA, dan untuk prosesor
TEBAKAN = 3
# Gaya bahasa yang diharapkan. Sengaja tanpa kata yang khas: kata di sini cenderung ikut "terdengar".
CONTOH = " {nama}, bentar ya. Kayaknya udah, tapi nggak tau deh. Gimana menurut kamu?"
LAJU = 16000
POTONG = 480                    # 30 milidetik
AWAL = 10                       # potongan sebelum suara terdeteksi, supaya suku kata pertama tidak hilang
MULAI = 4                       # potongan keras berturut-turut (120 md) baru dianggap bicara
JEDA = 8                        # 0,24 detik diam: mulai menerjemahkan, siapa tahu kalimatnya memang sudah selesai
HENING = 24                     # 0,7 detik diam berarti kalimatnya selesai
TERPENDEK = 9                   # kurang dari ini cuma ketukan atau batuk
TERPANJANG = 20 * LAJU // POTONG
SELA = 10                       # potongan bersuara (0,3 detik) sebelum dianggap menyela; harus tegas supaya dia tidak berhenti sendiri
ISTIRAHAT = 60                  # detik sepi dalam mode panggil sebelum kartu grafisnya dilepas
LANTAI = .0012                  # suara yang lebih pelan dari ini tidak pernah dianggap bicara

# Whisper mengarang kalimat penutup video saat hanya mendengar derau.
KARANGAN = re.compile(r"(terima kasih (telah|sudah) (menonton|menyaksikan)|sampai jumpa di (video|episode)|"
                      r"jangan lupa (like|subscribe)|subtitle by|amara\.org|^(sub|sulih) )", re.I)


# Namanya sering terdengar menempel atau berubah: "Eh Tsumii" -> "Esumi", "Halo Tsumii" -> "Halosumi".
MIRIP = {"tsumii": r"\w{0,5}?(?:ts|s|z)u+k?m+i+"}
SAPAAN = {"eh", "hei", "hey", "hai", "halo", "hallo", "helo", "hello", "oi", "oy", "woi", "woy", "hoi", "ya", "sini", "dong", "chan", "san"}


def _kata(teks):
    return re.findall(r"\w+", teks.lower())


def dipanggil(teks, nama):
    """Apakah kalimatnya ditujukan kepadanya? Namanya harus di awal atau di akhir; di tengah kalimat biasanya cuma salah dengar."""
    kata, pola = _kata(teks), MIRIP.get(nama.lower(), re.escape(nama.lower()))
    return any(re.fullmatch(pola, k) for k in (*kata[:2], *kata[-1:]))


def cuma_nama(teks, nama):
    """Hanya memanggil, belum bilang apa-apa."""
    return dipanggil(teks, nama) and sum(k not in SAPAAN for k in _kata(teks)) <= 1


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


class Penyela:
    """Apakah kamu sedang bicara di tengah ucapan Tsumii? Yang dinilai suara mik setelah gemanya dibuang."""
    LATIH = 80              # potongan: peredam gema perlu 2,4 detik suara speaker untuk mengenali ruangan

    def __init__(self):
        self.latih = 0
        self.sisa = LANTAI          # gema yang masih lolos
        self.hati = 1.0             # bertambah tiap kali ternyata salah dengar
        self.mulai()

    def mulai(self):
        """Tsumii baru mulai bicara."""
        self.keras = self.lama = 0
        self.terdengar = False

    def ambang(self):
        return max(LANTAI * 2, self.sisa * 4) * self.hati

    def dengar(self, bersih, speaker):
        """Keras suara mik yang sudah bersih dan keras speaker untuk satu potongan. True bila ada yang menyela."""
        self.lama += 1
        berbunyi = speaker > .002
        self.terdengar |= berbunyi
        self.latih += berbunyi
        lantang = bersih > self.ambang()
        if berbunyi:                # ditahan, supaya ucapanmu sendiri tidak dikira gema
            self.sisa += (min(bersih, self.sisa * 3) - self.sisa) * (.08 if not lantang else .01)
            self.sisa = max(self.sisa, LANTAI / 8)
        # Speakernya tidak terekam padahal dia sedang bicara: gemanya tidak bisa dibuang, jadi jangan percaya apa pun.
        if self.latih < self.LATIH or not self.terdengar and self.lama > 50:
            self.keras = 0
            return False
        self.keras = self.keras + 1 if lantang else max(0, self.keras - 1)
        return self.keras >= SELA

    def salah(self):
        self.hati = min(4., self.hati * 1.5)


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
    """Potongan suara masuk, kabar keluar. `tulis(daftar potongan)` mengubah ucapan menjadi beberapa tebakan teks, yang terbaik lebih dulu."""

    def __init__(self, tulis, kabari=kabari):
        self.tulis, self.kabari = tulis, kabari
        self.pemenggal = Pemenggal()
        self.kerja = ThreadPoolExecutor(1)
        self.dini = None                # (jumlah potongan bersuara saat dimulai, hasilnya nanti)
        self.menyela = False
        self.salah = lambda: None       # dipanggil bila sela tadi ternyata bukan ucapan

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

    def sela(self, potongan):
        """Ucapan sudah dimulai di tengah suara Tsumii; lanjutkan dari potongan yang sudah terdengar."""
        p = self.pemenggal
        p.ulang()
        p.bicara, p.isi, p.bersuara, self.menyela = True, list(potongan), SELA, True
        self.kabari(sela=True)
        self.kabari(bicara=True)

    def selesai(self, hasil):
        menyela, self.menyela = self.menyela, False
        if menyela and not hasil.exception() and not hasil.result():
            self.salah()
        if hasil.exception():
            self.kabari(galat=str(hasil.exception())[:200])
        elif hasil.result():
            teks, *lain = hasil.result()
            self.kabari(teks=teks, lain=lain)
        self.kabari(bicara=False)

    def lupakan(self):
        if self.pemenggal.bicara:
            self.kabari(bicara=False)
        self.pemenggal.ulang()
        self.dini = None
        self.menyela = False


class Penyimak:
    """Penjaga pintu: menentukan kabar mana dari Pendengar yang boleh keluar."""
    OBROLAN = 25            # detik sesudah dia selesai bicara, kamu masih boleh menjawab tanpa menyebut namanya

    def __init__(self, nama, mode="bebas", kabari=kabari, jam=time.monotonic):
        self.nama, self.mode, self.kirim, self.jam = nama, mode, kabari, jam
        self.sampai = 0.0
        self.sah = False            # ucapan yang sedang berjalan dimulai selagi obrolannya terbuka
        self.tampak = False         # sudah mengabarkan bahwa kamu sedang bicara

    @property
    def terbuka(self):
        return self.mode == "bebas" or self.jam() < self.sampai

    def buka(self):
        self.sampai = self.jam() + self.OBROLAN

    def bisu(self, nyala):
        """Tsumii mulai atau selesai bicara: waktu menjawab dihitung sejak dia selesai."""
        if self.jam() < self.sampai:
            self.buka()

    def kabari(self, **d):
        if "teks" in d:
            panggil = any(dipanggil(t, self.nama) for t in (d["teks"], *d.get("lain", ())))
            if not (self.sah or self.terbuka or panggil):
                return
            self.buka()
            self.kirim(**d, **({"dipanggil": True, "cuma": cuma_nama(d["teks"], self.nama)} if panggil else {}))
        elif "sela" in d:
            if self.terbuka:
                self.kirim(**d)
        elif "bicara" in d:
            if d["bicara"]:
                self.sah = self.tampak = self.terbuka
            if d["bicara"] and self.tampak or not d["bicara"] and self.tampak:
                self.kirim(**d)
            if not d["bicara"]:
                self.sah = self.tampak = False
        elif "galat" not in d or self.terbuka:
            self.kirim(**d)


def kartu_grafis():
    """Bisakah Whisper memakai kartu grafis? Perlu NVIDIA dan paket nvidia-cublas-cu12."""
    try:
        import ctranslate2
        import nvidia.cublas
        folder = Path(next(iter(nvidia.cublas.__path__))) / "bin"
        os.add_dll_directory(str(folder))
        os.environ["PATH"] = f"{folder};{os.environ['PATH']}"
        return ctranslate2.get_cuda_device_count() > 0
    except (ImportError, OSError, StopIteration):
        return False


def muat(model, nama):
    """Muat pengenal suara; kembalikan fungsi potongan -> daftar tebakan."""
    if model == "otomatis":
        if kartu_grafis():
            try:
                return _muat(BESAR, nama, "cuda")
            except Exception as e:      # driver lama, atau memori grafisnya sedang penuh oleh game
                print(f"[telinga] kartu grafis tidak bisa dipakai: {type(e).__name__}: {e}", file=sys.stderr)
        model = KECIL
    return _muat(model, nama, "cuda" if model.startswith("large") and kartu_grafis() else "cpu")


def _muat(model, nama, alat):
    import ctranslate2
    import numpy as np
    from faster_whisper import WhisperModel, download_model
    from faster_whisper.tokenizer import Tokenizer
    from faster_whisper.vad import get_speech_timestamps

    folder, cepat = MODEL / model, alat == "cuda"
    if not (folder / "model.bin").exists():
        kabari(unduh=1600 if model == BESAR else 460)
        download_model(model, output_dir=str(folder))
    otak = WhisperModel(str(folder), device=alat, compute_type="int8_float16" if cepat else "int8", cpu_threads=4)
    kata = Tokenizer(otak.hf_tokenizer, True, task="transcribe", language="id")
    awalan = [kata.sot_prev, *kata.encode(CONTOH.format(nama=nama)), *kata.sot_sequence, kata.no_timestamps]

    def dengarkan(suara):
        detik = len(suara) / LAJU
        ciri = otak.feature_extractor(suara, padding=160)
        # Whisper dilatih dengan jendela 30 detik, dan memendekkannya menambah salah dengar. Di prosesor jendela penuh
        # terlalu lambat, jadi di sana dipendekkan sampai 5 detik sesudah ucapan.
        lebar = 3000 if cepat else min(3000, int((detik + 5) * 50) * 2)
        ciri = np.pad(ciri[:, :lebar], ((0, 0), (0, max(0, lebar - ciri.shape[1])))).astype("f4")
        return otak.model.generate(
            ctranslate2.StorageView.from_array(np.ascontiguousarray(ciri[None])), [awalan], beam_size=5 if cepat else 1,
            num_hypotheses=TEBAKAN if cepat else 1, max_length=min(440, len(awalan) + 20 + int(detik * 9)),
            return_scores=True, return_no_speech_prob=True)[0]

    def istirahat():
        """Lepaskan memori kartu grafis (sekitar 860 MB); modelnya menunggu di memori biasa."""
        if cepat and otak.model.model_is_loaded:
            otak.model.unload_model(to_cpu=True)

    def siaga():
        if not otak.model.model_is_loaded:
            otak.model.load_model()                             # 0,2 detik

    def tulis(ucapan):
        siaga()
        suara = np.concatenate(ucapan)
        suara = suara * min(30., .5 / max(float(np.abs(suara).max()), 1e-6))       # mik laptop sering pelan
        if not get_speech_timestamps(suara):
            return []                                           # keras, tapi bukan suara orang
        r = dengarkan(suara)
        teks = [tanpa_ulangan(kata.decode(x)) for x in r.sequences_ids]
        if not layak(teks[0], r.scores[0], r.no_speech_prob):
            return []
        beda = {re.sub(r"\W+", " ", t).strip().lower(): t for t in reversed(teks) if t}       # tanda baca saja tidak dihitung beda
        return [teks[0], *(t for t in reversed(beda.values()) if t != teks[0])]

    get_speech_timestamps(np.zeros(LAJU, "f4"))         # pemanasan, supaya ucapan pertama tidak lambat
    dengarkan(np.zeros(LAJU, "f4"))
    tulis.istirahat, tulis.siaga = istirahat, siaga
    return tulis


def suara_orang(suara):
    """Benar-benar ucapan, bukan ketukan meja atau sisa bunyi speaker?"""
    import numpy as np
    from faster_whisper.vad import get_speech_timestamps
    suara = suara * min(30., .5 / max(float(np.abs(suara).max()), 1e-6))
    return sum(p["end"] - p["start"] for p in get_speech_timestamps(suara)) > LAJU * .15


def rekam_speaker(isi):
    """Rekam apa yang sedang keluar dari speaker. miniaudio bisa, tapi pembungkus Python-nya belum menyediakannya."""
    import miniaudio
    from miniaudio import ffi, lib

    class Speaker(miniaudio.CaptureDevice):
        def __init__(self):
            miniaudio.AbstractDevice.__init__(self)
            self.format, self.sample_width, self.nchannels = miniaudio.SampleFormat.SIGNED16, 2, 1
            self.sample_rate, self.buffersize_msec, self.callback_generator = LAJU, 20, None
            self._ffi_handle = ffi.new_handle(self)
            c = self._devconfig = lib.ma_device_config_init(lib.ma_device_type_loopback)
            c.sampleRate, c.periodSizeInMilliseconds, c.pUserData = LAJU, 20, self._ffi_handle
            c.capture.channels, c.capture.format = 1, self.format.value
            c.dataCallback, c.stopCallback = lib._internal_data_callback, lib._internal_stop_callback
            self._context = self._make_context([miniaudio.Backend.WASAPI], miniaudio.ThreadPriority.HIGHEST, "")
            if (galat := lib.ma_device_init(self._context, ffi.addressof(c), self._device)) != lib.MA_SUCCESS:
                raise OSError(f"speaker tidak bisa direkam ({galat})")

    alat = Speaker()
    alat.start(isi)
    return alat


class Peredam:
    """Mengurangkan suara speaker dari suara mik (WebRTC, seluruhnya di laptop)."""
    SEPULUH = LAJU // 100       # WebRTC bekerja per 10 milidetik

    def __init__(self):
        from livekit import rtc
        self.bingkai = lambda b: rtc.AudioFrame(b, LAJU, 1, self.SEPULUH)
        self.apm = rtc.AudioProcessingModule(echo_cancellation=True, noise_suppression=False, high_pass_filter=True, auto_gain_control=False)
        self.speaker = queue.Queue()
        self.sisa, self.selisih = b"", 0
        self.alat = rekam_speaker(self._alir())

    def _alir(self):
        isi = _alir_ke(self.speaker)
        next(isi)
        return isi

    def olah(self, potongan):
        """Satu potongan mik (bytes): kembalikan (yang sudah bersih, suara speaker pada saat yang sama)."""
        while True:
            try:
                self.sisa += self.speaker.get_nowait()
            except queue.Empty:
                break
        satu, bersih, keras = self.SEPULUH * 2, b"", b""
        self.selisih -= len(potongan)
        while len(self.sisa) >= satu:
            keras += self.sisa[:satu]
            self.apm.process_reverse_stream(self.bingkai(self.sisa[:satu]))
            self.sisa = self.sisa[satu:]
            self.selisih += satu
        # Windows tidak mengirim apa pun selagi tidak ada bunyi; isi dengan hening supaya keduanya tetap sejajar.
        while self.selisih < -LAJU * 2 // 5:
            self.apm.process_reverse_stream(self.bingkai(bytes(satu)))
            self.selisih += satu
        self.selisih = min(self.selisih, LAJU * 2 // 5)
        for i in range(0, len(potongan), satu):
            b = self.bingkai(potongan[i:i + satu])
            self.apm.process_stream(b)
            bersih += bytes(b.data)
        return bersih, keras

    def tutup(self):
        self.alat.close()


def _alir_ke(antre):
    while True:
        antre.put(bytes((yield)))


def utama(model, nama, mode="bebas", disela=True):
    import miniaudio
    import numpy as np

    penyimak = Penyimak(nama, mode)
    tulis = muat(model, nama)
    pendengar = Pendengar(tulis, penyimak.kabari)
    penyela, peredam = Penyela(), None
    pendengar.salah = penyela.salah
    if disela:
        try:
            peredam = Peredam()
        except Exception as e:      # pustakanya tidak terpasang, atau speakernya tidak bisa direkam
            print(f"[telinga] tidak bisa disela: {type(e).__name__}: {e}", file=sys.stderr)
    masuk, bisu, tamat = queue.Queue(), threading.Event(), threading.Event()

    def perintah():
        for baris in sys.stdin:
            try:
                d = json.loads(baris)
                if "bisu" in d:
                    (bisu.set if d["bisu"] else bisu.clear)()
                    penyimak.bisu(d["bisu"])
                if d.get("mode") in ("panggil", "bebas"):
                    penyimak.mode, penyimak.sampai = d["mode"], 0.0
                if d.get("obrolan"):
                    penyimak.buka()
            except (ValueError, TypeError):
                pass
        tamat.set()

    threading.Thread(target=perintah, daemon=True).start()
    mik = miniaudio.CaptureDevice(input_format=miniaudio.SampleFormat.SIGNED16, nchannels=1, sample_rate=LAJU, buffersize_msec=60)
    isi = _alir_ke(masuk)
    next(isi)
    mik.start(isi)
    kabari(siap=True)
    keras = lambda b: float(np.sqrt((b ** 2).mean())) if len(b) else 0.
    angka = lambda b: np.frombuffer(b, "<i2").astype("f4") / 32768
    sisa, tuli_sampai, senyap, sudah_senyap = b"", 0, 0, False
    terpakai, lepas = time.monotonic(), False       # kartu grafisnya dilepas selagi tidak ada yang bicara
    bicaranya, tadi = False, collections.deque(maxlen=60)      # selama Tsumii bicara; tadi = 1,8 detik suara mik terakhir
    while not tamat.is_set():
        try:
            sisa += masuk.get(timeout=.5)
        except queue.Empty:
            continue
        while len(sisa) >= POTONG * 2:
            mentah, sisa = sisa[:POTONG * 2], sisa[POTONG * 2:]
            # Mik yang dimatikan lewat tombol tetap "menyala" bagi Windows, tapi isinya nol semua.
            senyap = senyap + 1 if np.abs(np.frombuffer(mentah, "<i2").astype(int)).max() < 5 else 0
            if senyap > 5 * LAJU // POTONG and not sudah_senyap:
                sudah_senyap = True
                kabari(senyap=True)
            bersih, speaker = peredam.olah(mentah) if peredam else (mentah, b"")
            potongan = angka(bersih)
            rms = keras(potongan)
            if bisu.is_set() and not pendengar.menyela:
                if not bicaranya:
                    penyela.mulai()
                    pendengar.lupakan()
                    tadi.clear()
                bicaranya = True
                tuli_sampai = time.monotonic() + (.12 if peredam else .35)      # gema terakhir dari pengeras suara
                tadi.append(potongan)
                if peredam and penyela.dengar(rms, keras(angka(speaker))):
                    if suara_orang(np.concatenate(tadi)):
                        pendengar.sela(tadi)
                        bicaranya, tuli_sampai = False, 0
                    penyela.keras = SELA - 3            # belum yakin: periksa lagi sebentar lagi
                continue
            if not bisu.is_set():
                bicaranya = False
            if time.monotonic() < tuli_sampai:
                pendengar.lupakan()
                continue
            tadi_bicara = pendengar.pemenggal.bicara
            pendengar.dengar(potongan, rms)
            if pendengar.pemenggal.bicara:
                terpakai = time.monotonic()
                if lepas and not tadi_bicara:
                    lepas = False
                    pendengar.kerja.submit(tulis.siaga)         # dimuat lagi selagi kamu masih bicara
            elif not lepas and not penyimak.terbuka and time.monotonic() - terpakai > ISTIRAHAT:
                lepas = True
                pendengar.kerja.submit(tulis.istirahat)
    if peredam:
        peredam.tutup()
    mik.close()


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    try:
        utama(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:] != ["patuh"])
    except Exception as e:
        kabari(galat=f"{type(e).__name__}: {e}"[:200])
