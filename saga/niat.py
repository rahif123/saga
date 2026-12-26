"""Niat yang diucapkan pengguna ("aku mau tidur"), dan kapan menagihnya.

Claude hanya mencatat niatnya lewat "@niat". Kapan niat itu dilanggar diputuskan kode di bawah, dari kegiatan yang memang
sudah dipantau, supaya dia tidak lupa dan tidak asal menuduh.
"""
import re
from datetime import datetime, timedelta

from .pantau import Pengamat

TIDUR = re.compile(r"\b(?:tidur|bobo|rebahan|turu)\b", re.I)
JENIS = {"pergi": 8 * 60, "kerja": 3 * 60}      # umur niat dalam menit


class Niat:
    SEBENTAR = 60           # detik sesudah berjanji sebelum boleh ditagih
    MENETAP = 20            # detik di hiburan sebelum dianggap sungguhan
    BETAH = 10              # menit masih di depan laptop padahal katanya mau pergi
    JARAK, KALI = 12, 3     # menit antara dua tagihan, dan paling banyak berapa kali

    def __init__(self, buku, jam=datetime.now):
        self.buku, self.jam = buku, jam
        self.santai_sejak = None

    @property
    def isi(self):
        return self.buku.d.get("niat")

    def pasang(self, teks):
        """'tidur | pergi' atau 'batal'. Kembalikan True bila ada yang berubah."""
        hal, _, jenis = teks.partition("|")
        hal, jenis = " ".join(hal.split())[:60], jenis.strip().lower()
        if re.match(r"batal|selesai|sudah|nggak jadi", hal, re.I):
            ada, self.buku.d["niat"] = bool(self.isi), None
        elif hal and jenis in JENIS:
            kini = self.jam().isoformat(timespec="seconds")
            ada, self.buku.d["niat"] = True, {"teks": hal, "jenis": jenis, "kapan": kini, "aktif": kini, "kali": 0}
        else:
            return False
        self.santai_sejak = None
        self.buku.simpan()
        return ada

    def ditagih(self):
        if self.isi:
            self.isi["kali"] += 1
            self.isi["lagi"] = (self.jam() + timedelta(minutes=self.JARAK)).isoformat(timespec="seconds")
            self.buku.simpan()

    def amati(self, kategori, diam):
        """Kembalikan alasan menagih, atau None. Berulang sampai ditagih() dipanggil."""
        n = self.isi
        if not n:
            return None
        kini, kapan = self.jam(), datetime.fromisoformat(n["kapan"])
        umur = (kini - kapan).total_seconds()
        if umur > JENIS[n["jenis"]] * 60 or n["kali"] >= self.KALI:
            self.pasang("batal")
            return None
        if diam > 60:
            self.santai_sejak = None
            return None             # tidak ada orangnya
        aktif = kini - timedelta(seconds=diam)
        lalu = datetime.fromisoformat(n["aktif"])
        pergi = (aktif - lalu).total_seconds() / 60
        if pergi >= 1:              # ditulis paling sering semenit sekali; bertahan walau laptopnya dimatikan
            n["aktif"] = aktif.isoformat(timespec="seconds")
            self.buku.simpan()
        tidur = TIDUR.search(n["teks"])
        if n["jenis"] == "pergi":
            if pergi >= (180 if tidur else 5):
                self.pasang("batal")        # sudah ditepati
                return None
            if pergi >= 3:
                n["balik"] = round(pergi)
        santai = kategori in Pengamat.SANTAI
        self.santai_sejak = (self.santai_sejak or kini) if santai else None
        if umur < self.SEBENTAR or n.get("lagi", "") > kini.isoformat(timespec="seconds"):
            return None
        if santai and (kini - self.santai_sejak).total_seconds() >= self.MENETAP:
            bukti = f"sekarang dia malah {kategori}"
        elif n["jenis"] == "pergi" and n.get("balik"):
            bukti = f"baru {n['balik']} menit pergi, dia sudah balik lagi ke laptop"
        elif n["jenis"] == "pergi" and umur >= self.BETAH * 60:
            bukti = "dia masih saja di depan laptop"
        else:
            return None
        lagi = f" Ini tagihan ke-{n['kali'] + 1}, jadi lebih gemas." if n["kali"] else ""
        return (f"{round(umur / 60)} menit lalu (pukul {kapan:%H.%M}) dia bilang mau {n['teks']}, tapi {bukti}. Tagih omongannya seperti teman "
                f"yang ingat: sebut niatnya dan apa yang dia lakukan sekarang, misalnya \"lho, kok belum? katanya mau {n['teks']}\".{lagi}")
