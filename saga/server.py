"""Server lokal Tsumii. Hanya mendengarkan di 127.0.0.1."""
import asyncio
import base64
import json
import os
import random
import re
import socket
import subprocess
import sys
import time
from datetime import datetime

from aiohttp import WSMsgType, web

from . import awal, diari, harian, lagu, pantau, permainan
from .akrab import TAHAP, Akrab
from .ingatan import HARI, MINTA_DIINGATKAN, Ingatan, tanpa_perintah, usulan
from .mesin import ikat_umur
from .niat import Niat
from .otak import AKAR, Otak, OtakGagal, baris_jadi, bingkai_layar, urai
from .laptop import Laptop
from .suara import SERUAN, Suara, baca_env, kalimat_jadi

PORT = int(os.environ.get("SAGA_PORT", 8765))
ASAL_SAH = {f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"}
# Tanpa batas ini numpy memesan sekitar 600 MB untuk puluhan utas yang tidak terpakai, di tiap proses.
HEMAT = {"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "4"}
DISENTUH = {"elus": "mengelus kepalamu", "goda": "mencolek-colek kamu bertubi-tubi", "pusing": "melemparmu sampai pusing",
            "jatuh": "menggeser atau menutup jendela yang sedang kamu duduki sampai kamu jatuh",
            "tolak": "mengelus kepalamu padahal kamu masih sebal", "intip": "memergokimu sedang mengintip dari tempat sembunyi"}
KEJADIAN_LAPTOP = {"tipis": "baterai laptopnya tinggal sedikit", "kritis": "baterai laptopnya hampir habis", "cabut": "chargernya dicabut", "colok": "chargernya dipasang",
                   "putus": "internetnya putus", "sambung": "internetnya tersambung lagi", "unduhan": "ada unduhan yang selesai", "usb": "dia mencolok USB"}
BANGUN = "(baru saja membangunkanmu)"
SUASANA = {"senang": "sedang senang karena diperlakukan baik; masih gengsi, tapi lebih lunak", "sebal": "masih sebal karena terus diganggu; jawab lebih ketus, dan luluh kalau dia minta maaf"}
SEBUT_JEPANG = " Di bagian Jepangnya, kegiatan dan angkanya juga dalam bahasa Jepang, misalnya: プログラミング三時間十分."
INANG_SAH = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}


def baca_setelan():
    s = json.loads((AKAR / "setelan.contoh.json").read_text("utf-8"))
    milik = AKAR / "setelan.json"
    if milik.exists():
        s.update(json.loads(milik.read_text("utf-8-sig")))
    return s


class Tsumii:
    def __init__(self, setelan):
        self.s = setelan
        self.buku = Ingatan(AKAR / os.environ.get("SAGA_INGATAN", ".ingatan.json"))
        self.harian = harian.Harian(AKAR / os.environ.get("SAGA_HARIAN", ".harian.json"))
        self.akrab = Akrab(AKAR / os.environ.get("SAGA_AKRAB", ".akrab.json"), kenal=bool(self.buku.d["obrolan"]))
        self.otak = Otak(setelan["model"], setelan["nama_pengguna"], setelan["nama_karakter"],
                         setelan["bahasa_suara"], self.buku, self.akrab.untuk_otak, self.akrab.contoh)
        self.diari = diari.Diari(AKAR / os.environ.get("SAGA_DIARI", ".diari.json"), self.harian, self.buku)
        self.menulis = None     # tugas menulis buku harian
        self.fokus = None
        self.niat = Niat(self.buku)
        self.dinyanyikan = []   # judul, yang terbaru di depan
        self.mau_nyanyi = None  # judul yang diminta dalam obrolan yang sedang berjalan
        self.baru_nyanyi = ""
        self.suara = Suara(setelan)
        self.pengamat = pantau.Pengamat(setelan["jeda_komentar_detik"], inisiatif=setelan["jeda_inisiatif_detik"])
        self.pengamat.kenangan, self.pengamat.lelucon = self.diari.kenangan, self.akrab.lelucon
        self.laptop = Laptop() if setelan["peka_laptop"] else None
        self.tertunda = []      # (kejadian laptop, kedaluwarsanya) yang menunggu dia selesai bicara
        self.kabar_lewat = []   # yang terjadi tanpa Claude, untuk diceritakan pada obrolan berikutnya
        self.suit = self.suit_habis = None
        self.klien = set()
        self.memantau = True
        self.aktivitas = None
        self.didengar = False   # pengguna sedang bicara ke mik
        self.tugas = None
        self.nomor = 0
        self.gumam_lalu = None
        self.badan = self.job = None    # proses badan di pojok layar
        self.subtitel = None    # proses subtitle melayang
        self.telinga = self.job_telinga = None  # proses pendengar mik
        self.mode_telinga = "mati"              # mati, panggil (menunggu namanya disebut), atau bebas
        self.disela = False     # ucapan terakhirnya dipotong lewat mik
        self.sentuhan = []      # yang terjadi pada badannya sejak obrolan terakhir
        self.seruan_lalu, self.seruan_pada, self.suasana = None, -1e9, None

    async def siarkan(self, data):
        for ws in list(self.klien):
            try:
                await ws.send_json(data)
            except (ConnectionError, RuntimeError):
                self.klien.discard(ws)

    async def munculkan_badan(self):
        self.badan = await asyncio.create_subprocess_exec(
            sys.executable, "-m", "saga.pojok", cwd=AKAR, env={**os.environ, **HEMAT, "SAGA_PORT": str(PORT),
                                                             "SAGA_PINTASAN": self.s["pintasan_mik"]},
            creationflags=0x08000000)
        self.job = ikat_umur(self.badan.pid)

    async def pasang_telinga(self, mode):
        """Mik hanya menyala atas permintaan pengguna, dan prosesnya benar-benar berakhir saat dimatikan."""
        hidup = self.telinga and self.telinga.returncode is None
        nyala, self.mode_telinga = mode != "mati", mode
        if nyala and hidup:
            await self.suruh_telinga(mode=mode)
            await self.siarkan({"jenis": "telinga", "keadaan": "siap", "mode": mode})
        elif nyala:
            self.telinga = await asyncio.create_subprocess_exec(
                sys.executable, "-m", "saga.telinga", self.s["model_telinga"], self.s["nama_karakter"], mode,
                *([] if self.s["bisa_disela"] else ["patuh"]), cwd=AKAR,
                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
                env={**os.environ, **HEMAT, "HF_HUB_DISABLE_TELEMETRY": "1"}, creationflags=0x08000000)
            self.job_telinga = ikat_umur(self.telinga.pid)
            await self.siarkan({"jenis": "telinga", "keadaan": "menyiapkan", "mode": mode})
            self.simak = asyncio.create_task(self._simak(self.telinga))
        elif hidup:
            self.telinga.stdin.close()
            self.telinga.terminate()

    async def _simak(self, proses):
        async for baris in proses.stdout:
            try:
                d = json.loads(baris)
            except ValueError:
                continue
            if "teks" in d:
                sela, self.disela = "menyela ucapanmu, " if self.disela else "", False
                if d.get("dipanggil"):
                    await self.siarkan({"jenis": "telinga", "keadaan": "dipanggil", "mode": self.mode_telinga})
                    if d.get("cuma") and self.mode_telinga == "panggil":
                        await self.potong()
                        await self.seru("panggil")
                        continue
                await self.siarkan({"jenis": "terdengar", "teks": d["teks"]})
                await self.tanggapi(d["teks"], f"Dia berkata ({sela}lewat mik, bisa salah dengar): {d['teks'][:1000]}"
                                  + (f"\n(Tebakan lain pengenal suaranya: {' / '.join(d['lain'])[:600]})" if d.get("lain") else ""))
            elif "sela" in d:
                self.disela = True
                await self.potong()
            elif "senyap" in d:
                await self.siarkan({"jenis": "telinga", "keadaan": "senyap"})
            elif "bicara" in d:
                self.didengar = d["bicara"]
                await self.siarkan({"jenis": "telinga", "keadaan": "bicara" if d["bicara"] else "siap", "mode": self.mode_telinga})
            elif "siap" in d or "unduh" in d:
                await self.siarkan({"jenis": "telinga", "keadaan": "siap" if "siap" in d else "mengunduh", "mb": d.get("unduh"), "mode": self.mode_telinga})
            elif "galat" in d:
                print(f"[telinga] {d['galat']}")
                await self.siarkan({"jenis": "telinga", "keadaan": "galat"})
        self.didengar = False
        if proses is self.telinga:
            self.mode_telinga = "mati"
            await self.siarkan({"jenis": "telinga", "keadaan": "mati", "mode": "mati"})

    async def suruh_telinga(self, **perintah):
        if self.telinga and self.telinga.returncode is None:
            try:
                self.telinga.stdin.write(json.dumps(perintah).encode() + b"\n")
                await self.telinga.stdin.drain()
            except (ConnectionError, OSError, RuntimeError):
                pass                # baru saja dimatikan

    async def tanggapi(self, teks, pesan):
        """Ucapan atau ketikan pengguna. Suit dan bola dijalankan program; sisanya untuk Claude."""
        if pisah := self.akrab.dari_ucapan(teks):
            self.kabar_lewat.append(f"(Kalian baru bertemu lagi sesudah {pisah} hari. Akui dengan gengsi bahwa kamu sadar, tanpa membuatnya merasa bersalah.)")
        if self.suit and (tangan := permainan.baca_tangan(teks)):
            return await self.adu_suit(tangan)
        if (apa := permainan.ajakan(teks)) in ("suit", "bola") and await self.mulai_main(apa):
            return
        self.mulai_bicara(pesan + self.akrab.isyarat(teks), dari_pengguna=True, lihat=pantau.minta_dilihat(teks))

    async def mulai_main(self, apa):
        """True bila permainannya dimulai."""
        if apa == "bola_selesai":
            if not self.didengar and (not self.tugas or self.tugas.done()):
                await self.seru(apa)
            return True
        if apa == "tebak":
            self.akrab.catat("main")
            await self.suruh_telinga(obrolan=True)
            self.mulai_bicara("Dia berkata: Main tebak-tebakan yuk! Kamu yang kasih teka-tekinya. (Pilih satu benda, hewan, atau makanan yang belum pernah kamu pakai, "
                              "beri dua petunjuk yang masuk akal dalam dua baris, jangan sebut jawabannya. Bukan plesetan kata. Sesudah itu nilai tebakannya dengan jujur.)", dari_pengguna=True)
            return True
        if apa not in ("suit", "bola") or not (self.badan and self.badan.returncode is None):
            return False
        await self.potong()
        self.buku.ditanggapi()
        self.pengamat.catat_dijawab()
        if apa == "suit":
            await self.buka_suit()
        else:
            self.akrab.catat("main")
            self.kabar_lewat.append("(Barusan kalian main lempar bola di layar.)")
            await self.siarkan({"jenis": "main", "apa": "bola"})
        await self.suruh_telinga(obrolan=True)
        await self.seru(apa)
        return True

    async def buka_suit(self, buka=True):
        self.suit, self.suit_habis = permainan.Suit() if buka else None, time.monotonic() + permainan.Suit.SABAR
        await self.siarkan({"jenis": "suit", "buka": buka})

    async def adu_suit(self, kamu):
        if not self.suit or kamu not in permainan.TANGAN:
            return
        aku, hasil = self.suit.tangan, self.suit.adu(kamu)
        self.buku.d["suit"] = skor = permainan.catat_skor(self.buku.d.get("suit"), hasil)
        self.akrab.catat("main")
        self.buku.obrolan(f"Kejadian: kalian main suit. Dia {kamu}, kamu {aku}.")
        self.kabar_lewat = [k for k in self.kabar_lewat if "suit" not in k] + [
            f"(Barusan kalian main suit; ronde terakhir dia {kamu}, kamu {aku}. Skor sejauh ini: dia menang {skor[0]}, kamu menang {skor[1]}, seri {skor[2]}.)"]
        self.pengamat.catat_dijawab()
        await self.potong()
        await self.siarkan({"jenis": "tangan", "aku": aku, "kamu": kamu, "hasil": hasil, "skor": skor})
        await self.seru(f"suit_{hasil}", f"{aku.capitalize()} lawan {kamu}. ")
        await self.buka_suit()          # ronde berikutnya; ditutup sendiri kalau kamu tidak memilih lagi

    async def periksa_laptop(self):
        """Baterai, charger, internet, unduhan: dijawab dengan rekaman, tanpa Claude."""
        kini = time.monotonic()
        self.tertunda += [(k, kini + 45) for k in self.laptop.periksa()]
        self.tertunda = [q for q in self.tertunda if q[1] > kini]
        if not self.tertunda or self.didengar or self.suit or self.tugas and not self.tugas.done() or kini - self.seruan_pada < 6:
            return
        apa = self.tertunda.pop(0)[0]
        if apa != "kritis" and (pantau.lama_diam() > 300 or self.fokus):
            return
        self.seruan_pada = kini
        self.kabar_lewat = [*self.kabar_lewat, f"(Tadi pukul {datetime.now():%H.%M}: {KEJADIAN_LAPTOP[apa]}.)"][-4:]
        await self.seru(apa)

    async def tulis_diari(self, tanggal):
        """Proses Claude tersendiri, supaya tidak ikut masuk ke obrolan dan tidak membuatmu menunggu."""
        otak = Otak(self.s["model"], self.s["nama_pengguna"], self.s["nama_karakter"], self.s["bahasa_suara"], hubungan=self.akrab.untuk_otak, contoh=self.akrab.contoh)
        otak.disegarkan = float("inf")          # sekali pakai: jangan menyiapkan sesi berikutnya
        try:
            teks = []
            await otak.pikir(self.diari.bahan(tanggal), teks.append)
            hasil = tanpa_perintah(teks[-1]) if teks else ""
            baris = [(j, i) for _, j, i in baris_jadi(hasil, True)[0]] if self.s["bahasa_suara"] == "ja" else [("", urai(hasil)[1])]
            print(f"[diari] {tanggal}: {'ditulis' if self.diari.tulis(tanggal, baris) else 'kosong'}")
        except OtakGagal as e:
            self.diari.gagal += 1
            print(f"[diari] {e}")
        finally:
            await otak.tutup()

    async def potong(self):
        if self.tugas and not self.tugas.done():
            self.tugas.cancel()
        await self.siarkan({"jenis": "diam"})

    async def tampilkan_subtitel(self, teks):
        if self.badan and self.badan.returncode is None:
            return                  # badan di pojok punya balon ucapannya sendiri
        if self.subtitel is None or self.subtitel.returncode is not None:
            if not teks:
                return
            self.subtitel = await asyncio.create_subprocess_exec(
                sys.executable, "-m", "saga.subtitel", stdin=asyncio.subprocess.PIPE, cwd=AKAR,
                creationflags=0x08000000 if os.name == "nt" else 0)
        try:
            self.subtitel.stdin.write(json.dumps({"teks": teks}).encode() + b"\n")
            await self.subtitel.stdin.drain()
        except (ConnectionError, OSError):
            self.subtitel = None

    def status(self):
        return {"jenis": "layar", "nama": self.s["nama_karakter"], "memantau": self.memantau,
                "aktivitas": self.aktivitas.untuk_layar() if self.aktivitas else None,
                "lama": int(self.pengamat.lama()), "fokus": self.fokus.sisa() if self.fokus else 0, "akrab": self.akrab.tahap}

    def mulai_fokus(self, menit, kerja=""):
        self.fokus = pantau.Fokus(menit, kerja[:80]) if menit else None

    async def tersentuh(self, apa, suasana=None):
        """Reaksi seketika dari rekaman, tanpa Claude. Dia baru membahasnya kalau kalian mengobrol sesudahnya."""
        if apa not in DISENTUH:
            return
        self.sentuhan, self.suasana = [*self.sentuhan, apa][-20:], suasana
        if apa in ("elus", "goda", "pusing"):
            self.akrab.catat("elus" if apa == "elus" else "usil")
        self.pengamat.hening_sejak = time.monotonic()
        if self.didengar or self.tugas and not self.tugas.done() or time.monotonic() - self.seruan_pada < 3:
            return
        self.seruan_pada = time.monotonic()
        await self.seru(apa)

    async def sapa(self, teks):
        """Baru dibangunkan. Kalau mesin suaranya masih menyala, pakai sapaan yang sudah direkam supaya tidak menunggu."""
        try:
            await asyncio.wait_for(self.suara.diperiksa.wait(), 10)
        except asyncio.TimeoutError:
            pass
        if self.suara.utama or self.suara.aivis.siap or not self.suara.seruan.get("aivis", {}).get("bangun"):
            return self.mulai_bicara(f"Dia berkata: {teks}", dari_pengguna=True)
        if not self.tugas or self.tugas.done():
            await self.seru("bangun")

    async def seru(self, apa, awalan=""):
        rekaman, tahap = self.suara.seruan.get(self.suara.sumber, {}), self.akrab.tahap
        pakai = [f"{apa}_kaku"] if tahap == 0 and f"{apa}_kaku" in SERUAN else [apa, f"{apa}_dekat"] if tahap >= 2 and f"{apa}_dekat" in SERUAN else [apa]
        ada = [x for a in pakai for x in rekaman.get(a, ())] or [(*x, None) for a in pakai for x in SERUAN[a]]
        ucapan, subtitle, ekspresi, mp3 = random.choice([x for x in ada if x[1] != self.seruan_lalu] or ada)
        self.seruan_lalu, self.nomor = subtitle, self.nomor + 1
        await self.siarkan({"jenis": "ucap", "id": self.nomor, "ekspresi": ekspresi, "kalimat": awalan + subtitle, "akhir": False,
                            "asli": ucapan if self.s["bahasa_suara"] == "ja" else None, "audio": base64.b64encode(mp3).decode() if mp3 else None})
        await self.siarkan({"jenis": "selesai", "id": self.nomor})

    async def nyanyi(self, cari=""):
        """Satu lagu, lalu malu-malu. Tanpa Claude; pengguna yang bicara langsung menghentikannya."""
        dipilih = await asyncio.to_thread(lambda: lagu.pilih(lagu.daftar(), self.dinyanyikan, cari))
        if not dipilih:
            return
        judul = dipilih["judul"]
        self.dinyanyikan = [judul, *(x for x in self.dinyanyikan if x != judul)]
        try:
            keras = lagu.LIRIH if self.telinga and self.telinga.returncode is None else lagu.KERAS
            audio, lama = await asyncio.to_thread(lagu.siapkan, dipilih, self.s["detik_lagu"], keras)
        except Exception as e:          # berkas milik pengguna bisa saja rusak
            print(f"[lagu] {type(e).__name__}: {e}")
            return
        self.nomor += 1
        await self.siarkan({"jenis": "ucap", "id": self.nomor, "ekspresi": "senyum", "kalimat": f"♪ {judul} ♪", "akhir": False, "asli": None,
                            "audio": base64.b64encode(audio).decode(), "lagu": {"kuat": lagu.KERAS / keras, "lirik": dipilih.get("lirik", []), "selesai": dipilih.get("selesai", lama)}})
        self.baru_nyanyi = judul
        self.buku.obrolan(f"Kejadian: kamu menyanyikan lagu \"{judul}\".")
        await asyncio.sleep(lama + .5)
        await self.seru("nyanyi")
        self.pengamat.catat_bicara()

    def mulai_nyanyi(self, cari="", diminta=False):
        """Mulai menyanyi bila tidak ada yang sedang bicara; permintaan pengguna boleh memotong."""
        sibuk = self.tugas and not self.tugas.done()
        if (sibuk or self.didengar) and not diminta:
            return False
        if sibuk:
            self.tugas.cancel()
        self.tugas = asyncio.create_task(self.nyanyi(cari))
        return True

    def rangkum(self, diminta=False):
        """Ceritakan kegiatan hari ini. Angkanya dihitung program; Claude hanya merangkai kalimatnya."""
        return self.mulai_bicara(
            f"<kejadian>{'Dia minta rangkuman harinya.' if diminta else 'Hari sudah malam, jadi kamu merangkum harinya tanpa diminta.'} "
            f"{self.harian.untuk_otak()} Sebut satu atau dua angka terbesarnya persis seperti di atas, bandingkan dengan kemarin kalau ada, "
            f"lalu puji atau tegur dengan gayamu. Paling banyak tiga baris.{self.s['bahasa_suara'] == 'ja' and SEBUT_JEPANG or ''}</kejadian>",
            cadangan=self.harian.untuk_otak(), sesudah=self.harian.tandai)

    def turuti(self, teks, pesan):
        """Jalankan usulan Claude yang lolos pemeriksaan; kembalikan kalimat konfirmasi untuk ditampilkan."""
        kabar, diingatkan = [], False
        for perintah, isi in usulan(teks):
            if perintah == "ingat":
                self.buku.catat(isi)
            elif perintah == "main":
                self.mau_main = isi.strip().lower()
            elif perintah == "lupa":
                berhasil = self.buku.lupakan(isi, pesan)
                if berhasil and re.search(r"\bsemua", isi, re.I):
                    self.diari.kosongkan()
                    self.akrab.kosongkan()
                    self.otak.segarkan()
                kabar.append("Sudah kulupakan." if berhasil else
                             "Belum ada yang kuhapus. Cek lewat klik kanan, Ingatan dan pengingat.")
            elif perintah == "pengingat":
                waktu, _, hal = isi.partition("|")
                if k := self.buku.ingatkan(waktu, hal):
                    kabar.append(k)
                    diingatkan = True
            elif perintah == "fokus":
                menit = re.match(r"\d{1,3}", isi)
                if menit and 1 <= int(menit[0]) <= 240:
                    self.mulai_fokus(int(menit[0]), isi.partition("|")[2].strip())
                    kabar.append(f"Mode fokus {menit[0]} menit dimulai")
                elif re.match(r"berhenti|selesai|stop", isi, re.I) and self.fokus:
                    self.mulai_fokus(0)
                    kabar.append("Mode fokus dihentikan")
            elif perintah == "niat":
                self.niat.pasang(isi)
            elif perintah == "panggilan":
                self.akrab.panggil(isi, pesan)
            elif perintah == "lelucon":
                self.akrab.lucu(isi)
            elif perintah == "nyanyi":
                self.mau_nyanyi = isi
        if MINTA_DIINGATKAN.search(pesan) and not diingatkan and "?" not in teks:
            kabar.append("Pengingatnya belum tercatat. Sebutkan jamnya, misalnya: ingetin aku makan jam 7 malam.")
        return ". ".join(kabar)

    async def bicara(self, pesan, bergumam=False, lihat=False, sesudah=None, cadangan=""):
        await self.siarkan({"jenis": "mikir", "pengguna": bergumam})
        pilihan = [g for g in self.suara.gumam.get(self.suara.sumber, ()) if g is not self.gumam_lalu]
        if bergumam and pilihan:
            self.gumam_lalu = random.choice(pilihan)
            ucapan, subtitle, mp3 = self.gumam_lalu
            await self.siarkan({"jenis": "gumam", "asli": ucapan, "kalimat": subtitle,
                                "audio": base64.b64encode(mp3).decode()})
        gambar = None
        if lihat:
            await self.siarkan({"jenis": "melihat"})
            gambar, alasan = await asyncio.to_thread(pantau.potret, self.s["aplikasi_rahasia"], self.s["kata_rahasia"])
            print(f"[lihat] {f'{len(gambar) // 1024} KB' if gambar else alasan}")
            pesan += "\n(Potret jendelanya terlampir.)" if gambar else f"\n(Tidak ada potret: {alasan}. Katakan itu.)"
        if self.sentuhan:
            hitung = ", ".join(f"{DISENTUH[x]} {self.sentuhan.count(x)} kali" for x in dict.fromkeys(self.sentuhan))
            pesan += f"\n(Sejak obrolan terakhir, dia sempat {hitung}. Singgung hanya kalau pas.)"
            if self.suasana in SUASANA:
                pesan += f"\n(Suasana hatimu {SUASANA[self.suasana]}.)"
            self.sentuhan = []
        if self.baru_nyanyi:
            pesan += f"\n(Barusan kamu menyanyikan lagu \"{self.baru_nyanyi}\".)"
            self.baru_nyanyi = ""
        if self.kabar_lewat:
            pesan += "\n" + "\n".join(self.kabar_lewat)
            self.kabar_lewat = []
        if bergumam and (dulu := self.diari.untuk_otak(pesan)):
            pesan += f"\n{dulu}"
        if bergumam and harian.MINTA.search(pesan):
            pesan += f"\n(Catatan program: {self.harian.untuk_otak()} Pakai angkanya persis.{self.s['bahasa_suara'] == 'ja' and SEBUT_JEPANG or ''})"
        self.mau_nyanyi = self.mau_main = None
        layar = bingkai_layar(self.aktivitas if self.memantau else None,
                              int(self.pengamat.lama() / 60), f"{datetime.now():%H:%M, tanggal %Y-%m-%d} ({HARI[datetime.now().weekday()]})")
        self.nomor += 1
        nomor, t0 = self.nomor, time.perf_counter()
        self.suara.siapkan()
        antre = asyncio.Queue()     # (ekspresi, ucapan, subtitle, tugas suara), None = habis
        semua, diproses = [], 0

        awalan = {}                 # suara yang dibuat sebelum subtitlenya selesai ditulis

        def buat_suara(ekspresi, ucapan):
            t = asyncio.create_task(self.suara.ucapkan(ucapan, ekspresi))
            semua.append(t)
            return t

        def masukkan(ekspresi, ucapan, subtitle):
            t = awalan.pop(ucapan, None) or buat_suara(ekspresi, ucapan)
            antre.put_nowait((ekspresi, ucapan, subtitle, t))

        def olah(teks, selesai=False):
            """Begitu satu kalimat utuh, suaranya langsung dibuat."""
            nonlocal diproses
            teks = tanpa_perintah(teks)
            if self.s["bahasa_suara"] == "ja":
                jadi, terpakai = baris_jadi(teks[diproses:], selesai)
                diproses += terpakai
                for ekspresi, ucapan, subtitle in jadi:
                    masukkan(ekspresi, ucapan, subtitle)
                jepang, pisah, _ = teks[diproses:].partition("||")
                if pisah:
                    ekspresi, ucapan = urai(jepang)
                    if ucapan and ucapan not in awalan:
                        awalan[ucapan] = buat_suara(ekspresi, ucapan)
                return
            tanda = re.match(r"\s*\[\w+\]", teks)
            if not tanda and not selesai and len(teks) < 24:
                return              # tanda ekspresinya belum lengkap
            ekspresi, _ = urai(teks)
            awal = max(diproses, tanda.end() if tanda else 0)
            jadi, sisa = kalimat_jadi(teks[awal:], selesai, awal=not semua)
            diproses = len(teks) - len(sisa)
            for k in jadi:
                k = urai(k)[1]
                if k:
                    masukkan(ekspresi, k, k)

        async def kirim():
            pertama = True
            while (isi := await antre.get()) is not None:
                ekspresi, ucapan, k, t = isi
                if pertama:             # teks dan raut muka tidak perlu menunggu suara
                    await self.siarkan({"jenis": "tulis", "ekspresi": ekspresi, "kalimat": k})
                mp3 = await t
                if pertama:
                    print(f"[jeda] mulai bicara setelah {time.perf_counter() - t0:.1f} dtk")
                await self.siarkan({"jenis": "ucap" if pertama else "lanjut", "id": nomor,
                                    "ekspresi": ekspresi, "kalimat": k, "akhir": False,
                                    "asli": ucapan if ucapan != k else None,
                                    "audio": base64.b64encode(mp3).decode() if mp3 else None})
                pertama = False
            await self.siarkan({"jenis": "selesai", "id": nomor})

        pengirim = asyncio.create_task(kirim())
        try:
            mentah = []
            await self.otak.pikir(f"{layar}\n{pesan}", lambda t: (mentah.append(t), olah(t)),
                                  **({"gambar": gambar} if gambar else {}))
            if mentah:
                olah(mentah[-1], selesai=True)
                # Potret layar bisa memuat tulisan siapa pun, jadi jawabannya tidak boleh mengubah ingatan.
                kabar = self.turuti(mentah[-1], pesan) if bergumam and not gambar else ""
                if kabar:
                    antre.put_nowait((urai(mentah[-1])[0], kabar, kabar, asyncio.sleep(0)))
                    await self.siarkan(self.status())
            antre.put_nowait(None)
            await pengirim
            self.pengamat.catat_bicara()
            if sesudah:
                sesudah()
            if self.mau_nyanyi is not None:
                await self.nyanyi(self.mau_nyanyi)
            elif self.mau_main in ("suit", "bola"):
                asyncio.get_running_loop().call_later(.3, lambda a=self.mau_main: asyncio.ensure_future(self.mulai_main(a)))
        except OtakGagal as e:
            if cadangan:            # pengingat tetap harus sampai walau Claude sedang tidak bisa dihubungi
                print(f"[otak] {e}")
                await self.siarkan({"jenis": "ucap", "id": nomor, "ekspresi": "kesal", "kalimat": cadangan, "asli": None, "audio": None})
                await self.siarkan({"jenis": "selesai", "id": nomor})
                sesudah()
                return
            await self.siarkan({"jenis": "galat", "teks": str(e)})
        finally:
            for t in (pengirim, *semua):
                t.cancel()

    def mulai_bicara(self, pesan, dari_pengguna=False, lihat=False, **lain):
        """Pertanyaan pengguna memotong ucapan yang berjalan; celetukan mengalah (hasilnya False)."""
        if dari_pengguna:
            self.pengamat.catat_dijawab()
            self.buku.ditanggapi()
        if self.tugas and not self.tugas.done():
            if not dari_pengguna:
                return False
            self.tugas.cancel()
        elif self.didengar and not dari_pengguna:
            return False
        self.tugas = asyncio.create_task(self.bicara(pesan, bergumam=dari_pengguna, lihat=lihat, **lain))
        return True

    def periksa_waktu(self):
        """Tiap detik: pengingat lebih dulu, lalu mode fokus."""
        p = self.buku.jatuh_tempo()
        if p and not (p["kali"] and pantau.lama_diam() > 300):      # mengomel ke kursi kosong tidak ada gunanya
            self.mulai_bicara(f"<kejadian>{self.buku.kalimat_pengingat(p)}</kejadian>",
                              sesudah=lambda: self.buku.sudah_disebut(p["id"]), cadangan=f"Waktunya: {p['teks']}!")
            return
        f = self.fokus
        hasil = f and f.amati(self.aktivitas.kategori if self.memantau and self.aktivitas else "")
        kerja = f" ({f.kerja})" if f and f.kerja else ""
        if hasil == "selesai" and self.mulai_bicara(
                f"<kejadian>Sesi fokus {f.menit} menit{kerja} selesai. Dia sempat kabur ke hiburan {f.kabur} kali. "
                "Akui usahanya dengan gayamu, lalu suruh istirahat sebentar.</kejadian>", cadangan="Waktu fokusnya habis. Istirahat dulu!",
                sesudah=lambda: None):
            self.fokus = None
        elif hasil == "tegur" and self.mulai_bicara(
                f"<kejadian>Dia sedang dalam mode fokus{kerja}, sisa {f.sisa()} menit, tapi malah {self.aktivitas.kategori} di "
                f"{self.aktivitas.program}. Tegur singkat supaya dia kembali.</kejadian>"):
            f.sudah_ditegur()
        if self.memantau and self.aktivitas and not f and not self.didengar and (
                a := self.niat.amati(self.aktivitas.kategori, pantau.lama_diam())):
            self.mulai_bicara(f"<kejadian>{a}</kejadian>", sesudah=self.niat.ditagih)
            return
        if not f and self.harian.waktunya(self.s["jam_rangkuman"]) and pantau.lama_diam() < 60 and not (
                self.aktivitas and self.aktivitas.kategori == "main game"):
            self.rangkum()
            return
        if not f and (n := self.akrab.naik()) and pantau.lama_diam() < 60 and self.pengamat.jam() - self.pengamat.hening_sejak > 20:
            self.mulai_bicara(f"<kejadian>Kamu baru sadar kalian makin akrab. {TAHAP[n][3]} Ucapkan satu atau dua kalimat yang menunjukkan perubahan itu secara halus, "
                              "misalnya hal kecil yang kini terasa biasa. Jangan mengumumkannya, jangan menyebut tahap, dan jangan memberi julukan baru sekarang.</kejadian>", sesudah=self.makin_akrab)
            return
        if (not self.menulis or self.menulis.done()) and pantau.lama_diam() > 15 and (t := self.diari.perlu_ditulis(self.s["jam_rangkuman"])):
            self.menulis = asyncio.create_task(self.tulis_diari(t))

    def makin_akrab(self):
        self.akrab.sudah_disebut()
        self.otak.segarkan()

    async def jaga_waktu(self):
        n = 0
        while True:
            await asyncio.sleep(1)
            n += 1
            if self.suit and time.monotonic() > self.suit_habis:
                await self.buka_suit(False)
            if self.laptop and self.klien and n % 3 == 0:
                try:
                    await self.periksa_laptop()
                except Exception as e:
                    print(f"[laptop] {type(e).__name__}: {e}")
            if self.klien:
                try:
                    self.periksa_waktu()
                except Exception as e:
                    print(f"[waktu] {type(e).__name__}: {e}")

    def lihat(self):
        """Satu kedipan: perbarui aktivitas, kembalikan alasan berkomentar bila ada."""
        mentah = pantau.jendela_aktif()
        # Jendela Tsumii sendiri tidak dihitung, supaya kegiatan sebelumnya tetap teringat.
        if mentah and not mentah[1].startswith("Tsumii ·"):
            self.aktivitas = pantau.saring(*mentah, self.s["aplikasi_rahasia"], self.s["kata_rahasia"])
        if not self.aktivitas:
            return None
        return self.pengamat.amati(self.aktivitas, pantau.lama_diam(), datetime.now().hour)

    async def pantau_terus(self):
        lalu = time.monotonic()
        while True:
            await asyncio.sleep(1)
            lama, lalu = time.monotonic() - lalu, time.monotonic()
            if not (self.memantau and self.klien):
                continue
            if self.didengar or (self.tugas and not self.tugas.done()):
                self.pengamat.hening_sejak = time.monotonic()       # sedang mengobrol, bukan hening
            try:
                alasan = self.lihat()
            except Exception as e:  # satu jendela aneh tidak boleh mematikan pemantau
                print(f"[pantau] {type(e).__name__}: {e}")
                continue
            if self.aktivitas:
                self.harian.catat(self.aktivitas.kategori, pantau.lama_diam(), lama)
            await self.siarkan(self.status())
            if alasan == pantau.NYANYI and not self.fokus:
                self.mulai_nyanyi()
            elif alasan and not self.fokus:
                self.mulai_bicara(f"<kejadian>{alasan}</kejadian>")


def _keluar():
    raise web.GracefulExit()


def buka_halaman(akhiran=""):
    """Edge dengan profil sendiri: Firefox tidak punya pengenal suara, dan profil biasa bisa memakai jendela lama."""
    subprocess.Popen(["cmd", "/c", "start", "", "msedge", f"--user-data-dir={AKAR / '.profil-edge'}", "--no-first-run",
                      "--no-default-browser-check", f"--app=http://127.0.0.1:{PORT}/{akhiran}"], creationflags=0x08000000)


KUNCI = web.AppKey("saga", Tsumii)


async def ws_masuk(req):
    # Tanpa pemeriksaan ini, situs mana pun yang kamu buka bisa membaca aktivitasmu.
    if req.headers.get("Origin") not in ASAL_SAH:
        raise web.HTTPForbidden(text="asal tidak dikenal")
    saga = req.app[KUNCI]
    ws = web.WebSocketResponse(heartbeat=25, max_msg_size=16 * 1024)
    await ws.prepare(req)
    saga.klien.add(ws)
    await ws.send_json(saga.status())
    try:
        async for m in ws:
            if m.type != WSMsgType.TEXT:
                continue
            try:
                d = json.loads(m.data)
                jenis = d.get("jenis")
            except (ValueError, AttributeError):
                continue
            if jenis == "tanya" and str(d.get("teks", "")).strip():
                teks = str(d["teks"]).strip()[:1000]
                if teks == BANGUN:
                    saga.sapaan = asyncio.create_task(saga.sapa(teks))
                    continue
                await saga.tanggapi(teks, f"Dia berkata: {teks}")
            elif jenis == "subtitel":
                await saga.tampilkan_subtitel(" ".join(str(d.get("teks", "")).split())[:300])
            elif jenis == "fokus":
                menit = d.get("menit")
                saga.mulai_fokus(menit if isinstance(menit, int) and 0 < menit <= 240 else 0)
                await saga.siarkan(saga.status())
                saga.mulai_bicara(f"<kejadian>Dia baru {f'menyalakan mode fokus {menit} menit. Semangati' if saga.fokus else 'menghentikan mode fokus. Tanggapi'}"
                                  " sangat singkat.</kejadian>")
            elif jenis in ("ingatan", "hapus"):
                if jenis == "hapus":
                    if d.get("apa") in ("harian", "diari", "akrab"):
                        getattr(saga, d["apa"]).hapus(d.get("id"))
                    else:
                        saga.buku.hapus(d.get("apa"), d.get("id"))
                elif d.get("hanya") == "diari" and saga.diari.d["halaman"]:
                    asyncio.create_task(saga.seru("diari"))
                await ws.send_json({"jenis": "ingatan", "hanya": d.get("hanya"), "diari": saga.diari.daftar(), "catatan": saga.buku.d["catatan"], "pengingat": saga.buku.d["pengingat"],
                                    "harian": saga.harian.daftar(), "akrab": saga.akrab.daftar()})
            elif jenis == "sentuh":
                await saga.tersentuh(d.get("apa"), d.get("suasana"))
            elif jenis == "rangkuman":
                saga.rangkum(diminta=True)
            elif jenis == "nyanyi":
                saga.mulai_nyanyi(diminta=True)
            elif jenis == "potong":
                await saga.potong()
            elif jenis == "telinga":
                mode = d.get("mode")
                await saga.pasang_telinga(mode if mode in ("mati", "panggil", "bebas") else "bebas" if d.get("nyala") else "mati")
            elif jenis == "main":
                await saga.mulai_main(d.get("apa"))
            elif jenis == "tangan":
                await saga.adu_suit(d.get("tangan"))
            elif jenis == "bunyi":
                await saga.suruh_telinga(bisu=bool(d.get("nyala")))
            elif jenis == "panel":
                buka_halaman("?panel")
            elif jenis == "tidur":
                asyncio.get_running_loop().call_later(.2, _keluar)
            elif jenis == "dengar":
                saga.didengar = bool(d.get("nyala"))
            elif jenis == "pantau":
                saga.memantau = bool(d.get("nyala"))
                if not saga.memantau:
                    saga.aktivitas = None
                await saga.siarkan(saga.status())
    finally:
        saga.klien.discard(ws)
        saga.didengar = False
        await saga.tampilkan_subtitel("")
    return ws


@web.middleware
async def jaga_inang(request, handler):  # nama parameter ditentukan aiohttp
    if request.headers.get("Host") not in INANG_SAH:
        raise web.HTTPForbidden(text="inang tidak dikenal")
    r = await handler(request)
    if not r.prepared:
        r.headers["Cache-Control"] = "no-cache"
    return r


def buat_app(setelan=None, pantau_nyala=True):
    app = web.Application(middlewares=[jaga_inang])
    saga = app[KUNCI] = Tsumii(setelan or baca_setelan())

    async def hidup(_):
        t = asyncio.create_task(saga.pantau_terus()) if pantau_nyala else None
        waktu = asyncio.create_task(saga.jaga_waktu()) if pantau_nyala else None

        async def pemanasan():
            try:
                await saga.otak.hangatkan()
            except OtakGagal as e:
                print(f"[otak] {e}")

        async def siapkan_suara():
            if saga.s["bahasa_suara"] == "ja":
                await saga.suara.mulai()
            saga.suara.diperiksa.set()
        panas = asyncio.create_task(pemanasan()) if pantau_nyala else None
        suara = asyncio.create_task(siapkan_suara()) if pantau_nyala else None
        if pantau_nyala and saga.s["tampilan"] == "pojok":
            await saga.munculkan_badan()
        elif pantau_nyala:
            asyncio.get_running_loop().call_later(1, buka_halaman)
        yield
        for x in (t, waktu, panas, suara):
            if x:
                x.cancel()
        if saga.otak.penyegar:
            saga.otak.penyegar.cancel()
        if saga.harian.belum:
            saga.harian.simpan()
        await saga.pasang_telinga("mati")
        if saga.menulis:
            saga.menulis.cancel()
        await saga.otak.tutup()
        await saga.suara.tutup()
        if saga.badan and saga.badan.returncode is None:
            saga.badan.terminate()
        if saga.subtitel and saga.subtitel.returncode is None:
            saga.subtitel.stdin.close()

    async def beranda(_):
        return web.FileResponse(AKAR / "web" / "index.html")

    async def pamit(_):
        for ws in list(saga.klien):         # sambungan yang masih terbuka menahan server sampai satu menit
            await ws.close()

    app.cleanup_ctx.append(hidup)
    app.on_shutdown.append(pamit)
    app.router.add_get("/", beranda)
    app.router.add_get("/ws", ws_masuk)
    app.router.add_static("/", AKAR / "web")
    return app


def main():
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", PORT)) == 0:
            return                              # sudah bangun; cukup satu Tsumii
    if sys.stdout is None:                      # dijalankan tanpa jendela konsol
        sys.stdout = sys.stderr = open(AKAR / "tsumii.log", "w", encoding="utf-8", buffering=1)
    baca_env(AKAR / ".env")
    if awal.dari_awal():
        awal.tunggu_jaringan()
    print(f"Tsumii bangun di http://127.0.0.1:{PORT}  (Ctrl+C untuk menidurkannya)")
    web.run_app(buat_app(), host="127.0.0.1", port=PORT, print=None, shutdown_timeout=3)


if __name__ == "__main__":
    main()
