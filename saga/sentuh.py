"""Membedakan elusan, colekan bertubi-tubi, dan gerak kursor biasa."""
from collections import deque


class Sentuhan:
    BALIK, JARAK, SELAMA, LEPAS = 3, 10, 1.6, .8      # kursor harus bolak-balik sekian kali, sejauh sekian piksel, dalam sekian detik
    COLEK, CEPAT = 4, 2.5

    def __init__(self):
        self.balikan, self.klik_lalu = deque(), deque()
        self.ujung = self.arah = None
        self.terakhir = -9.0
        self.dielus = False

    def kursor(self, t, di_kepala, x):
        """Dipanggil terus-menerus. True tepat saat elusan dimulai."""
        if self.dielus and t - self.terakhir > self.LEPAS:
            self.dielus = False
        if not di_kepala:
            self.ujung = self.arah = None
            self.balikan.clear()
            return False
        if self.ujung is None:
            self.ujung = x
        elif abs(x - self.ujung) >= self.JARAK:
            arah = 1 if x > self.ujung else -1
            if self.arah and arah != self.arah:
                self.balikan.append(t)
            self.arah, self.ujung = arah, x
            if self.dielus:
                self.terakhir = t
        elif self.arah and (x - self.ujung) * self.arah > 0:
            self.ujung = x                  # ujungnya ikut maju, supaya arah balik langsung terasa
        while self.balikan and t - self.balikan[0] > self.SELAMA:
            self.balikan.popleft()
        if len(self.balikan) >= self.BALIK and not self.dielus:
            self.dielus, self.terakhir = True, t
            return True
        return False

    def klik(self, t):
        """True bila ini colekan yang keterlaluan."""
        self.klik_lalu.append(t)
        while t - self.klik_lalu[0] > self.CEPAT:
            self.klik_lalu.popleft()
        if len(self.klik_lalu) < self.COLEK:
            return False
        self.klik_lalu.clear()
        return True
