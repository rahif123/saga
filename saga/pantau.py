"""Mata Saga: membaca jendela yang sedang aktif di Windows.

Yang dibaca hanya nama program, judul jendela, dan lama diam. Tidak ada
tangkapan layar, ketikan, atau isi berkas. Judul disaring di sini, sebelum
bagian lain (termasuk Claude) sempat melihatnya.
"""
import ctypes
import re
import time
from ctypes import wintypes
from dataclasses import asdict, dataclass

import psutil

# Untuk program ini hanya namanya yang diteruskan, judulnya dibuang.
APLIKASI_RAHASIA = {
    "whatsapp", "whatsapp.root", "telegram", "signal", "discord", "slack",
    "ms-teams", "teams", "outlook", "olk", "thunderbird", "hxoutlook",
    "1password", "bitwarden", "keepass", "keepassxc", "lastpass", "dashlane",
}
KATA_RAHASIA = [
    "inprivate", "incognito", "samaran", "private browsing", "penjelajahan pribadi",
    "password", "kata sandi", "sandi", "login", "sign in", "masuk ke akun", "otp",
    "bank", "bca", "bri", "bni", "mandiri", "dana", "ovo", "gopay", "paypal",
    "gmail", "inbox", "kotak masuk", "outlook", "whatsapp", "telegram", "messenger",
    "rekam medis", "pasien",
]
BROWSER = {"chrome", "msedge", "firefox", "brave", "opera", "vivaldi", "zen", "arc"}

NAMA_CANTIK = {
    "code": "VS Code", "cursor": "Cursor", "windowsterminal": "Terminal",
    "msedge": "Edge", "chrome": "Chrome", "firefox": "Firefox", "brave": "Brave",
    "winword": "Word", "excel": "Excel", "powerpnt": "PowerPoint",
    "explorer": "File Explorer", "blender": "Blender", "spotify": "Spotify",
    "discord": "Discord", "whatsapp": "WhatsApp", "whatsapp.root": "WhatsApp",
    "telegram": "Telegram", "olk": "Outlook", "powershell": "PowerShell",
}
KATEGORI_APLIKASI = {
    "ngoding": {"code", "cursor", "windowsterminal", "powershell", "pwsh", "cmd", "idea64",
                "pycharm64", "studio64", "devenv", "sublime_text", "notepad++", "netbeans64",
                "eclipse", "claude"},
    "berkarya": {"blender", "photoshop", "figma", "krita", "unrealeditor", "unity", "godot",
                 "obs64", "capcut", "afterfx", "illustrator"},
    "menulis": {"winword", "powerpnt", "excel", "notion", "obsidian", "acrobat", "notepad"},
    "main game": {"valorant-win64-shipping", "riotclientservices", "leagueclientux",
                  "league of legends", "steam", "steamwebhelper", "robloxplayerbeta",
                  "minecraft.windows", "genshinimpact", "starrail", "cs2", "dota2",
                  "deltaforceclient-win64-shipping", "epicgameslauncher"},
    "musik": {"spotify"},
    "ngobrol": {"whatsapp", "whatsapp.root", "telegram", "discord", "slack", "teams", "ms-teams"},
}
KATEGORI_JUDUL = [
    ("ngoding", ("github", "stack overflow", "localhost", "gitlab", "mdn web docs")),
    ("nonton", ("youtube", "netflix", "bilibili", "twitch", "crunchyroll", "disney+")),
    ("scroll medsos", ("instagram", "tiktok", "facebook", "twitter", "/ x", "reddit", "threads")),
    ("menulis", ("google docs", "google dokumen", "google slides", "overleaf", "notion")),
    ("belanja", ("shopee", "tokopedia", "lazada")),
]


@dataclass(frozen=True)
class Aktivitas:
    program: str
    judul: str
    kategori: str
    rahasia: bool = False

    def untuk_layar(self):
        return asdict(self)


def _mengandung(teks, kata):
    # Batas kata, supaya "dana" tidak menyembunyikan "danau".
    return re.search(r"(?<!\w)" + re.escape(kata.lower()) + r"(?!\w)", teks.lower()) is not None


def saring(exe, judul, aplikasi_tambahan=(), kata_tambahan=()):
    """Ubah nama program + judul mentah menjadi Aktivitas yang aman diteruskan."""
    dasar = exe.lower().removesuffix(".exe")
    program = NAMA_CANTIK.get(dasar, exe.removesuffix(".exe") or "tidak dikenal")
    kategori = next((k for k, isi in KATEGORI_APLIKASI.items() if dasar in isi), "lainnya")

    if dasar in APLIKASI_RAHASIA | {a.lower().removesuffix(".exe") for a in aplikasi_tambahan}:
        return Aktivitas(program, "", kategori, True)
    if any(_mengandung(judul, k) for k in [*KATA_RAHASIA, *kata_tambahan] if k):
        return Aktivitas(program, "", "lainnya" if dasar in BROWSER else kategori, True)

    if dasar in BROWSER:
        kategori = next((k for k, kunci in KATEGORI_JUDUL
                         if any(x in judul.lower() for x in kunci)), "browsing")
    bersih = re.sub(r"[\x00-\x1f\u200b-\u200f\u202a-\u202e<>]", " ", judul)
    # Alamat email dan deretan angka panjang tidak perlu ikut.
    bersih = re.sub(r"\S+@\S+\.\S+", "[email]", bersih)
    bersih = re.sub(r"\d[\d -]{7,}\d", "[nomor]", bersih)
    return Aktivitas(program, " ".join(bersih.split())[:140], kategori)


class _InfoInput(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def lama_diam():
    """Detik sejak mouse atau keyboard terakhir dipakai."""
    info = _InfoInput(ctypes.sizeof(_InfoInput), 0)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
        return 0.0
    sekarang = ctypes.windll.kernel32.GetTickCount() & 0xFFFFFFFF
    return ((sekarang - info.dwTime) & 0xFFFFFFFF) / 1000


def jendela_aktif():
    """(nama exe, judul mentah), atau None bila tidak ada jendela aktif."""
    u = ctypes.windll.user32
    u.GetForegroundWindow.restype = wintypes.HWND
    u.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    u.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    h = u.GetForegroundWindow()
    if not h:
        return None
    n = u.GetWindowTextLengthW(h)
    buf = ctypes.create_unicode_buffer(n + 1)
    u.GetWindowTextW(h, buf, n + 1)
    pid = wintypes.DWORD()
    u.GetWindowThreadProcessId(h, ctypes.byref(pid))
    try:
        exe = psutil.Process(pid.value).name()
    except psutil.Error:
        exe = "tidak dikenal"
    return exe, buf.value


class Pengamat:
    """Memutuskan KAPAN Saga patut berkomentar. Claude hanya menulis kalimatnya.

    Aturan ini sengaja berupa kode biasa: gratis, bisa diuji, dan mencegah
    Claude dipanggil setiap kali jendela berganti.
    """
    MENETAP = 20            # detik di kegiatan baru sebelum dianggap serius
    SANTAI = {"main game", "nonton", "scroll medsos", "belanja"}
    KERJA = {"ngoding", "berkarya", "menulis"}

    def __init__(self, jeda=240, jam=time.monotonic):
        self.jeda, self.jam = jeda, jam
        self.kategori = None
        self.mulai = jam()
        self.terakhir_bicara = -1e9
        self.sudah = set()
        self.pergi_sejak = None

    def catat_bicara(self):
        self.terakhir_bicara = self.jam()

    def lama(self):
        return self.jam() - self.mulai

    def amati(self, akt, diam, pukul):
        """Kembalikan alasan berkomentar (str), atau None untuk tetap diam."""
        t = self.jam()
        if diam > 300:
            if self.pergi_sejak is None:
                self.pergi_sejak = t - diam
            return None
        if self.pergi_sejak is not None:
            menit = int((t - self.pergi_sejak) / 60)
            self.pergi_sejak, self.mulai = None, t
            self.sudah.clear()
            return self._ucap("kembali", f"Dia baru kembali setelah pergi {menit} menit.")

        if akt.kategori != self.kategori:
            self.kategori, self.mulai = akt.kategori, t
            self.sudah.clear()
            return None
        lama = t - self.mulai
        if akt.rahasia or akt.kategori in ("lainnya", "ngobrol"):
            return None
        if (pukul >= 23 or pukul < 4) and lama > 600:
            if a := self._ucap("larut", f"Sudah jam {pukul} malam/dini hari dan dia masih {akt.kategori}."):
                return a
        if akt.kategori in self.SANTAI and lama > 2700:
            if a := self._ucap("kelamaan", f"Dia sudah {int(lama / 60)} menit {akt.kategori}."):
                return a
        if akt.kategori in self.KERJA and lama > 3000:
            if a := self._ucap("rajin", f"Dia sudah {int(lama / 60)} menit fokus {akt.kategori} tanpa istirahat."):
                return a
        if lama > self.MENETAP and akt.kategori != "browsing":
            return self._ucap("mulai", f"Dia baru mulai {akt.kategori}.")
        return None

    def _ucap(self, kunci, alasan):
        if kunci in self.sudah or self.jam() - self.terakhir_bicara < self.jeda:
            return None
        self.sudah.add(kunci)
        self.catat_bicara()
        return alasan
