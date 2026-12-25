"""Tsumii versi chibi: badan kecil yang berjalan-jalan di tepi bawah layar.

Gambarnya hanya empat pose diam. Kakinya dipisah dari badan lalu digerakkan lewat sendi pinggul dan
lutut, sehingga satu gambar kaki cukup untuk seluruh langkah berjalan dan berlari.
"""
import array
import math
import random

import moderngl
from PIL import Image

from .badan import AKAR, EKSPRESI, TITIK, halus, jepit

LEMBAR = AKAR / "web/chibi.webp"
TINGGI = 250.                       # tinggi badan berdiri di gambar aslinya, dalam piksel
UKURAN = {"Kecil": .17, "Sedang": .22, "Besar": .28}    # tinggi badan dibanding tinggi layar

# Potongan di lembar gambar: x, y, lebar, tinggi, lalu letak sudut kiri atasnya di gambar pose.
POTONG = {
    "jalan": (4, 4, 149, 200, 0, 0), "jalan_kaki": (161, 4, 46, 75, 84, 179), "jalan_pejam": (280, 220, 26, 26, 85, 76),
    "lari": (215, 4, 168, 191, 5, 5), "lari_kaki": (391, 4, 53, 73, 96, 174), "lari_pejam": (314, 220, 28, 26, 114, 76),
    "duduk": (452, 4, 152, 208, 8, 6), "rebah": (4, 220, 268, 184, 8, 6), "rebah_pejam": (350, 220, 28, 26, 94, 128),
}
# pusat: titik di lantai yang jadi pegangan. kepala: letak ujung rambut dari pusat. poros: titik tumpu napas dan condong.
# rambut: tengah, mulai, penuh, sisi (1 = hanya di belakang), atas, bawah.
POSE = {
    "jalan": {"pusat": (94, 251), "kepala": (-8, 249), "poros": (92, 188), "mulut": (109.5, 105.5, 8), "rambut": (84, 8, 74, 1, 50, 185),
              "kaki": {"dekat": (99, 187), "jauh": (86, 187), "pinggul": (99, 187), "lutut": (103, 219), "luruskan": 8.6}},
    "lari": {"pusat": (102, 246), "kepala": (18, 239), "poros": (102, 183), "mulut": (135, 106.5, 8), "rambut": (110, 10, 100, 1, 30, 150),
             "kaki": {"dekat": (111, 182), "jauh": (94, 181), "pinggul": (114, 183), "lutut": (121, 213), "luruskan": 17.7}},
    "duduk": {"pusat": (83, 212), "kepala": (-8, 204), "poros": (83, 206), "mulut": (75, 110.5, 9), "rambut": (83, 45, 75, 0, 60, 170)},
    "rebah": {"pusat": (141, 187), "kepala": (-8, 180), "poros": (141, 187), "mulut": (130, 158, 9), "rambut": (0, 1, 2, 0, 900, 901)},
}
RUAS = 32.                          # panjang paha, sama dengan panjang betis
TELAPAK = ((18, 33.5), (-9, 30.5))  # ujung jari dan tumit dari lutut: ke depan, ke bawah
LANGKAH = {"jalan": (24, 40, .78), "lari": (40, 84, .46)}       # ayunan pinggul, tekukan lutut, detik per putaran
LAJU = {k: 4 * 2 * RUAS * math.sin(math.radians(a)) / t for k, (a, _, t) in LANGKAH.items()}      # supaya telapaknya tidak meluncur
GRAVITASI = 2600.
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

    # perintah dari luar
    def ekspresi(self, nama, lakukan=False):
        self.nama = nama if nama in EKSPRESI else "netral"
        if not lakukan:
            return
        if self.keadaan == "duduk" and self.nama in ("kesal", "kaget", "malu", "khawatir"):
            self.ganti("diam")                  # pose duduknya tersenyum, tidak cocok untuk raut ini
            self.sejak -= 1
        if self.nama == "kesal":
            self.hentak = self.t
        elif self.nama in ("senyum", "tertawa", "kaget"):
            self.lompat()
        elif self.nama == "malu" and self.keadaan == "diam":
            self.arah = -1 if self.kursor > self.x else 1       # membuang muka

    def lakukan(self, nama):
        if nama in ("tengok", "miring") and self.keadaan == "diam":
            self.arah = 1 if self.kursor > self.x else -1
        elif nama == "lompat":
            self.lompat()

    def lompat(self, laju=330.):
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
        return {"diam": "jalan", "diseret": "lari", "jatuh": "lari"}.get(keadaan, keadaan)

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
        x = self.kursor + self.acak.choice((-1, 1)) * 130 * self.skala if self.acak.random() < .25 else self.acak.uniform(a, b)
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
                keras = min(1., -self.vz / (1500 * s))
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

        # kaki
        kaki, turun, condong = None, 0.0, 0.0
        if self.pose in LANGKAH:
            if k in LANGKAH:
                a, b, _ = LANGKAH[k]
                a *= self.laju / LAJU[k]
                sendi = [(a * math.sin(f), b * max(0., math.cos(f)) ** 1.4 + 3) for f in (self.fase, self.fase + math.pi)]
                condong = 3.0 if k == "jalan" else 5.0
            elif k in ("diseret", "jatuh"):
                sendi = [(14 * math.sin(t * w + f) - 4, 30 + 22 * math.sin(t * w + f + 1)) for w, f in ((11, 0), (11, 2.6))]
            elif t - self.hentak < 1.1:         # menghentak-hentakkan kaki
                f = (t - self.hentak) * 22
                sendi = [(26 * max(0., g), 46 * max(0., g)) for g in (math.sin(f), -math.sin(f))]
            else:
                sendi = [(3, 0), (-5, 0)]
            kaki = [tuple(math.radians(x) for x in q) for q in sendi]
            if k not in ("diseret", "jatuh"):
                turun = 2 * RUAS - max(RUAS * math.cos(a) + y * math.cos(a - b) - x * math.sin(a - b) for a, b in kaki for x, y in TELAPAK)      # telapak terendah tetap di lantai
                if k == "lari":
                    turun -= 9 * abs(math.sin(self.fase + .6)) * self.laju / LAJU[k]

        # mata: berkedip, atau terpejam saat tidur
        if t > self.kedip[1]:
            self.kedip = (t, t + (.3 if self.acak.random() > .85 else self.acak.uniform(1.8, 5)))
        u = t - self.kedip[0]
        kedip = halus(u / .06) * (1 - halus((u - .11) / .1))
        self.pejam += ((1. if self.mau_tidur else 0.) - self.pejam) * (1 - math.exp(-dt * 4))
        napas = math.sin(t * (1.3 if self.keadaan == "rebah" else 2.1))
        return {"pose": self.pose, "arah": self.arah if self.pose in LANGKAH else 1, "kaki": kaki, "turun": turun,
                "condong": math.radians(condong + (1.2 * math.sin(self.fase) if k == "jalan" else .7 * napas if self.pose in LANGKAH else 0)),
                "putar": math.radians(jepit(self.tarik * 3.2, -32, 32)) if k in ("diseret", "jatuh") else 0.,
                "napas": napas * (.012 if self.pose != "rebah" else .02), "gepeng": p[0] + self.mulut * .025,
                "mulut": self.mulut, "pejam": max(kedip, self.pejam), "ayun": self._ayun(k), "tenggelam": self.angkat}

    def _ayun(self, k):
        """Ayunan ujung rambut ke belakang, dalam piksel gambar."""
        t = self.t
        if k in LANGKAH:
            return (3.5 if k == "jalan" else 6) * math.sin(self.fase * 2 - .9) - (2 if k == "jalan" else 3)
        return 1.6 * math.sin(t * 1.4) + (5 * math.sin(t * 7) if k in ("diseret", "jatuh") else 0)


TITIK_BAGIAN = """#version 330
in vec2 a; out vec2 uv; out vec2 q0;
uniform vec4 potong; uniform vec2 asal, lembar, layar, pusat, poros, skala, pinggul, lutut, pangkal, sendi, letak;
uniform vec4 rambut; uniform vec2 rambutY; uniform float ayun, condong, napas, turun, arah, putar; uniform bool kaki;
vec2 pusar(vec2 p, vec2 c, float s){ p -= c; float x = cos(s), y = sin(s); return c + vec2(p.x*x - p.y*y, p.x*y + p.y*x); }
void main(){
  uv = (potong.xy + a*potong.zw) / lembar;
  vec2 q = q0 = asal + a*potong.zw;
  if(kaki){
    q = pusar(q, lutut, sendi.y * smoothstep(-9., 9., q.y - lutut.y));
    q = pusar(q, pinggul, -sendi.x) + pangkal - pinggul;
  } else {
    float d = rambut.w > .5 ? rambut.x - q.x : abs(q.x - rambut.x);
    q.x += ayun * smoothstep(rambut.y, rambut.z, d) * smoothstep(rambutY.x, rambutY.y, q.y);
    q.y = poros.y - (poros.y - q.y) * (1. + napas);
    q = pusar(q, poros, condong);
  }
  vec2 o = vec2(q.x - pusat.x, pusat.y - q.y - turun);       // y ke atas dari lantai
  o = pusar(o, vec2(0., 210.), -putar);
  o.x *= arah;
  vec2 p = letak + o*skala;
  gl_Position = vec4(p/layar*2. - 1., 0., 1.);
}"""
WARNA_BAGIAN = """#version 330
in vec2 uv; in vec2 q0; out vec4 h;
uniform sampler2D g; uniform vec2 lembar; uniform vec3 mulut; uniform vec4 potong, tambal; uniform vec2 tambalDi, asal;
uniform float buka, pejam; uniform vec3 terang;
void main(){
  vec2 d = q0 - mulut.xy;
  float w = 1. - smoothstep(.45, 1., length(d)/mulut.z);
  vec2 q = q0; q.y = mulut.y + d.y / (1. + buka*w);
  vec4 c = texture(g, (potong.xy + q - asal)/lembar);
  vec2 k = (q0 - tambal.xy)/tambal.zw;
  if(pejam > 0. && all(greaterThan(k, vec2(.06))) && all(lessThan(k, vec2(.94)))) c = mix(c, texture(g, (tambalDi + q0 - tambal.xy)/lembar), pejam);
  h = vec4(c.rgb*terang, c.a).bgra;
}"""


class KanvasChibi:
    """Menggambar pose dari GerakChibi dan satu lapisan balon. Keluarannya BGRA premultiplied."""

    def __init__(self, lebar, tinggi, badan):
        self.ukuran, self.skala = (lebar, tinggi), badan / TINGGI
        self.gl = gl = moderngl.create_standalone_context()
        self.p = gl.program(vertex_shader=TITIK_BAGIAN, fragment_shader=WARNA_BAGIAN)
        self.p2 = gl.program(vertex_shader=TITIK, fragment_shader="#version 330\nin vec2 v; out vec4 h; uniform sampler2D g;"
                             " void main(){ h = texture(g, vec2(v.x, 1.-v.y)).bgra; }")
        kx, ky = 14, 22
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
        self._pasang(lembar=im.size, layar=self.ukuran, letak=(lebar / 2, 1.))

    def _pasang(self, **nilai):
        for n, v in nilai.items():
            if n in self.p:
                self.p[n].value = v

    def pasang_lapis(self, im):
        self.lapis.write(im.convert("RGBa").tobytes())

    def _bagian(self, nama, **nilai):
        x, y, l, t, ax, ay = POTONG[nama]
        self._pasang(potong=(x, y, l, t), asal=(ax, ay), **nilai)
        self.v.render()

    def gambar(self, d, tujuan):
        self.halus.use()
        self.halus.clear()
        self.t.use()
        o, s, g = POSE[d["pose"]], self.skala, d["gepeng"]
        r = o["rambut"]
        self._pasang(pusat=o["pusat"], poros=o["poros"], skala=(s * (1 + g * .6), s * (1 - g)), arah=float(d["arah"]), putar=d["putar"],
                     turun=d["turun"] + d["tenggelam"] * TINGGI, rambut=r[:4], rambutY=r[4:], ayun=-d["ayun"], condong=d["condong"], napas=d["napas"], mulut=o["mulut"])
        if d["kaki"]:
            k = o["kaki"]
            self._pasang(kaki=True, buka=0., pejam=0., pinggul=k["pinggul"], lutut=k["lutut"])
            for (a, b), sisi, terang in ((d["kaki"][1], "jauh", (.88, .74, .78)), (d["kaki"][0], "dekat", (1., 1., 1.))):
                self._bagian(d["pose"] + "_kaki", sendi=(a - math.radians(k["luruskan"]), b), pangkal=k[sisi], terang=terang)
        t = POTONG.get(d["pose"] + "_pejam")
        if t:
            self._pasang(tambal=(t[4], t[5], t[2], t[3]), tambalDi=t[:2])
        self._bagian(d["pose"], kaki=False, buka=d["mulut"] * 1.5, pejam=d["pejam"] if t else 0., terang=(1., 1., 1.))
        self.lapis.use()
        self.v2.render()
        self.gl.copy_framebuffer(self.fbo, self.halus)
        self.fbo.read_into(tujuan, components=4)

    def tutup(self):
        self.gl.release()
