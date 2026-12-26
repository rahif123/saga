"""Tepi atas jendela yang sedang terbuka, tempat Tsumii kecil bisa berdiri dan duduk.

Yang dibaca hanya letak, ukuran, dan urutan tumpukan jendela; isi dan judulnya tidak.
"""
import ctypes
import os
from ctypes import wintypes

U = ctypes.WinDLL("user32")
D = ctypes.WinDLL("dwmapi")
P = ctypes.c_void_p
_Panggil = ctypes.WINFUNCTYPE(wintypes.BOOL, P, P)
U.EnumWindows.argtypes = [_Panggil, P]
for _f in (U.IsWindowVisible, U.IsIconic, U.GetWindowTextLengthW):
    _f.argtypes = [P]
U.GetWindowLongW.argtypes = [P, ctypes.c_int]
U.GetClassNameW.argtypes = [P, wintypes.LPWSTR, ctypes.c_int]
U.GetWindowThreadProcessId.argtypes = [P, ctypes.POINTER(wintypes.DWORD)]
D.DwmGetWindowAttribute.argtypes = [P, wintypes.DWORD, P, wintypes.DWORD]
BUKAN = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}


def kotak(h):
    """(kiri, atas, kanan, bawah) yang terlihat, tanpa bayangannya; None bila jendelanya tidak tampak."""
    tersembunyi, r = wintypes.DWORD(), wintypes.RECT()
    if not U.IsWindowVisible(h) or U.IsIconic(h):
        return None
    D.DwmGetWindowAttribute(h, 14, ctypes.byref(tersembunyi), 4)        # misalnya jendela di desktop virtual lain
    if tersembunyi.value or D.DwmGetWindowAttribute(h, 9, ctypes.byref(r), 16):
        return None
    return r.left, r.top, r.right, r.bottom


def daftar():
    """[(pegangan, bisa dipijak, kotak)] dari yang paling depan."""
    hasil, milik = [], os.getpid()

    def satu(h, _):
        k = kotak(h)
        if not k or k[2] - k[0] < 2 or k[3] - k[1] < 2:
            return True
        gaya, pid, kelas = U.GetWindowLongW(h, -20), wintypes.DWORD(), ctypes.create_unicode_buffer(64)
        U.GetWindowThreadProcessId(h, ctypes.byref(pid))
        U.GetClassNameW(h, kelas, 64)
        if pid.value != milik and not gaya & 0x20 and kelas.value not in BUKAN:      # 0x20: lapisan tembus klik, bukan benda
            hasil.append((h, bool(not gaya & 0x80 and U.GetWindowTextLengthW(h)), k))
        return True
    U.EnumWindows(_Panggil(satu), None)
    return hasil


def sisi_tampak(jendela, area, badan):
    """Sisi jendela yang cukup lega untuk mengintip dari baliknya, berdiri di lantai: [(pegangan, arah yang terlihat, garis tepinya)]."""
    hasil, ruang = [], int(badan * .5)
    for i, (h, pijakan, (l, t, r, b)) in enumerate(jendela):
        if not pijakan or area[3] - b > badan * .15 or area[3] - t < badan * 1.1 or r - l < badan:
            continue
        for arah, x in ((-1, l), (1, r)):
            a, z = (x - ruang, x + 10) if arah < 0 else (x - 10, x + ruang)
            if a >= area[0] and z <= area[2] and not any(l2 < z and r2 > a and t2 < area[3] and b2 > area[3] - badan for _, _, (l2, t2, r2, b2) in jendela[:i]):
                hasil.append((h, arah, x))
    return hasil


def tepi_tampak(jendela, area, badan):
    """Potongan tepi atas yang tidak tertutup jendela lain dan cukup untuk dipijak: [(pegangan, kiri, kanan, tinggi dari lantai)]."""
    hasil = []
    for i, (h, pijakan, (l, t, r, b)) in enumerate(jendela):
        # Kepalanya harus muat di bawah tepi atas layar, jadi jendela yang dimaksimalkan tidak pernah terpilih.
        if not pijakan or t - area[1] < badan * .92 or area[3] - t < 60 or b - t < 60:
            continue
        sisa = [(max(l, area[0]) + 8, min(r, area[2]) - 8)]
        for _, _, (l2, t2, r2, b2) in jendela[:i]:
            if t2 <= t < b2:
                sisa = [q for a, z in sisa for q in ((a, min(z, l2)), (max(a, r2), z))]
        hasil += [(h, a, z, area[3] - t) for a, z in sisa if z - a >= badan * .7]
    return hasil
