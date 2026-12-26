"""Buku harian Tsumii: tiap malam dia menulis tentang harimu dari sudut pandangnya, lalu kadang mengungkitnya lagi.

Bahannya hitungan kegiatan dari harian.py dan obrolan hari itu. Disimpan di .diari.json di laptop ini, bisa dibaca dan
dihapus lewat klik kanan. Angka dan tanggalnya dihitung program; Claude hanya merangkai kalimatnya.
"""
import json
import os
import random
import re
from datetime import datetime, timedelta

from .ingatan import HARI

TANYA = re.compile(r"\b(?:diari|diary|buku harian\w*|kemarin(?: lusa)?|minggu (?:lalu|kemarin)|(?:beberapa|dua|tiga|\d) hari (?:yang )?lalu|belakangan ini)\b", re.I)


class Diari:
    TERBANYAK = 90
    CUKUP = 20 * 60         # detik di laptop; hari yang lebih kosong dari ini tidak ditulis

    def __init__(self, berkas, harian, buku, jam=datetime.now):
        self.berkas, self.harian, self.buku, self.jam = berkas, harian, buku, jam
        self.d = {"halaman": {}, "diungkit": []}
        self.gagal = 0
        try:
            self.d.update(json.loads(berkas.read_text("utf-8")))
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError):
            print("[diari] berkasnya rusak; mulai dari kosong")

    def simpan(self):
        sementara = self.berkas.with_suffix(".tmp")
        try:
            sementara.write_text(json.dumps(self.d, ensure_ascii=False, indent=1), "utf-8")
            os.replace(sementara, self.berkas)
        except OSError as e:
            print(f"[diari] gagal disimpan: {e}")

    def perlu_ditulis(self, mulai):
        """Tanggal yang halamannya belum ditulis: hari ini kalau sudah larut, atau kemarin kalau waktu itu laptopnya keburu mati."""
        pukul, h = self.jam().hour, self.harian
        malam = pukul >= min(23, (mulai or 21) + 1) or pukul < h.GANTI
        for mundur in ((0, 1) if malam else (1,)):
            t = h.tanggal(mundur)
            if t not in self.d["halaman"] and h.total(t) >= self.CUKUP and self.gagal < 3:
                return t
        return None

    def bahan(self, tanggal):
        """Permintaan untuk Claude."""
        h, hari = self.harian, datetime.strptime(tanggal, "%Y-%m-%d")
        besok = hari + timedelta(days=1)
        # Lewat tengah malam masih termasuk hari itu.
        obrolan = [b for b in self.buku.d["obrolan"] if b[:5] == f"{hari:%d/%m}" and b[6:8] >= "04" or b[:5] == f"{besok:%d/%m}" and b[6:8] < "04"]
        akhir = h.jam_akhir(tanggal)
        return (f"<kejadian>Tulis buku harianmu untuk {HARI[hari.weekday()]}, {hari.day}/{hari.month}. Ini rahasia: tidak diucapkan dan tidak ditujukan "
                f"kepadanya, jadi sebut dia sebagai orang ketiga dan boleh jujur soal perasaanmu, lalu buru-buru menyangkalnya. 3 sampai 4 baris, dengan format "
                f"biasa, tanpa menulis tanggalnya. Sebut satu hal yang spesifik dari hari itu. Jangan menulis kata sandi, nomor, atau rahasia orang.\nKegiatannya di laptop: {h.rincian(tanggal)}."
                + (f" Terakhir di depan laptop pukul {akhir}{', begadang' if h.begadang(tanggal) else ''}." if akhir else "")
                + ("\nObrolan kalian hari itu:\n" + "\n".join(x[:200] for x in obrolan[-14:]) if obrolan else "\nHari itu kalian tidak sempat mengobrol.") + "</kejadian>")

    def tulis(self, tanggal, baris):
        """baris: [(Jepang, Indonesia)]."""
        teks = " ".join(i for _, i in baris).strip()[:700]
        if len(teks) < 20:
            self.gagal += 1
            return False
        self.gagal = 0
        self.d["halaman"][tanggal] = {"teks": teks, "asli": " ".join(j for j, _ in baris).strip()[:700]}
        for lama in sorted(self.d["halaman"])[:-self.TERBANYAK]:
            del self.d["halaman"][lama]
        self.simpan()
        return True

    def hapus(self, tanggal):
        if self.d["halaman"].pop(tanggal, None) is not None:
            self.simpan()

    def daftar(self):
        return [{"id": t, "teks": f"{HARI[datetime.strptime(t, '%Y-%m-%d').weekday()]} {t[8:]}/{t[5:7]}. {x['teks']}"} for t, x in sorted(self.d["halaman"].items(), reverse=True)]

    def kosongkan(self):
        self.d = {"halaman": {}, "diungkit": []}
        self.simpan()

    def untuk_otak(self, pesan):
        """Dia menanyakan hari-hari lalu: sertakan beberapa halaman terakhir."""
        if not TANYA.search(pesan):
            return ""
        isi = [f"{x['teks'].split('. ')[0]}: {self.d['halaman'][x['id']]['teks'][:350]}" for x in self.daftar()[:7]]
        return "(Buku harian rahasiamu, untuk mengingat; jangan dibacakan dan jangan mengarang yang tidak tertulis:\n" + "\n".join(isi) + ")" if isi else ""

    def _sebut(self, tanggal):
        beda = (datetime.strptime(self.harian.tanggal(), "%Y-%m-%d") - datetime.strptime(tanggal, "%Y-%m-%d")).days
        return "kemarin" if beda == 1 else f"{beda} hari yang lalu" if beda < 7 else "minggu lalu" if beda < 14 else f"{beda // 7} minggu yang lalu"

    def kenangan(self):
        """Bahan untuk mengungkit masa lalu, atau None. Halaman yang sama tidak diungkit dua kali berturut-turut."""
        h, fakta = self.harian, []
        malam = [t for m in range(1, 8) if h.begadang(t := h.tanggal(m))]
        if len(malam) >= 2:
            fakta.append(("begadang", f"Catatan program: dalam 7 hari terakhir dia begadang {len(malam)} kali, terakhir {self._sebut(malam[0])} sampai pukul {h.jam_akhir(malam[0])}."))
        fakta += [(t, f"Buku harianmu {self._sebut(t)}: \"{x['teks']}\"") for t, x in self.d["halaman"].items() if t < h.tanggal()]
        fakta = [f for f in fakta if f[0] not in self.d["diungkit"][-min(6, len(fakta) - 1):]] if len(fakta) > 1 else fakta
        if not fakta:
            return None
        kunci, isi = random.choice(fakta)
        self.d["diungkit"] = [*self.d["diungkit"], kunci][-12:]
        self.simpan()
        return isi
