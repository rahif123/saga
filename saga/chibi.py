"""Tsumii versi chibi: badan kecil yang berjalan-jalan di tepi bawah layar.

Gambarnya berupa bagian-bagian terpisah (alat/gambar_chibi.py) yang dirangkai ulang setiap saat:
kaki dan tangan berputar di sendinya, rambut melentur, mukanya berganti sesuai suasana hati.
"""
import array
import json
import math
import random

import moderngl
from PIL import Image

from .badan import AKAR, EKSPRESI, TITIK, halus, jepit

_data = json.loads((AKAR / "web/chibi.json").read_text("utf-8"))
BAGIAN = _data["bagian"]            # x, y, lebar, tinggi di lembar; lalu sudut kiri atasnya dari titik pegangan
SATUAN, VERSI, TINGGI_VERSI = _data["satuan"], _data["versi"], _data["tinggi_versi"]    # tiap bagian digambar beberapa kali, bersusun ke bawah
LEMBAR = AKAR / "web/chibi.webp"
LANTAI, TINGGI = 410., 380.         # letak lantai dan tinggi badan berdiri, dalam satuan gambar
UKURAN = {"Kecil": .17, "Sedang": .22, "Besar": .28}    # tinggi badan dibanding tinggi layar
TURUN = {"berdiri": 0., "duduk": 18., "rebah": 94.}    # seberapa rendah kepalanya di tiap pose
PAHA, TELAPAK = 14., ((14, 23.), (-10, 23.))            # panjang paha; ujung jari dan tumit dari lutut
LANGKAH = {"jalan": (34, 34, .5), "lari": (58, 74, .32)}       # ayunan pinggul, tekukan lutut, detik per putaran
LAJU = {k: 4 * (PAHA + 23) * math.sin(math.radians(a)) / t for k, (a, _, t) in LANGKAH.items()}     # supaya telapaknya tidak meluncur
GRAVITASI = 4700.
LAMA = {"diam": (1.5, 5), "duduk": (9, 24), "rebah": (12, 30)}


class GerakChibi:
    """Apa yang sedang dia lakukan dan di mana. Tidak tahu apa-apa soal jendela, jadi bisa diuji sendiri."""

    def __init__(self, lantai=(0., 1000.), skala=1., x=500., acak=random):
        self.acak, self.lantai, self.skala, self.x = acak, lantai, skala, x
        self.z = self.vz = self.vx = 0.0        # tinggi dari lantai dan lajunya
        self.arah = -1
        self.t = self.fase = self.sejak = 0.0
        self.keadaan, self.sampai, self.tujuan = "diam", 2.0, x
        self.nama = "netral"
        self.sibuk = self.mau_tidur = self.pergi = self.tetap = False
        self.mulut = self.tarik = self.angkat = self.laju = 0.0
        self.pegas = [0.0, 0.0]                 # gepeng (+) atau memanjang (-)
        self.kedip = (-9.0, 1.5)
        self.kursor = x
        self.hentak = -9.0
        self.pejam = 0.0
        self.mulai_pergi = None
        self.hadap = 0.0                        # -1 kiri, 0 depan, 1 kanan
        self.lihat = [0.0, 0.0]
        self.pandang = (0.0, 0.0)
        self.balik = -9.0                       # sedang membuang muka

    # perintah dari luar
    def ekspresi(self, nama, lakukan=False):
        self.nama = nama if nama in EKSPRESI else "netral"
        if not lakukan:
            return
        if self.nama == "kesal":
            self.hentak = self.t
        elif self.nama in ("senyum", "tertawa", "kaget"):
            self.lompat()
        elif self.nama == "malu":
            self.balik = self.t                 # membuang muka sebentar

    def lakukan(self, nama):
        if nama in ("tengok", "miring") and self.keadaan == "diam":
            self.arah = 1 if self.kursor > self.x else -1
        elif nama == "lompat":
            self.lompat()

    def lompat(self, laju=600.):
        if self.keadaan in ("diam", "duduk") and self.z == 0:
            self.vz = laju * self.skala
            self.pegas[1] -= 4

    def pergi_ke(self, x, lari=False):
        self.tujuan = jepit(x, *self.lantai)
        self.ganti("lari" if lari else "jalan")

    def jatuhkan(self, z, vx=0.):
        self.z, self.vz, self.vx = max(z, 1.), 0.0, vx
        self.ganti("jatuh")

    def seret(self, x, z):
        self.x, self.z = jepit(x, *self.lantai), max(0., z)
        if self.keadaan != "diseret":
            self.ganti("diseret")

    # isi kepalanya
    def ganti(self, keadaan):
        if self.pose_dari(keadaan) != self.pose_dari(self.keadaan):
            self.pegas[1] += 3.2                # badan menekuk sedikit, menutupi pergantian gambar
        self.keadaan, self.sejak = keadaan, self.t
        if keadaan in LAMA:
            self.sampai = self.t + self.acak.uniform(*LAMA[keadaan])

    @staticmethod
    def pose_dari(keadaan):
        return keadaan if keadaan in TURUN else "berdiri"

    @property
    def pose(self):
        return self.pose_dari(self.keadaan)

    def pilih(self):
        if self.keadaan in ("jalan", "lari"):
            return self.ganti(self.acak.choices(("diam", "duduk", "rebah"), (5, 3, 1))[0])
        if self.tetap:
            return self.ganti(self.acak.choices(("diam", "duduk", "rebah"), (2, 5, 2))[0])
        if self.keadaan == "rebah" or self.keadaan == "diam" and self.acak.random() < .2:
            return self.ganti("duduk")
        a, b = self.lantai
        x = self.kursor + self.acak.choice((-1, 1)) * 230 * self.skala if self.acak.random() < .25 else self.acak.uniform(a, b)
        if abs(x - self.x) < (b - a) * .08:
            x = self.x + math.copysign((b - a) * .2, (a + b) / 2 - self.x)
        self.pergi_ke(x, self.acak.random() < .3)

    def _putuskan(self):
        k = self.keadaan
        if k in ("diseret", "jatuh"):
            return
        if self.mau_tidur:
            if k != "rebah":
                self.ganti("rebah")
        elif self.sibuk:
            if k in ("jalan", "lari"):
                self.ganti("diam")
            elif k == "rebah":
                self.ganti("duduk")
            if self.keadaan == "diam" and self.t - self.sejak < .05:
                self.arah = 1 if self.kursor > self.x else -1
            self.sampai = max(self.sampai, self.t + 1.5)
        elif k in ("jalan", "lari"):
            if self.tetap or (self.tujuan - self.x) * self.arah <= 0 and self.t - self.sejak > .05:
                self.pilih()
        elif self.t > self.sampai and self.z == 0:
            self.pilih()

    def langkah(self, dt):
        """Majukan waktu; hasilnya semua yang perlu digambar."""
        dt = jepit(dt, 0, .05)
        self.t = t = self.t + dt
        self._putuskan()
        k, s = self.keadaan, self.skala

        # badan
        if k in LANGKAH:
            if t - self.sejak <= dt * 1.5:
                self.arah = 1 if self.tujuan > self.x else -1
            sisa = abs(self.tujuan - self.x)
            self.laju += (LAJU[k] - self.laju) * (1 - math.exp(-dt * 9))
            self.x += self.arah * min(sisa, self.laju * s * dt)
            self.fase += dt * 2 * math.pi / LANGKAH[k][2] * self.laju / LAJU[k]
        else:
            self.laju = 0.0
        if k == "jatuh":
            self.x += self.vx * dt
            if not self.lantai[0] < self.x < self.lantai[1]:
                self.vx *= -.5                  # memantul di tepi layar
            self.x = jepit(self.x, *self.lantai)
        if k != "diseret" and (self.z > 0 or self.vz):
            self.vz -= GRAVITASI * s * dt
            self.z += self.vz * dt
            if self.z <= 0:
                keras = min(1., -self.vz / (2700 * s))
                self.z = self.vz = self.vx = 0.0
                self.pegas[1] += 3 + 9 * keras
                if k == "jatuh":
                    self.ganti("diam")
        k = self.keadaan
        if self.pergi:
            self.mulai_pergi = self.mulai_pergi or t
            self.angkat = 1.2 * halus((t - self.mulai_pergi) / .5)     # tenggelam di balik tepi layar
        p = self.pegas
        p[1] += (-p[0] * 420 - p[1] * 24) * dt
        p[0] = jepit(p[0] + p[1] * dt, -.18, .3)

        # menoleh: ke arah jalannya, atau sedikit mengikuti kursor
        dekat = jepit((self.kursor - self.x) / (700 * s), -1, 1)
        if k in LANGKAH:
            tuju = float(self.arah)
        elif k in ("diseret", "jatuh"):
            tuju = .35 * math.sin(t * 3)
        elif t - self.balik < 2.2:
            tuju = -.95 if dekat > 0 else .95
        else:
            tuju = 0. if self.mau_tidur else dekat * .45
        self.hadap += (tuju - self.hadap) * (1 - math.exp(-dt * 11))
        lihat = (0., 0.) if self.mau_tidur or k in LANGKAH else (dekat * 3.5, jepit(self.pandang[1], -1, 1) * 3)
        for i in (0, 1):
            self.lihat[i] += (lihat[i] - self.lihat[i]) * (1 - math.exp(-dt * 9))

        # kaki dan tangan, dalam derajat; positif berarti ke depan
        jalan, turun, condong, oleng = self.laju / LAJU[k] if k in LANGKAH else 0., 0., 0., 0.
        napas = math.sin(t * (1.3 if k == "rebah" else 2.1))
        kaki, lengan, angguk = [(0, 0), (0, 0)], [14 + 2 * napas, 14 + 2 * napas], 0.8 * math.sin(t * .9)
        if k in LANGKAH:
            a, b, _ = LANGKAH[k]
            kaki = [(a * jalan * math.sin(f), b * jalan * max(0., math.cos(f)) ** 1.4) for f in (self.fase, self.fase + math.pi)]
            ayun = (24 if k == "jalan" else 58) * jalan * math.sin(self.fase)
            lengan = [-ayun, ayun]              # dekat berlawanan dengan kaki dekat
            condong, angguk = (2. if k == "jalan" else 9.) * jalan, 1.6 * math.sin(self.fase * 2)
            oleng = (4.5 if k == "jalan" else 2.5) * jalan * math.sin(self.fase)       # berjalan megal-megol
        elif k in ("diseret", "jatuh"):
            kaki = [(16 * math.sin(t * 11 + f), 24 + 20 * math.sin(t * 11 + f + 1)) for f in (0, 2.6)]
            lengan = [95 + 14 * math.sin(t * 13), 95 - 14 * math.sin(t * 13)]
        elif t - self.hentak < 1.1:             # menghentak-hentakkan kaki
            f = math.sin((t - self.hentak) * 22)
            kaki, lengan = [(24 * max(0., q), 50 * max(0., q)) for q in (f, -f)], [34 + 6 * f, 34 - 6 * f]
        elif self.z > 0:
            kaki, lengan = [(14, 34), (-10, 20)], [70, 70]
        elif self.nama == "kesal":
            lengan = [30, 30]
        elif self.nama in ("tertawa", "senyum") and self.sibuk:
            lengan = [26 + 12 * math.sin(t * 9)] * 2
        kaki = [tuple(math.radians(x) for x in q) for q in kaki]
        if self.pose == "berdiri" and k not in ("diseret", "jatuh"):    # telapak terendah tetap di lantai
            turun = PAHA + 23 - max(PAHA * math.cos(a) + y * math.cos(a - b) - x * math.sin(a - b) * (k in LANGKAH) for a, b in kaki for x, y in TELAPAK)
            if k == "lari":
                turun -= 12 * abs(math.sin(self.fase + .6)) * jalan

        # mata: berkedip, atau terpejam saat tidur
        if t > self.kedip[1]:
            self.kedip = (t, t + (.3 if self.acak.random() > .85 else self.acak.uniform(1.8, 5)))
        u = t - self.kedip[0]
        kedip = halus(u / .06) * (1 - halus((u - .11) / .1))
        self.pejam += ((1. if self.mau_tidur else 0.) - self.pejam) * (1 - math.exp(-dt * 4))
        rambut = 4 * math.sin(t * 1.4) - self.hadap * (0 if k not in LANGKAH else 8 if k == "jalan" else 34) * jalan
        if k in LANGKAH:
            rambut += (5 if k == "jalan" else 9) * math.sin(self.fase * 2 - .9)
        elif k in ("diseret", "jatuh"):
            rambut += 9 * math.sin(t * 7) - self.tarik * 5
        return {"pose": self.pose, "raut": self.nama, "hadap": self.hadap, "lihat": tuple(self.lihat), "kaki": kaki, "lengan": [math.radians(x) for x in lengan],
                "samping": k in LANGKAH, "turun": turun, "condong": math.radians(condong * self.hadap + oleng), "versi": int(t * (3 if self.mau_tidur else 6)) % VERSI, "angguk": math.radians(angguk + 4 * self.pejam),
                "napas": napas, "gepeng": p[0] + self.mulut * .02, "putar": math.radians(jepit(self.tarik * 3.2, -32, 32)) if k in ("diseret", "jatuh") else 0.,
                "mulut": self.mulut, "pejam": max(kedip, self.pejam), "tidur": self.pejam > .6, "rambut": rambut, "tenggelam": self.angkat}


def letak_kepala(g, badan):
    """Tinggi ujung rambut dari lantai dan jaraknya dari tengah, dalam piksel layar; dipakai untuk menaruh balon."""
    s = badan / TINGGI
    return int((TINGGI - TURUN[g.pose]) * s) + 2, 0


# --- gambar ------------------------------------------------------------------
# Matriks 2x3 (a, b, c, d, e, f): x' = a*x + c*y + e, y' = b*x + d*y + f.
def kali(m, n):
    a, b, c, d, e, f = m
    p, q, r, s, t, u = n
    return a * p + c * q, b * p + d * q, a * r + c * s, b * r + d * s, a * t + c * u + e, b * t + d * u + f


def taruh(x, y, putar=0., sx=1., sy=1.):
    c, s = math.cos(putar), math.sin(putar)
    return c * sx, s * sx, -s * sy, c * sy, x, y


TITIK_BAGIAN = """#version 330
in vec2 a; out vec2 uv, diWajah;
uniform vec4 potong; uniform vec2 pegang, lembar, layar; uniform float satuan;
uniform mat3x2 m;
uniform vec3 lentur;    // geser mendatar, mulai dari y, penuh di y
uniform vec4 toleh;     // geser bagian tengah: jarak, lebar penuh, lebar habis, mulai dari y
uniform vec2 tekuk;     // sudut lutut, letak lutut
uniform vec3 muka;      // letak raut di kepala: x, y, skala y; 0 berarti bukan raut
void main(){
  uv = (potong.xy + a*potong.zw) / lembar;
  vec2 q = pegang + a*potong.zw/satuan;
  diWajah = muka.z > 0. ? (q*vec2(1., muka.z) + muka.xy + vec2(0., 82.))/vec2(96., 82.) : vec2(0.);
  float x = q.x;
  q.x += toleh.x * (1. - smoothstep(toleh.y, toleh.z, abs(x))) * smoothstep(toleh.w, toleh.w + 60., q.y);
  float w = smoothstep(lentur.y, lentur.z, q.y);
  q.x += lentur.x * w; q.y -= abs(lentur.x) * w * .22;
  float s = tekuk.x * smoothstep(-8., 8., q.y - tekuk.y), c = cos(s); s = sin(s);
  q = vec2(q.x*c - (q.y - tekuk.y)*s, tekuk.y + q.x*s + (q.y - tekuk.y)*c);
  gl_Position = vec4((m * vec3(q, 1.))/layar*2. - 1., 0., 1.);
}"""
WARNA_BAGIAN = """#version 330
in vec2 uv, diWajah; out vec4 h; uniform sampler2D g;
void main(){
  vec2 w = pow(abs(diWajah), vec2(2.5));      // rona dan mata tidak boleh keluar dari wajah saat menoleh
  h = texture(g, uv).bgra * (1. - smoothstep(.95, 1.03, w.x + w.y));
}"""


class KanvasChibi:
    """Merangkai bagian-bagian menurut GerakChibi, ditambah satu lapisan balon. Keluarannya BGRA premultiplied."""

    def __init__(self, lebar, tinggi, badan):
        self.ukuran, self.skala = (lebar, tinggi), badan / TINGGI
        self.versi = 0
        self.gl = gl = moderngl.create_standalone_context()
        self.p = gl.program(vertex_shader=TITIK_BAGIAN, fragment_shader=WARNA_BAGIAN)
        self.p2 = gl.program(vertex_shader=TITIK, fragment_shader="#version 330\nin vec2 v; out vec4 h; uniform sampler2D g;"
                             " void main(){ h = texture(g, vec2(v.x, 1.-v.y)).bgra; }")
        kx, ky = 12, 16
        jala = [v for i in range(kx) for j in range(ky) for u, w in ((0, 0), (1, 0), (0, 1), (1, 0), (1, 1), (0, 1)) for v in ((i + u) / kx, (j + w) / ky)]
        self.v = gl.vertex_array(self.p, [(gl.buffer(array.array("f", jala).tobytes()), "2f", "a")])
        self.v2 = gl.vertex_array(self.p2, [(gl.buffer(array.array("f", [-1, -1, 3, -1, -1, 3]).tobytes()), "2f", "a")])
        im = Image.open(LEMBAR).convert("RGBA")
        self.t = gl.texture(im.size, 4, im.convert("RGBa").tobytes())
        self.t.build_mipmaps(max_level=2)
        self.t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        self.lapis = gl.texture(self.ukuran, 4, bytes(lebar * tinggi * 4))
        # Tepi potongan bergerak bebas, jadi dihaluskan dengan 4 contoh per piksel.
        self.halus = gl.framebuffer([gl.renderbuffer(self.ukuran, 4, samples=4)])
        self.fbo = gl.framebuffer([gl.renderbuffer(self.ukuran, 4)])
        gl.enable(moderngl.BLEND)
        gl.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA
        for n, v in (("lembar", im.size), ("layar", self.ukuran), ("satuan", SATUAN)):
            self.p[n].value = v

    def pasang_lapis(self, im):
        self.lapis.write(im.convert("RGBa").tobytes())

    def _bagian(self, nama, m, lentur=(0., 0., 1.), toleh=(0., 0., 1., 0.), tekuk=(0., 0.), muka=(0., 0., 0.)):
        x, y, l, t, px, py = BAGIAN[nama]
        for n, v in (("potong", (x, y + self.versi * TINGGI_VERSI, l, t)), ("pegang", (px, py)), ("m", m), ("lentur", lentur), ("toleh", toleh), ("tekuk", tekuk), ("muka", muka)):
            self.p[n].value = v
        self.v.render()

    def gambar(self, d, tujuan):
        self.halus.use()
        self.halus.clear()
        self.t.use()
        self.versi = d["versi"]
        s, g, h, pose = self.skala, d["gepeng"], d["hadap"], d["pose"]
        # Dunia: satuan gambar (y ke bawah) menjadi piksel layar (y ke atas), berpijak di lantai.
        dunia = kali((s * (1 + g * .6), 0, 0, -s * (1 - g), self.ukuran[0] / 2, 4 - d["tenggelam"] * TINGGI * s), taruh(0, -330, d["putar"]))
        dunia = kali(dunia, taruh(-200, 330 - LANTAI + d["turun"]))
        rendah, n = TURUN[pose], d["napas"]
        pinggang = kali(dunia, taruh(200, 372 + rendah, d["condong"], 1 - .08 * abs(h), 1 + .012 * n))
        batang = kali(pinggang, taruh(-200, -372))
        leher = kali(kali(dunia, taruh(200, 372 + rendah, d["condong"])), taruh(0, -72 - .9 * n - d["mulut"] * 2, d["angguk"] - d["condong"] * .5 + h * .02))
        depan = h * 14
        if pose == "rebah":
            self._bagian("rambut_rebah", kali(dunia, taruh(200, LANTAI, 0, 1, 1 + .015 * n)))
        else:
            self._bagian("belakang", kali(leher, taruh(-h * 7, 3)), lentur=(d["rambut"], -90., 85.))
        if pose == "berdiri":
            samping = d["samping"]
            mata_angin = 1 if h >= 0 else -1
            jarak = (8, 9) if samping else (14, 14)
            a_dekat, a_jauh = d["lengan"]
            if samping:                         # tangan yang jauh tertutup badan
                self._bagian("lengan_jauh", kali(batang, taruh(200 + 25 * mata_angin, 307, -a_jauh * mata_angin, mata_angin)))
            for sisi, (a, b) in ((1, d["kaki"][1]), (-1, d["kaki"][0])):
                cermin = mata_angin if samping else sisi
                x = 200 + sisi * (jarak[0] if sisi < 0 else jarak[1]) * (mata_angin if samping else 1)
                self._bagian("kaki_jauh" if samping and sisi > 0 else "kaki", kali(dunia, kali(taruh(x, 372, 0, cermin), taruh(0, 0, -a))), tekuk=(b, PAHA))
        if pose != "rebah":
            self._bagian("badan", pinggang, toleh=(depan * .6, 14., 46., -200.))
        if pose == "berdiri":
            if samping:
                self._bagian("lengan", kali(batang, taruh(200 - 26 * mata_angin, 307, -a_dekat * mata_angin, mata_angin)))
            else:
                for sisi, a in ((-1, a_dekat), (1, a_jauh)):
                    self._bagian("lengan", kali(batang, taruh(200 + sisi * 30, 307, -a * sisi, -sisi)))
        elif pose == "duduk":
            self._bagian("kaki_duduk", kali(dunia, taruh(200, LANTAI)))
            self._bagian("kucing", pinggang)
        # muka: raut, kedip, dan mulut bergeser bersama arah tolehnya
        self._bagian("wajah", leher)
        lx, ly = d["lihat"]
        dx, raut, pejam = depan + lx, d["raut"], d["pejam"]
        if pejam > .55 and raut != "tertawa":
            nama, y, sy = "muka_tutup", -60 + ly, 1.
        else:
            nama, y, sy = "muka_" + raut, -60 + ly + 5 * pejam, 1 - .5 * pejam
        self._bagian(nama, kali(leher, taruh(dx, y, 0, 1, sy)), muka=(dx, y, sy))
        if d["mulut"] > .08:
            self._bagian("mulut_buka", kali(leher, taruh(dx * 1.15, -32 + ly, 0, .7 + .3 * d["mulut"], .35 + .75 * d["mulut"])))
        else:
            self._bagian("mulut_tidur" if d["tidur"] else "mulut_" + raut, kali(leher, taruh(dx * 1.15, -32 + ly)))
        self._bagian("poni", leher, lentur=(d["rambut"] * .3, -80., 45.), toleh=(depan * .6, 60., 84., -180.))
        if pose == "rebah":
            self._bagian("lengan_rebah", kali(dunia, taruh(200, LANTAI)))
        self.lapis.use()
        self.v2.render()
        self.gl.copy_framebuffer(self.fbo, self.halus)
        self.fbo.read_into(tujuan, components=4)

    def tutup(self):
        self.gl.release()
