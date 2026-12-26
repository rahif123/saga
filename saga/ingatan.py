"""Ingatan Tsumii: catatan tentang pengguna, pengingat, dan ekor obrolan terakhir.

Semuanya di satu berkas (.ingatan.json) di laptop ini, bisa dilihat dan dihapus lewat klik kanan.
Claude tidak menulis ke sini secara langsung. Dia mengusulkan lewat baris berawalan "@", lalu
kode di bawah yang memeriksa dan menyimpannya.
"""
import json
import os
import re
from datetime import datetime, timedelta

HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
BARIS_PERINTAH = re.compile(r"(?m)^[ \t]*@.*(?:\n|$)")
PERINTAH = re.compile(r"(?m)^[ \t]*@(ingat|lupa|pengingat|fokus|niat|nyanyi|main|panggilan|lelucon)\b[ \t]*(.*)$", re.I)
PEKA = re.compile(r"password|kata sandi|\b(?:sandi|pin|otp|token|api key|cvv)\b|\d[\d .-]{7,}\d", re.I)
MINTA_DIINGATKAN = re.compile(r"\b(?:ingetin|ingatin|ingatkan|remind)\b", re.I)


def tanpa_perintah(teks):
    return BARIS_PERINTAH.sub("", teks)


def baca_waktu(teks, kini):
    """'+20', '19:00', 'besok 07.30', atau '2026-12-31 08:00' -> datetime; None bila tidak masuk akal."""
    teks = teks.strip().lower()
    if m := re.fullmatch(r"\+\s*(\d{1,5})\s*(?:m|min|menit)?", teks):
        return kini + timedelta(minutes=int(m[1])) if 1 <= int(m[1]) <= 60 * 24 * 30 else None
    m = re.fullmatch(r"(?:(\d{4}-\d\d-\d\d)|(besok|hari ini))?[ t]*(\d{1,2})[:.](\d\d)", teks)
    if not m:
        return None
    try:
        waktu = kini.replace(hour=int(m[3]), minute=int(m[4]), second=0, microsecond=0)
        if m[1]:
            waktu = datetime.combine(datetime.strptime(m[1], "%Y-%m-%d").date(), waktu.time())
    except ValueError:
        return None
    if m[2] == "besok":
        waktu += timedelta(days=1)
    elif waktu <= kini and not m[1]:
        waktu += timedelta(days=1)          # "jam 7" padahal sudah jam 9: berarti besok
    return waktu if kini < waktu < kini + timedelta(days=370) else None


def sebut_waktu(waktu, kini):
    beda = (waktu.date() - kini.date()).days
    hari = "" if beda == 0 else "besok " if beda == 1 else f"{HARI[waktu.weekday()]} {waktu.day}/{waktu.month} "
    return f"{hari}pukul {waktu:%H.%M}"


def _kata(teks):
    return set(re.findall(r"\w{3,}", teks.lower()))


class Ingatan:
    TERBANYAK = 60          # catatan; yang paling lama gugur lebih dulu
    ULANG = 5               # menit sebelum pengingat yang tidak ditanggapi diulang
    KALI = 3                # paling banyak disebut sekian kali
    OBROLAN = 40            # baris obrolan terakhir yang dibawa ke sesi Claude berikutnya

    def __init__(self, berkas, jam=datetime.now):
        self.berkas, self.jam = berkas, jam
        self.d = {"nomor": 0, "catatan": [], "pengingat": [], "obrolan": [], "terakhir": "", "niat": None}
        try:
            self.d.update(json.loads(berkas.read_text("utf-8")))
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError):
            print("[ingatan] berkasnya rusak; disisihkan sebagai .ingatan.rusak.json")
            os.replace(berkas, berkas.with_name(".ingatan.rusak.json"))

    def simpan(self):
        sementara = self.berkas.with_suffix(".tmp")
        try:
            sementara.write_text(json.dumps(self.d, ensure_ascii=False, indent=1), "utf-8")
            os.replace(sementara, self.berkas)      # tidak pernah setengah tertulis
        except OSError as e:
            print(f"[ingatan] gagal disimpan: {e}")

    def _nomor(self):
        self.d["nomor"] += 1
        return self.d["nomor"]

    # --- catatan
    def catat(self, teks):
        teks = " ".join(teks.split())[:160]
        if len(teks) < 4 or PEKA.search(teks):
            return False
        baru = _kata(teks)
        for c in self.d["catatan"]:             # catatan yang hampir sama diperbarui, bukan ditumpuk
            lama = _kata(c["teks"])
            if baru and lama and len(baru & lama) / len(baru | lama) > .7:
                c["teks"] = teks
                break
        else:
            self.d["catatan"].append({"id": self._nomor(), "teks": teks, "kapan": f"{self.jam():%Y-%m-%d}"})
            del self.d["catatan"][:-self.TERBANYAK]
        self.simpan()
        return True

    def lupakan(self, teks, ucapan=""):
        """Hapus catatan yang paling cocok. Menghapus semuanya hanya bila pengguna sendiri menyebut 'semua'."""
        if re.search(r"\bsemua", teks, re.I):
            if not re.search(r"\blupa\w*\b.*\bsemua", ucapan, re.I):
                return False
            self.d.update(catatan=[], obrolan=[], niat=None)
        else:
            dicari = _kata(teks)
            nilai = lambda c: len(dicari & _kata(c["teks"])) / max(1, len(dicari))
            cocok = max(self.d["catatan"], key=nilai, default=None)
            if not cocok or nilai(cocok) < .5:
                return False
            self.d["catatan"].remove(cocok)
        self.simpan()
        return True

    def hapus(self, apa, nomor):
        if apa in ("catatan", "pengingat"):
            self.d[apa] = [x for x in self.d[apa] if x["id"] != nomor]
            self.simpan()

    # --- pengingat
    def ingatkan(self, waktu, teks):
        waktu = baca_waktu(waktu, self.jam())
        teks = " ".join(teks.split())[:160]
        if not waktu or not teks:
            return None
        self.d["pengingat"].append({"id": self._nomor(), "kapan": waktu.isoformat(timespec="seconds"), "teks": teks, "kali": 0})
        self.d["pengingat"].sort(key=lambda p: p["kapan"])
        self.simpan()
        return f"Pengingat: {teks}, {sebut_waktu(waktu, self.jam())}"

    def jatuh_tempo(self):
        kini = self.jam().isoformat(timespec="seconds")
        return next((p for p in self.d["pengingat"] if p.get("lagi", p["kapan"]) <= kini), None)

    def kalimat_pengingat(self, p):
        kapan = datetime.fromisoformat(p["kapan"])
        telat = int((self.jam() - kapan).total_seconds() // 60)
        if p["kali"]:
            ket = f"Ini kali ke-{p['kali'] + 1} kamu mengingatkan dan dia belum menanggapi. Mengomellah sedikit."
        elif telat > 3:
            ket = "Kamu telat menyampaikannya karena laptopnya tadi mati atau tidur. Bilang begitu."
        else:
            ket = "Ingatkan dia sekarang."
        return f"Dia pernah minta diingatkan: \"{p['teks']}\", untuk {sebut_waktu(kapan, self.jam())}. {ket} Sebut isinya dengan jelas."

    def sudah_disebut(self, nomor):
        for p in self.d["pengingat"]:
            if p["id"] == nomor:
                p["kali"] += 1
                p["lagi"] = (self.jam() + timedelta(minutes=self.ULANG)).isoformat(timespec="seconds")
        self.d["pengingat"] = [p for p in self.d["pengingat"] if p["kali"] < self.KALI]
        self.simpan()

    def ditanggapi(self):
        """Pengguna bicara: pengingat yang sudah disebut dianggap sampai."""
        sisa = [p for p in self.d["pengingat"] if not p["kali"]]
        if len(sisa) != len(self.d["pengingat"]):
            self.d["pengingat"] = sisa
            self.simpan()

    # --- untuk Claude
    def obrolan(self, *baris):
        self.d["obrolan"] = [*self.d["obrolan"], *(f"{self.jam():%d/%m %H.%M} {b[:400]}" for b in baris)][-self.OBROLAN:]
        self.d["terakhir"] = self.jam().isoformat(timespec="minutes")
        self.simpan()

    def untuk_otak(self):
        bagian = []
        if self.d["catatan"]:
            bagian.append("<ingatan>\n" + "\n".join(f"- {c['teks']} (dicatat {c['kapan']})" for c in self.d["catatan"]) + "\n</ingatan>")
        if self.d["pengingat"]:
            bagian.append("<pengingat_terpasang>\n" + "\n".join(f"- {p['teks']}: {p['kapan'][:16].replace('T', ' ')}" for p in self.d["pengingat"])
                          + "\n</pengingat_terpasang>")
        if n := self.d.get("niat"):
            bagian.append(f"<niat>Dia bilang mau {n['teks']}, pada {n['kapan'][:16].replace('T', ' ')}.</niat>")
        if self.d["obrolan"]:
            bagian.append(f"<obrolan_sebelumnya terakhir=\"{self.d['terakhir'].replace('T', ' ')}\">\n" + "\n".join(self.d["obrolan"]) + "\n</obrolan_sebelumnya>")
        return "\n".join(bagian)


def usulan(teks):
    """Baris '@perintah isi' dari jawaban Claude -> [(perintah, isi)]."""
    return [(m[1].lower(), m[2].strip()) for m in PERINTAH.finditer(teks)][:5]
