"""Yang terjadi pada laptopnya sendiri: baterai, charger, internet, unduhan, dan flashdisk.

Semuanya dibaca dari Windows di laptop ini, tanpa mengirim apa pun. Dari folder unduhan hanya dilihat apakah ada berkas
yang selesai; nama berkasnya tidak disimpan dan tidak dikirim ke Claude.
"""
import ctypes
import time
from ctypes import wintypes
from pathlib import Path

SEMENTARA = {".crdownload", ".part", ".partial", ".download", ".opdownload"}
TIPIS, KRITIS = 20, 10          # persen baterai
BESAR = 20 << 20                # unduhan yang lebih kecil dari ini tidak perlu dikabarkan


class _Daya(ctypes.Structure):
    _fields_ = [("colokan", ctypes.c_ubyte), ("bendera", ctypes.c_ubyte), ("persen", ctypes.c_ubyte), ("hemat", ctypes.c_ubyte),
                ("sisa", wintypes.DWORD), ("penuh", wintypes.DWORD)]


def daya():
    """(sedang dicolok, persen baterai); None untuk yang tidak diketahui, misalnya komputer tanpa baterai."""
    d = _Daya()
    if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(d)) or d.bendera & 128:
        return None, None
    return {0: False, 1: True}.get(d.colokan), d.persen if d.persen <= 100 else None


def ada_jaringan():
    """Ada jalan keluar ke internet? Hanya memeriksa tabel rute, tidak menghubungi siapa pun."""
    nomor = wintypes.DWORD()
    return ctypes.windll.iphlpapi.GetBestInterface(0x08080808, ctypes.byref(nomor)) == 0


def cakram():
    """Huruf cakram yang bisa dicabut."""
    k = ctypes.windll.kernel32
    ada = k.GetLogicalDrives()
    return frozenset(h for i in range(26) if ada >> i & 1 and k.GetDriveTypeW((h := chr(65 + i)) + ":\\") == 2)


def folder_unduhan():
    class Guid(ctypes.Structure):
        _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]
    jalur = ctypes.c_wchar_p()
    unduhan = Guid(0x374DE290, 0x123F, 0x4565, (ctypes.c_ubyte * 8)(0x91, 0x64, 0x39, 0xC4, 0x92, 0x5E, 0x46, 0x7B))
    if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(unduhan), 0, None, ctypes.byref(jalur)):
        return Path.home() / "Downloads"
    return Path(jalur.value)


def isi_folder(folder):
    """{nama: ukuran}; None bila foldernya tidak terbaca."""
    try:
        hasil = {}
        for x in folder.iterdir():
            try:
                hasil[x.name] = x.stat().st_size if x.is_file() else 0
            except OSError:
                pass                # baru saja dipindah
        return hasil
    except OSError:
        return None


class Laptop:
    """Dipanggil tiap beberapa detik; mengembalikan kejadian yang patut dikomentari."""
    MANTAP = 4                  # detik; kabel yang goyang atau WiFi yang berkedip tidak dihitung
    JARAK = {"cabut": 600, "colok": 600, "putus": 300, "sambung": 300, "unduhan": 60, "usb": 60}

    def __init__(self, jam=time.monotonic, daya=daya, jaringan=ada_jaringan, cakram=cakram, isi=None):
        self.jam, self._daya, self._jaringan, self._cakram = jam, daya, jaringan, cakram
        if isi is None:
            folder = folder_unduhan()
            isi = lambda: isi_folder(folder)
        self._isi = isi
        self.kini, self.calon, self.terakhir = {}, {}, {}
        self.diperingatkan = 100    # persen baterai terendah yang sudah dikomentari
        self.berkas, self.mengunduh = None, set()

    def _berubah(self, apa, nilai):
        """True bila nilainya berganti dan sudah bertahan cukup lama. Nilai pertama hanya dicatat."""
        if nilai is None or apa not in self.kini:
            self.kini.setdefault(apa, nilai) if nilai is not None else None
            return False
        if nilai == self.kini[apa]:
            self.calon.pop(apa, None)
            return False
        lama = self.calon.get(apa)
        if not lama or lama[0] != nilai:
            self.calon[apa] = (nilai, self.jam())
            return False
        if self.jam() - lama[1] < self.MANTAP:
            return False
        self.kini[apa] = nilai
        del self.calon[apa]
        return True

    def _unduhan(self):
        """Berkas sementara yang tadi ada sudah berganti menjadi berkas jadi yang cukup besar."""
        isi = self._isi()
        if isi is None:
            return False
        lama, self.berkas = self.berkas, isi
        sementara = {n for n in isi if Path(n).suffix.lower() in SEMENTARA}
        selesai, self.mengunduh = self.mengunduh - sementara, sementara
        if lama is None or not selesai:
            return False
        return any(ukuran >= BESAR for n, ukuran in isi.items() if n not in sementara and (n not in lama or lama[n] < ukuran))

    def periksa(self):
        hasil = []
        colok, persen = self._daya()
        if self._berubah("colokan", colok):
            hasil.append("colok" if colok else "cabut")
        if self.kini.get("colokan"):
            self.diperingatkan = 100
        elif persen is not None and colok is False:
            for batas, nama in ((KRITIS, "kritis"), (TIPIS, "tipis")):
                if persen <= batas < self.diperingatkan:
                    self.diperingatkan = batas
                    hasil = [nama]      # lebih penting daripada charger yang baru dicabut
                    break
        if self._berubah("jaringan", self._jaringan()):
            hasil.append("sambung" if self.kini["jaringan"] else "putus")
        tadi = self.kini.get("cakram", frozenset())
        if self._berubah("cakram", self._cakram()) and self.kini["cakram"] - tadi:
            hasil.append("usb")
        if self._unduhan():
            hasil.append("unduhan")
        t = self.jam()
        hasil = [k for k in hasil if t - self.terakhir.get(k, -1e9) >= self.JARAK.get(k, 0)]
        self.terakhir.update((k, t) for k in hasil)
        return hasil
