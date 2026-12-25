"""Menyala sendiri saat masuk Windows, lewat daftar aplikasi startup milik pengguna (tanpa izin admin)."""
import socket
import sys
import time
import winreg

from .badan import AKAR

NAMA = "Tsumii"
JALUR = r"Software\Microsoft\Windows\CurrentVersion"


def perintah():
    return f'"{AKAR / ".venv/Scripts/pythonw.exe"}" "{AKAR / "nyala.pyw"}"'


def _baca(kunci):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, f"{JALUR}\\{kunci}") as k:
            return winreg.QueryValueEx(k, NAMA)[0]
    except OSError:
        return None


def menyala():
    izin = _baca(r"Explorer\StartupApproved\Run")       # angka pertamanya ganjil: dimatikan lewat Task Manager
    return _baca("Run") == perintah() and not (izin and izin[0] % 2)


def pasang(nyala):
    """Kembalikan keadaan sesudahnya."""
    for kunci in ("Run", r"Explorer\StartupApproved\Run"):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, f"{JALUR}\\{kunci}", 0, winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, NAMA)
        except FileNotFoundError:
            pass
    if nyala:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, f"{JALUR}\\Run", 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, NAMA, 0, winreg.REG_SZ, perintah())
    return menyala()


def tunggu_jaringan(batas=90):
    """Sesaat setelah laptop menyala, wifi biasanya belum tersambung."""
    akhir = time.monotonic() + batas
    while time.monotonic() < akhir:
        try:
            socket.create_connection(("api.anthropic.com", 443), 3).close()
            return True
        except OSError:
            time.sleep(2)
    return False


def dari_awal():
    return "--awal" in sys.argv
