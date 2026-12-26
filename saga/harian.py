"""Hitungan lama tiap jenis kegiatan per hari, untuk rangkuman malam.

Yang disimpan (.harian.json) hanya jenis kegiatan dan lamanya, tanpa nama program atau judul jendela.
"""
import json
import os
import re
from datetime import datetime, timedelta

MINTA = re.compile(r"\b(?:rangkum\w*|rekap\w*|ringkas\w*)\b.*\b(?:hari|harian|kegiatan|aktivitas|kemarin)\b|"
                   r"\bhari ini (?:aku|gue|gw|saya) (?:udah |sudah |dah )?(?:ngapain|ngerjain apa|kerja apa)|"
                   r"\bberapa (?:jam|lama|menit)\b.*\b(?:hari ini|kemarin)\b", re.I)


def sebut_lama(detik):
    menit = round(detik / 60)
    return " ".join(x for x in (f"{menit // 60} jam" if menit >= 60 else "", f"{menit % 60} menit" if menit % 60 or menit < 60 else "") if x)


class Harian:
    SIMPAN = 14             # hari
    CUKUP = 30 * 60         # kurang dari ini belum layak dirangkum
    GANTI = 4               # hari baru dimulai jam 4 pagi, jadi begadang masih terhitung hari sebelumnya

    def __init__(self, berkas, jam=datetime.now):
        self.berkas, self.jam = berkas, jam
        self.d = {"hari": {}, "sudah": ""}
        self.belum = 0.0
        try:
            self.d.update(json.loads(berkas.read_text("utf-8")))
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError):
            print("[harian] berkasnya rusak; mulai dari kosong")

    def tanggal(self, mundur=0):
        return f"{self.jam() - timedelta(hours=self.GANTI, days=mundur):%Y-%m-%d}"

    def simpan(self):
        self.belum = 0.0
        sementara = self.berkas.with_suffix(".tmp")
        try:
            sementara.write_text(json.dumps(self.d, ensure_ascii=False, indent=1), "utf-8")
            os.replace(sementara, self.berkas)
        except OSError as e:
            print(f"[harian] gagal disimpan: {e}")

    def catat(self, kategori, diam, detik):
        """Tambahkan sekian detik, kecuali laptopnya sedang ditinggal. Menonton memang jarang menyentuh laptop."""
        if diam > (1800 if kategori == "nonton" else 180):
            return
        hari = self.d["hari"].setdefault(self.tanggal(), {})
        hari[kategori] = hari.get(kategori, 0) + min(detik, 5)
        self.d.setdefault("akhir", {})[self.tanggal()] = f"{self.jam():%H.%M}"
        self.belum += detik
        if self.belum >= 60:
            for lama in sorted(self.d["hari"])[:-self.SIMPAN]:
                del self.d["hari"][lama]
                self.d["akhir"].pop(lama, None)
            self.simpan()

    def rincian(self, tanggal):
        isi = sorted(self.d["hari"].get(tanggal, {}).items(), key=lambda i: -i[1])
        return ", ".join(f"{'kegiatan lain' if k == 'lainnya' else k} {sebut_lama(v)}" for k, v in isi if v >= 60)

    def jam_akhir(self, tanggal):
        """Kapan terakhir di depan laptop hari itu; None bila tidak tercatat."""
        return self.d.get("akhir", {}).get(tanggal)

    def begadang(self, tanggal):
        return "00.30" <= (self.jam_akhir(tanggal) or "99") < f"0{self.GANTI}"

    def total(self, tanggal):
        return sum(self.d["hari"].get(tanggal, {}).values())

    def waktunya(self, mulai):
        """Sudah malam, belum dirangkum, dan ada yang bisa diceritakan? mulai = 0 mematikannya."""
        pukul = self.jam().hour
        return bool(mulai) and (pukul >= mulai or pukul < self.GANTI) and self.d["sudah"] != self.tanggal() and self.total(self.tanggal()) >= self.CUKUP

    def tandai(self):
        self.d["sudah"] = self.tanggal()
        self.simpan()

    def untuk_otak(self):
        kini, kemarin = self.rincian(self.tanggal()), self.rincian(self.tanggal(1))
        if not kini and not kemarin:
            return "Belum ada catatan kegiatan yang cukup."
        return (f"Kegiatannya di laptop hari ini: {kini or 'belum ada yang tercatat'}"
                f"{f' (total {sebut_lama(self.total(self.tanggal()))})' if kini else ''}. Kemarin: {kemarin or 'tidak tercatat'}.")

    def daftar(self):
        return [{"id": t, "teks": f"{t[8:]}/{t[5:7]}: {self.rincian(t)}"} for t in sorted(self.d["hari"], reverse=True) if self.rincian(t)]

    def hapus(self, tanggal):
        if self.d["hari"].pop(tanggal, None) is not None:
            self.simpan()
