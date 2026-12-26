"""Bola yang dilempar pengguna dan dikejar chibi. Hanya fisikanya; jendelanya ada di pojok.py."""
import math

from .badan import jepit

GRAVITASI = 2600.
JARI = 36.              # jari-jari, dalam satuan gambar
RAIH = 105.             # bola memantul sejauh ini dari tempat terjauh yang bisa dia datangi, jadi selalu terjangkau
PANTUL, GESEK = .68, 1.1
TERCEPAT = 3200.
SENDIRI = 40.           # detik tanpa kamu sentuh sebelum permainannya selesai


class Bola:
    def __init__(self, x, z, skala=1.):
        self.x, self.z, self.skala = x, z, skala        # z = tinggi sisi bawahnya dari lantai
        self.vx = self.vz = self.putar = 0.0
        self.dipegang = False
        self.sepi = 0.0                                 # sudah berapa lama tidak kamu sentuh

    @property
    def jari(self):
        return JARI * self.skala

    def pegang(self, x, z):
        self.x, self.z, self.vx, self.vz, self.dipegang, self.sepi = x, max(0., z), 0.0, 0.0, True, 0.0

    def lempar(self, vx, vz):
        s = TERCEPAT * self.skala
        self.vx, self.vz, self.dipegang, self.sepi = jepit(vx, -s, s), jepit(vz, -s, s), False, 0.0

    def tendang(self, arah, kuat=1.):
        self.vx, self.vz = arah * 620 * kuat * self.skala, 1050 * kuat * self.skala

    def langkah(self, dt, kiri, kanan, langit=0.):
        if self.dipegang:
            return
        self.sepi += dt
        s, r = self.skala, self.jari
        if self.z > 0 or self.vz:
            self.vz -= GRAVITASI * s * dt
            self.z += self.vz * dt
            if self.z <= 0:
                self.z, self.vz = 0.0, -self.vz * PANTUL if self.vz < -160 * s else 0.0
                self.vx *= .9
            if langit and self.z > langit - 2 * r and self.vz > 0:
                self.z, self.vz = langit - 2 * r, -self.vz * PANTUL
        else:
            self.vx *= math.exp(-dt * GESEK)
            if abs(self.vx) < 12 * s:
                self.vx = 0.0
        self.x += self.vx * dt
        if not kiri + r <= self.x <= kanan - r:
            self.x, self.vx = jepit(self.x, kiri + r, kanan - r), -self.vx * PANTUL
        self.putar += self.vx * dt / r
