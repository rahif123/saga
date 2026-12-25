"""Subtitle melayang di layar, seperti menonton anime.

Dijalankan sebagai proses terpisah; tiap baris stdin adalah {"teks": "..."}.
Jendelanya selalu di atas, tembus klik, dan tidak pernah merebut fokus.
"""
import ctypes
import json
import queue
import sys
import threading
import tkinter as tk

KUNCI = "#010203"       # warna yang dibuat tembus pandang
PALING_LAMA = 15_000    # jaring pengaman bila perintah hapus tidak pernah datang


class Layar:
    def __init__(self):
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
        u = ctypes.windll.user32
        semula = u.GetForegroundWindow()
        self.akar = tk.Tk()
        self.akar.withdraw()        # gaya jendela dipasang dulu, baru ditampilkan
        self.akar.title("Tsumii · subtitle")
        self.akar.overrideredirect(True)
        self.akar.attributes("-topmost", True, "-transparentcolor", KUNCI)
        self.l, t = self.akar.winfo_screenwidth(), self.akar.winfo_screenheight()
        self.h = int(t * .2)
        self.akar.geometry(f"{self.l}x{self.h}+0+{int(t * .74)}")
        self.kanvas = tk.Canvas(self.akar, bg=KUNCI, highlightthickness=0)
        self.kanvas.pack(fill="both", expand=True)
        self.ukuran = max(20, int(t * .033))
        self.akar.update_idletasks()
        jendela = u.GetParent(self.akar.winfo_id())
        # LAYERED | TRANSPARENT (tembus klik) | TOOLWINDOW (tidak di Alt+Tab) | NOACTIVATE
        u.SetWindowLongW(jendela, -20, u.GetWindowLongW(jendela, -20) | 0x80000 | 0x20 | 0x80 | 0x8000000)
        self.akar.deiconify()
        self.akar.update()
        if u.GetForegroundWindow() == jendela and semula:
            u.SetForegroundWindow(semula)       # Tk kadang tetap mengambil fokus saat pertama tampil
        self.masuk = queue.Queue()
        self.hapus = None
        threading.Thread(target=self.baca, daemon=True).start()
        self.akar.after(40, self.periksa)

    def baca(self):
        for baris in sys.stdin.buffer:
            try:
                self.masuk.put(str(json.loads(baris)["teks"]))
            except (ValueError, KeyError, TypeError):
                continue
        self.masuk.put(None)        # server mati: ikut tutup

    def periksa(self):
        try:
            while True:
                teks = self.masuk.get_nowait()
                if teks is None:
                    self.akar.destroy()
                    return
                self.tulis(teks)
        except queue.Empty:
            pass
        self.akar.after(40, self.periksa)

    def tulis(self, teks):
        self.kanvas.delete("all")
        if self.hapus:
            self.akar.after_cancel(self.hapus)
            self.hapus = None
        if not teks:
            return
        x, y, g = self.l // 2, self.h - 12, max(2, self.ukuran // 12)
        gaya = dict(text=teks, anchor="s", justify="center", width=int(self.l * .7),
                    font=("Segoe UI Semibold", -self.ukuran))
        for dx in range(-g, g + 1):
            for dy in range(-g, g + 1):
                if 0 < dx * dx + dy * dy <= g * g + 1:
                    self.kanvas.create_text(x + dx, y + dy, fill="#0b0912", **gaya)
        self.kanvas.create_text(x, y, fill="#ffffff", **gaya)
        self.akar.attributes("-topmost", True)
        self.hapus = self.akar.after(PALING_LAMA, lambda: self.tulis(""))


if __name__ == "__main__":
    Layar().akar.mainloop()
