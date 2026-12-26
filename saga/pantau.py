"""Mata Tsumii: membaca jendela yang sedang aktif di Windows.

Yang dibaca terus-menerus hanya nama program, judul jendela, dan lama diam, bukan
ketikan atau isi berkas. Potret jendela hanya diambil saat pengguna memintanya. Judul disaring di sini, sebelum
bagian lain (termasuk Claude) sempat melihatnya.
"""
import ctypes
import io
import math
import re
import struct
import random
import time
from collections import deque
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


def _depan():
    """(pegangan jendela, nama exe, judul mentah), atau None bila tidak ada jendela aktif."""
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
    return h, exe, buf.value


def jendela_aktif():
    """(nama exe, judul mentah), atau None bila tidak ada jendela aktif."""
    depan = _depan()
    return depan and depan[1:]


MINTA_LIHAT = re.compile(
    r"\b(?:lihat|liat|ngeliat|melihat|cek|baca|perhatiin|perhatikan|tengok)(?:in|kan|lah)?\b.{0,30}\b(?:layar|screen|monitor)|"
    r"\bdi (?:layar|screen|monitor)(?:ku|mu|nya)?\b", re.I)
JANGAN = re.compile(r"\b(?:jangan|gausah|(?:ga|gak|nggak|enggak|tidak|tak) (?:usah|perlu|boleh))\b", re.I)


def minta_dilihat(teks):
    """Apakah pengguna sedang menyuruh Tsumii melihat layarnya?"""
    return bool(MINTA_LIHAT.search(teks)) and not JANGAN.search(teks)


def _isi_jendela(h):
    """Isi satu jendela, tanpa jendela lain yang menutupinya. ImageGrab menghasilkan gambar hitam untuk browser."""
    from PIL import Image
    u, g, P = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32"), ctypes.c_void_p
    for f in (u.GetDC, g.CreateCompatibleDC, g.CreateCompatibleBitmap, g.SelectObject):
        f.restype = P
    r = wintypes.RECT()
    if not u.GetClientRect(P(h), ctypes.byref(r)) or r.right < 2 or r.bottom < 2:
        return None
    layar = P(u.GetDC(None))
    dc, bmp = P(g.CreateCompatibleDC(layar)), P(g.CreateCompatibleBitmap(layar, r.right, r.bottom))
    lama = P(g.SelectObject(dc, bmp))
    try:
        if not u.PrintWindow(P(h), dc, 3):          # PW_CLIENTONLY | PW_RENDERFULLCONTENT
            return None
        g.SelectObject(dc, lama)
        kepala = struct.pack("<IiiHHIIiiII", 40, r.right, -r.bottom, 1, 32, 0, 0, 0, 0, 0, 0)
        isi = ctypes.create_string_buffer(r.right * r.bottom * 4)
        if not g.GetDIBits(dc, bmp, 0, r.bottom, isi, ctypes.create_string_buffer(kepala, 44), 0):
            return None
        return Image.frombuffer("RGB", (r.right, r.bottom), isi, "raw", "BGRX", 0, 1).copy()
    finally:
        g.DeleteObject(bmp)
        g.DeleteDC(dc)
        u.ReleaseDC(None, layar)


def potret(aplikasi_tambahan=(), kata_tambahan=(), sabar=1.5):
    """Potret jendela terdepan saja: (jpeg, "") atau (None, alasannya). Gambarnya tidak pernah ditulis ke disk."""
    try:        # ukuran asli, bukan ukuran yang diperkecil Windows
        ctypes.windll.user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
    except AttributeError:
        pass
    batas = time.monotonic() + sabar
    while (depan := _depan()) is None or depan[2].startswith("Tsumii ·"):
        if time.monotonic() > batas:        # kotak tulis atau menunya belum menutup
            return None, "tidak ada jendela lain yang terbuka"
        time.sleep(.05)
    rahasia = lambda d: saring(d[1], d[2], aplikasi_tambahan, kata_tambahan).rahasia
    if rahasia(depan):
        return None, "jendela ini termasuk yang dirahasiakan, jadi sengaja tidak dilihat"
    gambar = _isi_jendela(depan[0])
    if gambar is None:
        return None, "jendelanya tidak bisa dipotret"
    sesudah = _depan()          # judulnya bisa berganti tepat saat dipotret
    if sesudah and sesudah[0] == depan[0] and rahasia(sesudah):
        return None, "jendela ini termasuk yang dirahasiakan, jadi sengaja tidak dilihat"
    if all(a == b for a, b in gambar.getextrema()):
        return None, "jendelanya hanya terlihat kosong; aplikasi ini mungkin melarang dipotret"
    gambar.thumbnail((1568, 1568))
    wadah = io.BytesIO()
    gambar.save(wadah, "JPEG", quality=85)
    return wadah.getvalue(), ""


NYANYI = "nyanyi"       # alasan khusus: bukan bahan untuk Claude, melainkan aba-aba untuk menyanyi

# Yang dia lakukan sendiri saat sepi. Claude yang merangkai kalimatnya, sesuai watak dan isi obrolan sejauh ini.
ACARA = ("cerita", "cerita", "cerita", "pikiran", "pikiran", "tanya", "tanya", "kenangan", "lelucon", NYANYI)
BAHAN = {
    "cerita": (
        "kursor yang ngambek karena digoyang-goyang terus", "New Folder (7) yang krisis identitas",
        "tab browser yang seminggu tidak ditutup dan mulai merasa punya rumah di sana", "berkas final_fix_banget_v3 yang sombong",
        "Recycle Bin yang tahu semua gosip", "baterai yang mendadak dramatis tiap tinggal sepuluh persen",
        "kamu nyasar ke System32 dan ketemu penjaganya yang galak", "pembaruan Windows yang datang seperti tamu tak diundang",
        "mimpi anehmu semalam", "kamu mencoba masak telur di atas prosesor", "kipas laptop yang nyanyinya fals",
        "kamu main petak umpet dengan antivirus", "WiFi yang kabur dari rumah lalu pulang sendiri",
        "kamu mencoba kerja paruh waktu jadi ikon di desktop", "tombol Caps Lock yang bicaranya selalu teriak",
        "fakta hewan yang aneh tapi sungguh benar, lalu kesimpulanmu yang konyol",
        "fakta makanan yang aneh tapi sungguh benar, lalu kesimpulanmu yang konyol"),
    "pikiran": (
        "Gumamkan pendapatmu yang keras kepala soal makanan, musik, atau anime.", "Keluhkan satu hal sepele tentang hidup di laptop.",
        "Komentari kegiatannya sekarang, seperti teman yang duduk di sebelahnya.", "Ceritakan rencana kecilmu hari ini yang tidak penting.",
        "Pamerkan sesuatu yang baru kamu pelajari, lalu pura-pura itu biasa saja.", "Kamu bosan. Bilang begitu dengan cara yang lucu."),
    "tanya": (
        "Tanyakan satu hal yang membuatmu penasaran tentang yang sedang dia kerjakan.",
        "Tanyakan kabarnya atau harinya, tapi gengsi mengakui kamu ingin tahu.",
        "Sambung hal yang pernah dia ceritakan, dari ingatanmu atau obrolan tadi.", "Beri dia satu tebak-tebakan singkat.",
        "Tanyakan pilihan konyol: dua hal, dia harus pilih satu.", "Beri dia tantangan kecil yang sehat, misalnya meregangkan badan atau minum."),
}


class Fokus:
    """Menemani bekerja sekian menit: diam, kecuali dia kabur ke hiburan."""
    TENGGANG = 15           # detik di hiburan sebelum ditegur
    JARAK = 120             # jarak terpendek antara dua teguran

    def __init__(self, menit, kerja="", jam=time.monotonic):
        self.jam, self.kerja, self.menit = jam, kerja, menit
        self.sampai = jam() + menit * 60
        self.kabur_sejak, self.tegur_lalu, self.kabur = None, -1e9, 0

    def sisa(self):
        return max(0, math.ceil((self.sampai - self.jam()) / 60))

    def amati(self, kategori):
        """'selesai', 'tegur', atau None. Jawabannya berulang sampai sudah_ditegur() dipanggil atau fokusnya dihentikan."""
        t = self.jam()
        if t >= self.sampai:
            return "selesai"
        if kategori not in Pengamat.SANTAI:
            self.kabur_sejak = None
            return None
        self.kabur_sejak = self.kabur_sejak if self.kabur_sejak is not None else t
        return "tegur" if t - self.kabur_sejak >= self.TENGGANG and t - self.tegur_lalu >= self.JARAK else None

    def sudah_ditegur(self):
        self.tegur_lalu = self.jam()
        self.kabur += 1


class Pengamat:
    """Memutuskan KAPAN Tsumii patut berkomentar. Claude hanya menulis kalimatnya.

    Aturan ini sengaja berupa kode biasa: gratis, bisa diuji, dan mencegah
    Claude dipanggil setiap kali jendela berganti.
    """
    MENETAP = 20            # detik di kegiatan baru sebelum dianggap serius
    SANTAI = {"main game", "nonton", "scroll medsos", "belanja"}
    KERJA = {"ngoding", "berkarya", "menulis"}

    LANJUTAN = 40           # detik hening sebelum menyambung obrolan yang baru berjalan
    SANTAI_DULU = 4         # sesudah sekian kali tidak dijawab, jaraknya dua kali lipat; dia tetap bicara

    def __init__(self, jeda=240, jam=time.monotonic, inisiatif=0):
        self.jeda, self.jam, self.inisiatif = jeda, jam, inisiatif
        self.tak_dijawab = 0
        self.menyambung = False
        self.acara, self.bahan = [], {}
        self.kenangan = lambda: None        # diisi buku hariannya
        self.lelucon = lambda: None         # diisi keakrabannya
        self.riwayat = deque(maxlen=5)      # (kegiatan, menit), hanya di memori
        self.tunggu = inisiatif
        self.hening_sejak = jam()
        self.kategori = None
        self.mulai = jam()
        self.terakhir_bicara = -1e9
        self.sudah = set()
        self.pergi_sejak = None

    def catat_bicara(self):
        self.terakhir_bicara = self.hening_sejak = self.jam()
        self.tunggu = (self.LANJUTAN if self.menyambung else
                       self.inisiatif * (2 if self.tak_dijawab > self.SANTAI_DULU else 1) * random.uniform(.7, 1.3))

    def catat_dijawab(self):
        """Dia mengajak bicara: obrolan hangat lagi, jadi boleh disambung sekali."""
        self.tak_dijawab, self.menyambung = 0, True
        self.catat_bicara()

    def lama(self):
        return self.jam() - self.mulai

    def amati(self, akt, diam, pukul):
        """Kembalikan alasan berkomentar (str), atau None untuk tetap diam."""
        return self._kejadian(akt, diam, pukul) or self._buka_obrolan(akt, diam)

    def _buka_obrolan(self, akt, diam):
        """Bicara atau menyanyi sendiri, tanpa menunggu ada kejadian atau jawaban."""
        if (not self.inisiatif or diam > 300 or akt.rahasia or akt.kategori == "ngobrol"
                or self.jam() - self.hening_sejak < self.tunggu):
            return None
        if self.menyambung:
            self.menyambung = False
            alasan = "Obrolan kalian baru berhenti. Sambung topik tadi dengan hal baru, atau tanya balik satu hal."
        else:
            alasan = self._acara(akt.kategori)
        self.tak_dijawab += 1
        self.catat_bicara()
        return alasan

    def _ambil(self, kantong, isi):
        """Ambil satu secara acak; tidak ada yang berulang sebelum semuanya kebagian."""
        if not self.bahan.get(kantong):
            self.bahan[kantong] = random.sample(isi, len(isi))
        return self.bahan[kantong].pop()

    def _acara(self, kategori):
        jenis = self._ambil("acara", ACARA)
        if jenis == NYANYI and kategori in ("nonton", "musik"):
            jenis = "cerita"            # jangan menyanyi di atas suara lain
        if jenis == "kenangan":
            if k := self.kenangan():
                return (f"{self._keadaan()} Kamu tiba-tiba teringat masa lalu. {k} Ungkit satu hal dari situ dengan gayamu, seperti teman yang ternyata "
                        "memperhatikan, dan sebut kapan kejadiannya. Jangan mengaku punya buku harian. Satu atau dua kalimat.")
            jenis = "pikiran"
        if jenis == "lelucon":
            if k := self.lelucon():
                return (f"{self._keadaan()} Kamu tiba-tiba teringat lelucon kalian: {k}. Ungkit lagi dengan cara baru, dikaitkan dengan yang sedang dia "
                        "lakukan kalau pas, seperti dua teman yang sudah sama-sama paham. Jangan dijelaskan. Satu atau dua kalimat.")
            jenis = "tanya"
        if jenis == NYANYI:
            return NYANYI
        bahan = self._ambil(jenis, BAHAN[jenis])
        if jenis == "cerita":
            return (f"{self._keadaan()} Kamu tiba-tiba ingin bercerita. Bahannya: {bahan}. Buka seperti teman yang mendadak ingat sesuatu "
                    "(semacam \"eh, kamu tahu nggak sih?\", tapi ganti-ganti), lalu ceritakan sampai tuntas dalam 3 sampai 5 baris: ada kejadian "
                    "yang spesifik, belokan yang tidak terduga, dan akhir yang lucu. Jangan ditutup dengan pertanyaan.")
        if jenis == "pikiran":
            return f"{self._keadaan()} Kamu bicara sendiri saja, tidak perlu dijawab. {bahan} Jangan ditutup dengan pertanyaan."
        return f"{self._keadaan()} Tidak ada yang menyuruhmu bicara; kamu sendiri yang ingin. {bahan}"

    def _keadaan(self):
        """Yang disadari Tsumii: lama hening dan urutan kegiatan pengguna."""
        hening = max(1, round((self.jam() - self.hening_sejak) / 60))
        urut = [*self.riwayat, (self.kategori, round(self.lama() / 60))]
        return (f"Sudah {hening} menit kalian sama-sama diam. Kegiatannya berurutan: "
                + ", lalu ".join(f"{k} {m} menit" for k, m in urut if k) + ".")

    def _kejadian(self, akt, diam, pukul):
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
            if self.kategori and t - self.mulai >= 60:
                self.riwayat.append((self.kategori, round((t - self.mulai) / 60)))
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
