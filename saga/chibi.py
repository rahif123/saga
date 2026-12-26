"""Tsumii versi chibi: badan kecil yang berjalan-jalan, memanjat, dan bersembunyi di layar.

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
TURUN = {"berdiri": 0., "duduk": 18., "tepi": 34., "rebah": 94., "meja": 40.}    # seberapa rendah kepalanya di tiap pose
PAHA, TELAPAK = 14., ((14, 23.), (-10, 23.))            # panjang paha; ujung jari dan tumit dari lutut
LANGKAH = {"jalan": (34, 34, .5), "lari": (58, 74, .32)}       # ayunan pinggul, tekukan lutut, detik per putaran
LAJU = {k: 4 * (PAHA + 23) * math.sin(math.radians(a)) / t for k, (a, _, t) in LANGKAH.items()}     # supaya telapaknya tidak meluncur
GRAVITASI = 4700.
LAMA = {"diam": (1.5, 5), "duduk": (9, 24), "tepi": (14, 40), "rebah": (12, 30), "meja": (20, 45)}
KEGIATAN = {"duduk": ("boneka", "buku", "teh", "musik"), "tepi": ("buku", "teh", "musik", None, None)}
LAMA_KEGIATAN = 25, 60
BUJUR = {"sembunyi": -175., "intip": -8., "keluar": 165.}     # letak badannya dari garis tempat bersembunyi, dalam satuan gambar
LINTANG = {"sembunyi": -(TINGGI + 25), "intip": -150., "keluar": 0.}
GENGGAM = 205.                      # tinggi tangannya dari telapak kaki saat bergelantungan
PUDAR = 1500.                       # suasana hatinya kembali biasa kira-kira dalam waktu ini (detik)
GUNCANG = 1100.                     # jendela yang digeser lebih cepat dari ini membuatnya terpeleset
PUSING, NGAMBEK = 3.4, 7.           # detik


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
        self.atap, self.alas, self.abaikan = (), None, None     # jendela yang bisa dipijak: (pegangan, kiri, kanan, tinggi); alas = yang sedang dipijak
        self.rencana = None                     # pegangan jendela yang mau dinaiki
        self.goyah = 0.0                        # secepat apa jendela pijakannya bergeser
        self.kejadian = []                      # yang perlu diketahui orang luar: "jatuh", "pusing"
        self.dielus = self.terbentur = False
        self.pusing = self.ngambek = -1.0       # berlangsung sampai saat ini
        self.hati = 0.0                         # -1 sebal .. 1 senang, menurut perlakuan yang diterimanya
        self.akrab = 1                          # 0 canggung .. 3 sangat akrab (akrab.py); chibi web selalu 1
        self.ditinggal = self.sapa = False      # ditinggal: laptopnya tidak disentuh
        self.gaya_elus = None
        self.kegiatan = self.kegiatan_lalu = None
        self.barang = 0.0                       # sebesar apa barangnya sudah muncul
        self.sisi = ()                          # sisi jendela tempat bersembunyi: (pegangan, arah yang terlihat, garis tepinya)
        self.tempat = None                      # (jenis, pegangan, arah, garis): "atas" atau "samping"
        self.tahap, self.tahap_sampai, self.intipan = "keluar", 0.0, 0
        self.geseran, self.dipergoki = 0.0, -99.0
        self.dinding, self.puncak = 1, 0.0
        self.bola = None                        # Bola yang sedang dimainkan
        self.tendang = -9.0
        self.langit = 0.0                       # tinggi layar; 0 berarti belum diketahui
        self.kursor_z = 9999.0

    # pijakan
    @property
    def dasar(self):
        return self.alas[3] if self.alas else 0.0

    @property
    def di_udara(self):
        return self.z > self.dasar or bool(self.vz)

    @property
    def jangkauan(self):
        """Sejauh mana dia bisa berjalan dari tempatnya sekarang."""
        if not self.alas:
            return self.lantai
        a, b = max(self.alas[1], self.lantai[0]), min(self.alas[2], self.lantai[1])
        return (a, b) if a < b else (self.x, self.x)

    def perbarui_atap(self, atap):
        self.atap = tuple(atap)
        if self.alas:
            h = self.alas[0]
            self.alas = next((a for a in atap if a[0] == h and a[1] - 6 <= self.x <= a[2] + 6), None)
            if self.alas is None:
                self.terpeleset()
            elif not self.vz and self.keadaan not in ("intip", "gantung"):
                self.z = self.alas[3]

    def ikut(self, dx, dz, dt):
        """Jendela pijakannya bergeser sekian piksel. Pelan: dia ikut terbawa. Cepat: terpeleset."""
        if not self.alas:
            return
        h, a, b, z = self.alas
        self.alas = (h, a + dx, b + dx, z + dz)
        self.x, self.z = jepit(self.x + dx, *self.lantai), self.z + dz
        self.tujuan += dx
        self.tarik = jepit(self.tarik - dx * .08, -5, 5)
        self.goyah += (math.hypot(dx, dz) / max(dt, .001) - self.goyah) * (1 - math.exp(-dt * 14))
        if self.goyah > GUNCANG * self.skala:
            self.terpeleset(jepit(dx / max(dt, .001) * .3, -700, 700))

    def terpeleset(self, vx=0.):
        self.alas, self.vz, self.vx, self.goyah, self.rencana = None, 0.0, vx, 0.0, None
        self.ekspresi("kaget")
        self.ganti("jatuh")
        self.kejadian.append("jatuh")

    def loncat_ke(self, x, z):
        """Lompatan melengkung yang puncaknya sedikit di atas tujuannya."""
        g, puncak = GRAVITASI * self.skala, max(z, self.z) + 60 * self.skala
        self.vz = math.sqrt(2 * g * (puncak - self.z))
        self.vx = (jepit(x, *self.lantai) - self.x) / (self.vz / g + math.sqrt(2 * (puncak - z) / g))
        self.arah = 1 if self.vx > 0 else -1
        self.z += .1
        self.alas = self.rencana = self.tempat = None
        self.ganti("loncat")

    def turun(self):
        self.abaikan = self.alas and self.alas[0]
        self.loncat_ke(self.x + self.acak.choice((-1, 1)) * 130 * self.skala, 0.)

    def naik(self, atap):
        """Mendekat dulu, baru melompat ke jendela itu."""
        h, a, b, _ = atap
        pinggir = min(50 * self.skala, (b - a) / 2)
        self.pergi_ke(jepit(self.x, a + pinggir, b - pinggir) + self.acak.uniform(-60, 60) * self.skala, True)
        self.rencana = h

    # bersembunyi, memanjat, bergelantungan
    def bersembunyi(self, tempat):
        """Mendekati tempatnya dulu kalau perlu, lalu menghilang di baliknya dan mengintip."""
        jenis, _, arah, garis = tempat
        self.tempat, self.rencana = tempat, None
        if jenis == "samping" and abs(self.x - garis) > 170 * self.skala:
            self.tujuan = jepit(garis + arah * 165 * self.skala, *self.jangkauan)
            return self.ganti("lari")
        self._mulai_sembunyi()

    def _mulai_sembunyi(self):
        jenis, _, arah, garis = self.tempat
        self.geseran = 0. if jenis == "atas" else (self.x - garis) * arah / self.skala
        self.intipan = self.acak.randint(2, 4)
        self.tahap, self.tahap_sampai = "sembunyi", self.t + self.acak.uniform(1.6, 3.5)
        self.ganti("intip")

    def tempat_sembunyi(self):
        a, b = self.lantai
        if self.alas:
            return [("atas", self.alas[0], 0, self.alas[3])]
        tepi = 160 * self.skala                 # lantainya berhenti sebelum badannya melewati tepi layar
        return [("atas", None, 0, 0.), ("samping", None, 1, a - tepi), ("samping", None, -1, b + tepi)] + [("samping", *q) for q in self.sisi] * 2

    def ketahuan(self):
        """Tempat sembunyinya hilang."""
        self.x, self.tempat = jepit(self.x, *self.lantai), None
        self.z = self.dasar
        self.ganti("diam")
        self.ekspresi("kaget", True)

    def _intip(self, dt):
        jenis, h, arah, garis = self.tempat
        s, t = self.skala, self.t
        if jenis == "atas":
            garis = self.dasar
        elif h is not None:
            q = next((q for q in self.sisi if q[:2] == (h, arah)), None)
            if q is None or abs(q[2] - garis) > 40:
                return self.ketahuan()
            garis = q[2]
        self.tempat = jenis, h, arah, garis
        letak = LINTANG if jenis == "atas" else BUJUR
        kepala = self.z + (240 - self.turun_intip) * s
        dekat = math.hypot(self.kursor - self.x, self.kursor_z - kepala) < 260 * s
        if self.tahap != "keluar" and (self.mau_tidur or self.tetap or self.pergi or self.hati > .35 and dekat and self.tahap == "intip"):
            self.tahap = "keluar"               # sedang sayang: dia keluar menyambut
            self.sapa = self.hati > .35
        elif self.tahap == "intip" and dekat and not self.sibuk:
            self.intipan -= 1
            if self.t - self.dipergoki > 25:
                self.dipergoki = self.t
                self.kejadian.append("intip")
            self.tahap, self.tahap_sampai = "sembunyi", t + self.acak.uniform(1.5, 4)
        elif self.tahap == "sembunyi" and (self.sibuk or t > self.tahap_sampai and not dekat):
            if jenis == "atas" and self.geseran < letak["sembunyi"] + 8:        # muncul lagi di tempat lain
                a, b = self.jangkauan
                self.x = jepit(self.x + self.acak.uniform(-260, 260) * s, min(a + 60 * s, (a + b) / 2), max(b - 60 * s, (a + b) / 2))
            self.tahap, self.tahap_sampai = "intip" if self.intipan > 0 or self.sibuk else "keluar", t + self.acak.uniform(4, 9)
        elif self.tahap == "sembunyi" and t > self.tahap_sampai + 12:
            self.tahap = "keluar"
        elif self.tahap == "intip" and t > self.tahap_sampai and not self.sibuk:
            self.intipan -= 1
            self.tahap, self.tahap_sampai = ("sembunyi", t + self.acak.uniform(1, 3)) if self.intipan > 0 else ("keluar", t)
        cepat = 13 if self.tahap == "sembunyi" and dekat else 5
        self.geseran += (letak[self.tahap] - self.geseran) * (1 - math.exp(-dt * cepat))
        if jenis == "atas":
            self.z = garis + self.geseran * s
        else:
            self.x, self.z = garis + arah * self.geseran * s, 0.
        if self.tahap == "keluar" and abs(letak["keluar"] - self.geseran) < 4:
            self.x, self.z, self.tempat = jepit(self.x, *self.lantai), garis if jenis == "atas" else 0., None
            self.ganti("diam")
            if self.sapa:
                self.sapa = False
                self.ekspresi("senyum", True)

    @property
    def turun_intip(self):
        return 40. if self.tempat and self.tempat[0] == "samping" else 0.

    def panjat(self, arah=None):
        """Lari ke tepi layar, lalu memanjatnya."""
        a, b = self.lantai
        self.dinding = arah or (1 if self.x > (a + b) / 2 else -1)
        self.puncak = self.langit * self.acak.uniform(.25, .55)
        self.pergi_ke(b if self.dinding > 0 else a, True)
        self.rencana = "dinding"

    def gantung(self):
        """Turun dari tepi jendela dan berpegangan di sana."""
        self.ganti("gantung")

    # suasana hati
    @property
    def suasana(self):
        return "senang" if self.hati > .35 else "sebal" if self.hati < -.35 else "biasa"

    def rasakan(self, besar):
        self.hati = jepit(self.hati + besar, -1, 1)

    def kejadian_baru(self):
        """Kejadian sejak terakhir ditanya; yang tidak enak membuatnya sedikit sebal."""
        baru, self.kejadian = self.kejadian, []
        self.rasakan(-.12 * len([k for k in baru if k != "intip"]))
        return baru

    def mulai_dielus(self):
        """Tanggapannya tergantung suasana hati, dan tidak sama dua kali berturut-turut."""
        pilihan = {"sebal": ("tolak", "tolak", "tersipu"), "biasa": ("tersipu", "goyang", "buang_muka"), "senang": ("tersipu", "goyang", "manja", "lompat")}[self.suasana]
        if self.suasana == "biasa":
            pilihan = (("tersipu", "buang_muka"), pilihan, (*pilihan, "manja"), (*pilihan, "manja", "lompat"))[self.akrab]
        self.gaya_elus = self.acak.choice([p for p in pilihan if p != self.gaya_elus] or pilihan)
        self.rasakan(.22)
        if self.gaya_elus == "tolak":
            self.hentak = self.balik = self.t
        elif self.gaya_elus == "buang_muka":
            self.balik = self.t
        elif self.gaya_elus == "lompat":
            self.lompat(420.)
        return self.gaya_elus

    # disentuh
    def goda(self):
        """Dicolek terus: ngambek, lalu menjauh, bersembunyi, atau menghentak-hentak di tempat."""
        self.ngambek = self.t + NGAMBEK
        self.hentak = self.t
        self.rasakan(-.3 if self.akrab < 3 else -.2)        # teman dekat lebih tahan diusili
        if self.tetap or self.di_udara or self.keadaan in ("diseret", "intip", "panjat", "gantung"):
            return
        r = self.acak.random()
        if r < .3:
            self.bersembunyi(self.acak.choice(self.tempat_sembunyi()))
        elif r < .85 or self.hati < -.35:
            self.kabur()

    def kabur(self):
        a, b = self.jangkauan
        if self.alas and b - a < 700 * self.skala:
            return self.turun()
        self.pergi_ke(b if self.kursor < self.x and b - self.x > 160 * self.skala or self.x - a < 160 * self.skala else a, True)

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
        if self.keadaan in ("diam", "duduk") and not self.di_udara:
            self.vz = laju * self.skala
            self.pegas[1] -= 4

    def pergi_ke(self, x, lari=False):
        self.tujuan, self.rencana, self.tempat = jepit(x, *self.jangkauan), None, None
        self.ganti("lari" if lari else "jalan")

    def jatuhkan(self, z, vx=0.):
        self.z, self.vz, self.vx, self.alas, self.tempat = max(z, 1.), 0.0, vx, None, None
        self.terbentur = abs(vx) > 1300
        self.ganti("jatuh")

    def seret(self, x, z):
        self.x, self.z, self.alas, self.vz, self.tempat = jepit(x, *self.lantai), max(0., z), None, 0.0, None
        if self.keadaan != "diseret":
            self.ganti("diseret")

    # isi kepalanya
    def ganti(self, keadaan):
        if self.pose_dari(keadaan) != self.pose_dari(self.keadaan):
            self.pegas[1] += 3.2                # badan menekuk sedikit, menutupi pergantian gambar
        self.keadaan, self.sejak = keadaan, self.t
        if keadaan in LAMA:
            self.sampai = self.t + self.acak.uniform(*LAMA[keadaan]) * (2 if self.ditinggal else 1)
        lama, self.kegiatan = self.kegiatan, None
        if keadaan in KEGIATAN:
            self.kegiatan = self.acak.choice([k for k in KEGIATAN[keadaan] if k != self.kegiatan_lalu] or KEGIATAN[keadaan])
            self.kegiatan_lalu = self.kegiatan
            if self.kegiatan:
                self.sampai = self.t + self.acak.uniform(*LAMA_KEGIATAN)
        if self.kegiatan != lama:
            self.barang = 0.0

    @staticmethod
    def pose_dari(keadaan):
        return keadaan if keadaan in TURUN else "berdiri"

    @property
    def pose(self):
        return self.pose_dari(self.keadaan)

    def pilih(self):
        duduk = "tepi" if self.alas else "duduk"        # di atas jendela kakinya menjuntai
        if self.keadaan in ("jalan", "lari"):
            if self.ditinggal:
                return self.ganti(self.acak.choice((duduk, "rebah", "meja")))
            if self.sapa:
                self.sapa = False
                self.ganti("diam")
                return self.ekspresi("senyum", True)
            return self.ganti(self.acak.choices(("diam", duduk, "rebah"), (5, 3, 1))[0])
        if self.tetap:
            return self.ganti(self.acak.choices(("diam", duduk, "rebah"), (2, 5, 2))[0])
        if self.ditinggal and not self.alas:    # mencari pojok yang nyaman
            a, b = self.lantai
            pojok = a if self.x < (a + b) / 2 else b
            return self.pergi_ke(pojok) if abs(self.x - pojok) > 20 * self.skala else self.ganti(self.acak.choice((duduk, "rebah", "meja")))
        if self.keadaan in ("rebah", "meja") or self.keadaan == "diam" and self.acak.random() < (.55 if self.alas else .2):
            return self.ganti(duduk)
        a, b = self.jangkauan
        lain = [q for q in self.atap if not self.alas or q[0] != self.alas[0]]
        if lain and self.acak.random() < .4:
            return self.naik(self.acak.choice(lain))
        ulah = self.acak.random()
        if ulah < (.3 if self.hati < -.35 else .16 if self.akrab else .24):
            return self.bersembunyi(self.acak.choice(self.tempat_sembunyi()))
        if ulah > .88 and (self.alas or self.langit):
            return self.gantung() if self.alas else self.panjat()
        if self.alas and (b - a < 300 * self.skala or self.acak.random() < .25):
            return self.turun()
        self.sapa = self.acak.random() < {"senang": .5, "biasa": (0., .2, .35, .5)[self.akrab], "sebal": 0.}[self.suasana]       # menghampiri kursor
        x = self.kursor + self.acak.choice((-1, 1)) * 230 * self.skala if self.sapa else self.acak.uniform(a, b)
        self.sapa &= self.hati > .35 or self.akrab >= 3
        if abs(x - self.x) < (b - a) * .08:
            x = self.x + math.copysign((b - a) * .2, (a + b) / 2 - self.x)
        self.pergi_ke(x, self.acak.random() < .3)

    def _putuskan(self):
        k = self.keadaan
        if k in ("diseret", "jatuh", "loncat", "intip"):
            return
        if k == "panjat":
            if self.z >= self.puncak:
                self.ganti("gelantung")
            return
        if k in ("gantung", "gelantung"):
            if self.t - self.sejak > 9 and not self.sibuk or self.mau_tidur or self.tetap or k == "gantung" and not self.alas:
                if k == "gantung" and self.alas and self.acak.random() < .6:
                    self.ganti("tepi")          # naik lagi
                    self.z = self.dasar
                else:
                    self.abaikan = self.alas and self.alas[0]
                    self.jatuhkan(self.z)
            return
        if self.pusing > self.t:
            if k not in ("duduk", "tepi"):
                self.ganti("tepi" if self.alas else "duduk")
        elif self.ngambek > self.t and k in ("jalan", "lari") and not self.tetap:
            if (self.tujuan - self.x) * self.arah <= 0 and self.t - self.sejak > .05:
                self.ganti("diam")
        elif (self.ngambek > self.t or self.hati < -.35 and not self.sibuk) and k == "diam" and not self.tetap and not self.mau_tidur and self.t - self.sejak > .4 and abs(self.kursor - self.x) < 190 * self.skala:
            self.kabur()
        elif self.bola and not self.tetap and not self.dielus and self._kejar():
            pass
        elif self.dielus and k in ("jalan", "lari", "rebah", "meja"):
            self.ganti("diam")
        elif self.dielus:
            self.sampai = max(self.sampai, self.t + 1.5)
        elif self.mau_tidur:
            if k not in ("rebah", "meja"):
                self.ganti(self.acak.choice(("rebah", "meja")))
        elif self.sibuk:
            if k in ("jalan", "lari"):
                self.ganti("diam")
            elif k in ("rebah", "meja"):
                self.ganti("tepi" if self.alas else "duduk")
            if self.keadaan == "diam" and self.t - self.sejak < .05:
                self.arah = 1 if self.kursor > self.x else -1
            self.sampai = max(self.sampai, self.t + 1.5)
        elif k in ("jalan", "lari"):
            if self.tetap or (self.tujuan - self.x) * self.arah <= 0 and self.t - self.sejak > .05:
                atap = next((q for q in self.atap if q[0] == self.rencana), None)
                if self.tempat and not self.tetap:
                    self._mulai_sembunyi()
                elif self.rencana == "dinding" and not self.tetap:
                    self.rencana = None
                    self.ganti("panjat")
                elif atap and not self.tetap:
                    pinggir = min(50 * self.skala, (atap[2] - atap[1]) / 2)
                    self.loncat_ke(jepit(self.x, atap[1] + pinggir, atap[2] - pinggir), atap[3])
                else:
                    self.rencana = None
                    self.pilih()
        elif self.t > self.sampai and not self.di_udara:
            self.pilih()

    def _kejar(self):
        """Mengejar bola lalu menendangnya ke arah kursor. False bila ada urusan lain."""
        b, s, k = self.bola, self.skala, self.keadaan
        if k not in ("diam", "duduk", "tepi", "rebah", "meja", "jalan", "lari") or self.di_udara:
            return k == "loncat"
        if self.alas:
            self.turun()
            return True
        jauh = b.x - self.x
        if b.dipegang:                          # menunggu dilempar sambil melompat-lompat
            if k != "diam":
                self.ganti("diam")
            elif self.t - self.sejak > .9 and self.acak.random() < .02:
                self.lompat(420.)
        elif abs(jauh) < (75 if self.lantai[0] < b.x < self.lantai[1] else 140) * s and b.z < 150 * s:       # di tepi layar kakinya dijulurkan
            if self.t - self.tendang > .7:
                if k != "diam":
                    self.ganti("diam")
                self.tendang = self.t
                self.arah = 1 if self.kursor > self.x else -1
                b.tendang(self.arah, self.acak.uniform(.8, 1.35))
                self.lompat(330.)
        elif self.t - self.tendang > .45:
            self.tujuan = jepit(b.x, *self.jangkauan)
            if abs(self.tujuan - self.x) < 30 * s:
                if k != "diam":
                    self.ganti("diam")
            elif k != "lari" or (self.tujuan - self.x) * self.arah < 0:
                self.ganti("lari")
        self.sampai = self.t + 1.5
        return True

    def mendarat(self, k):
        self.pegas[1] += 3 + 9 * min(1., -self.vz / (2700 * self.skala))
        self.z, self.vz, self.vx, self.abaikan = self.dasar, 0.0, 0.0, None
        if k in ("jatuh", "loncat"):
            self.ganti("diam")
        if self.terbentur:
            self.pusing = self.t + PUSING
            self.kejadian.append("pusing")
        self.terbentur = False

    def langkah(self, dt):
        """Majukan waktu; hasilnya semua yang perlu digambar."""
        dt = jepit(dt, 0, .05)
        self.t = t = self.t + dt
        self.hati *= math.exp(-dt / PUDAR)
        self._putuskan()
        if self.keadaan == "intip":
            self._intip(dt)
        k, s = self.keadaan, self.skala
        self.barang += (1 - self.barang) * (1 - math.exp(-dt * 9))
        tepi = self.lantai[self.dinding > 0] + self.dinding * 160 * s       # tepi layar yang dipanjat
        if k in ("panjat", "gelantung"):
            self.x += (tepi - self.dinding * 80 * s - self.x) * (1 - math.exp(-dt * 7))
            if k == "panjat":
                self.fase += dt * 8
                self.z += (150 + 110 * math.sin(self.fase * 2)) * s * dt
        elif k == "gantung":
            self.z += (self.dasar - GENGGAM * s - self.z) * (1 - math.exp(-dt * 8))

        # badan
        if k in LANGKAH:
            self.tujuan = jepit(self.tujuan, *self.jangkauan)       # jendelanya bisa menyempit di tengah jalan
            if t - self.sejak <= dt * 1.5:
                self.arah = 1 if self.tujuan > self.x else -1
            sisa = abs(self.tujuan - self.x)
            self.laju += (LAJU[k] - self.laju) * (1 - math.exp(-dt * 9))
            self.x += self.arah * min(sisa, self.laju * s * dt)
            self.fase += dt * 2 * math.pi / LANGKAH[k][2] * self.laju / LAJU[k]
        else:
            self.laju = 0.0
        if k in ("jatuh", "loncat"):
            self.x += self.vx * dt
            if not self.lantai[0] < self.x < self.lantai[1]:
                self.terbentur |= k == "jatuh" and abs(self.vx) > 500
                self.vx *= -.5                  # memantul di tepi layar
            self.x = jepit(self.x, *self.lantai)
        if k not in ("diseret", "intip", "panjat", "gelantung", "gantung") and self.di_udara:
            tadi = self.z
            self.vz -= GRAVITASI * s * dt
            self.z += self.vz * dt
            if self.vz < 0:
                # Dari atas dia mendarat di jendela pertama yang dilewati; dari bawah dia menembusnya.
                kena = [q for q in self.atap if q[1] <= self.x <= q[2] and self.z <= q[3] <= tadi + .5 and q[0] != self.abaikan]
                if kena or self.z <= self.dasar:
                    self.alas = max(kena, key=lambda q: q[3]) if kena else self.alas
                    self.mendarat(k)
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
        elif k == "loncat":
            tuju = .7 * self.arah
        elif k == "panjat":
            tuju = .9 * self.dinding
        elif self.dielus and self.gaya_elus in ("tolak", "buang_muka"):
            tuju = -.95 if dekat > 0 else .95
        elif self.pusing > t or self.dielus:
            tuju = 0.
        elif t - self.balik < 2.2 or self.ngambek > t:
            tuju = -.95 if dekat > 0 else .95
        else:
            tuju = 0. if self.mau_tidur else dekat * .45
        self.hadap += (tuju - self.hadap) * (1 - math.exp(-dt * 11))
        lihat = (0., 0.) if self.mau_tidur or k in LANGKAH else (dekat * 3.5, jepit(self.pandang[1], -1, 1) * 3)
        minum = 0.
        if self.kegiatan and not self.sibuk and not self.dielus:
            u = (t - self.sejak) % 9
            if self.kegiatan == "buku":         # matanya menyusuri baris
                tuju, lihat = 0., (3.5 * math.sin(t * 1.7), 4.)
            elif self.kegiatan == "teh":
                minum = halus((u - 5) / .7) * (1 - halus((u - 7.2) / .7))
            elif self.kegiatan == "boneka":
                lihat = (0., 4.)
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
        elif k == "loncat":
            kaki, lengan = ([(20, 10), (-24, 40)], [150, 150]) if self.vz > 0 else ([(34, 50), (20, 40)], [110, 110])
        elif k == "panjat":
            kaki = [(26 + 22 * math.sin(self.fase + f), 46 + 26 * math.sin(self.fase + f + .8)) for f in (0, math.pi)]
            lengan, condong = [128 + 26 * math.sin(self.fase), 128 - 26 * math.sin(self.fase)], 13.
        elif k in ("gantung", "gelantung"):     # kaki berayun di udara
            kaki = [(20 * math.sin(t * 3.4 + f), 16 + 14 * math.sin(t * 3.4 + f - .8)) for f in (0, 1.9)]
            lengan = [118, 118] if k == "gantung" else [118, 24] if self.dinding < 0 else [24, 118]
        elif k == "intip":
            if self.tempat[0] == "samping":     # badannya condong keluar dari tempat sembunyi
                oleng = 22 * self.tempat[2] * (1 - halus((self.geseran - BUJUR["intip"]) / 90)) * halus((self.geseran - BUJUR["sembunyi"]) / 60)
            lengan = [40, 40]
        elif k == "tepi":                       # kaki menjuntai dan berayun bergantian
            kaki, lengan = [(30 + 16 * math.sin(t * 2.6 + f), 14 + 16 * math.sin(t * 2.6 + f - .7)) for f in (0, 2.4)], [44 + 2 * napas, 44 + 2 * napas]
        elif t - self.tendang < .45:            # mengayunkan kaki yang searah tendangannya
            u = math.sin(math.pi * (t - self.tendang) / .45)
            kaki, lengan = [(62 * u, 14 * u), (0, 0)] if self.arah < 0 else [(0, 0), (62 * u, 14 * u)], [60 * u + 14, 60 * u + 14]
        elif t - self.hentak < 1.1:             # menghentak-hentakkan kaki
            f = math.sin((t - self.hentak) * 22)
            kaki, lengan = [(24 * max(0., q), 50 * max(0., q)) for q in (f, -f)], [34 + 6 * f, 34 - 6 * f]
        elif self.di_udara:
            kaki, lengan = [(14, 34), (-10, 20)], [70, 70]
        elif self.nama == "kesal":
            lengan = [30, 30]
        elif self.nama in ("tertawa", "senyum") and self.sibuk:
            lengan = [26 + 12 * math.sin(t * 9)] * 2
        kaki = [tuple(math.radians(x) for x in q) for q in kaki]
        if self.pusing > t and not k == "diseret":
            oleng, angguk = 7 * math.sin(t * 4.2), 9 * math.sin(t * 4.2 - .7)
        elif self.dielus:
            if self.gaya_elus == "manja":       # kepalanya menyandar ke tanganmu
                angguk = 11 * jepit((self.kursor - self.x) / (60 * s), -1, 1) + 2 * math.sin(t * 3)
            elif self.gaya_elus == "goyang":
                oleng, angguk = 5 * math.sin(t * 4.4), 4 * math.sin(t * 4.4 + .8)
            elif self.gaya_elus != "tolak":
                angguk = 5 * math.sin(t * 5) + 3
        elif self.kegiatan == "musik" and not self.mau_tidur:
            angguk, oleng = 5.5 * math.sin(t * 5.2), 2.5 * math.sin(t * 2.6)
        if self.pose == "berdiri" and k not in ("diseret", "jatuh", "loncat", "panjat", "gantung", "gelantung"):    # telapak terendah tetap di lantai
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
        raut = "pusing" if self.pusing > t and k != "diseret" else ("kesal" if self.gaya_elus == "tolak" else "elus") if self.dielus and k != "diseret" else "kesal" if self.ngambek > t else self.nama
        if raut == "netral" and not self.sibuk:
            if self.hati < -.35:
                raut = "kesal"
            elif self.hati > .35 or self.bola or self.kegiatan in ("musik", "boneka"):
                raut = "senyum"
        klip, genggam = None, ()
        if k == "intip":                        # yang di balik jendela tidak digambar; hanya jarinya yang tampak di tepinya
            jenis, _, arah, garis = self.tempat
            pegang = halus((self.geseran - (LINTANG if jenis == "atas" else BUJUR)["sembunyi"] * .55) / 50) * (self.tahap != "keluar")
            klip = (0, garis - self.z) if jenis == "atas" else (arah, garis - self.x)
            if pegang > .1:
                genggam = [(x * s, garis - self.z, 0., pegang) for x in (-96, 96)] if jenis == "atas" else [(garis - self.x, 118 * s, arah * math.pi / 2, pegang)]
        elif k == "gantung" and t - self.sejak > .2:
            genggam = [(x * s, self.dasar - self.z, 0., 1.) for x in (-92, 92)]
        elif k == "panjat":
            genggam = [(tepi - self.x - self.dinding * 4 * s, (150 + 42 * math.sin(self.fase + f)) * s, -self.dinding * math.pi / 2, 1.) for f in (0, math.pi)]
        elif k == "gelantung":
            genggam = [(tepi - self.x - self.dinding * 4 * s, GENGGAM * .72 * s, -self.dinding * math.pi / 2, 1.)]
        return {"pose": self.pose, "raut": raut, "bintang": t * 3 if raut == "pusing" else None, "hadap": self.hadap, "lihat": tuple(self.lihat), "kaki": kaki, "lengan": [math.radians(x) for x in lengan],
                "samping": k in LANGKAH, "turun": turun, "condong": math.radians(condong * self.hadap + oleng), "versi": int(t * (3 if self.mau_tidur else 6)) % VERSI, "angguk": math.radians(angguk + 4 * self.pejam + (14 if k == "meja" else 0)),
                "napas": napas, "gepeng": p[0] + self.mulut * .02, "putar": math.radians(jepit(self.tarik * 3.2, -32, 32)) if k in ("diseret", "jatuh") or self.alas and self.goyah > 1 else math.radians(5 * math.sin(t * 1.9)) if k in ("gantung", "gelantung") else 0.,
                "mulut": self.mulut, "pejam": max(kedip, self.pejam), "tidur": self.pejam > .6, "rambut": rambut, "tenggelam": self.angkat, "pijak": 4,
                "kegiatan": self.kegiatan, "barang": self.barang, "minum": minum, "waktu": t - self.sejak, "klip": klip, "genggam": genggam}


def letak_kepala(g, badan):
    """Tinggi ujung rambut dari lantai, dalam piksel layar; dipakai untuk menaruh balon."""
    return int((TINGGI - TURUN[g.pose]) * badan / TINGGI) + 2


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
        dunia = kali((s * (1 + g * .6), 0, 0, -s * (1 - g), self.ukuran[0] / 2, d["pijak"] - d["tenggelam"] * TINGGI * s), taruh(0, -330, d["putar"]))
        dunia = kali(dunia, taruh(-200, 330 - LANTAI + d["turun"]))
        rendah, n = TURUN[pose], d["napas"]
        if d["klip"]:                           # sisa badannya ada di balik sesuatu
            arah, jarak = d["klip"]
            (l, t), x, y = self.ukuran, int(self.ukuran[0] / 2 + jarak), int(d["pijak"] + jarak)
            self.halus.scissor = (0, int(jepit(y, 0, t)), l, t - int(jepit(y, 0, t))) if not arah else (int(jepit(x, 0, l)), 0, l - int(jepit(x, 0, l)), t) if arah > 0 else (0, 0, int(jepit(x, 0, l)), t)
        pinggang = kali(dunia, taruh(200, 372 + rendah, d["condong"], 1 - .08 * abs(h), 1 + .012 * n))
        batang = kali(pinggang, taruh(-200, -372))
        leher = kali(kali(dunia, taruh(200, 372 + rendah, d["condong"])), taruh(0, -72 - .9 * n - d["mulut"] * 2, d["angguk"] - d["condong"] * .5 + h * .02))
        depan = h * 14
        if pose == "rebah":
            self._bagian("rambut_rebah", kali(dunia, taruh(200, LANTAI, 0, 1, 1 + .015 * n)))
        else:
            self._bagian("belakang", kali(leher, taruh(-h * 7, 3, 0, 1, .6 if pose == "meja" else 1)), lentur=(d["rambut"], -90., 85.))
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
        elif pose == "tepi":
            for sisi, (a, b) in ((1, d["kaki"][1]), (-1, d["kaki"][0])):
                self._bagian("kaki", kali(dunia, kali(taruh(200 + sisi * 20, 404, 0, sisi), taruh(0, 0, -a))), tekuk=(b, PAHA))
        if pose == "meja":
            self._bagian("badan", kali(dunia, taruh(200, 382, 0, 1, 1 + .012 * n)))
            self._bagian("meja", kali(dunia, taruh(200, LANTAI)))
            self._bagian("lengan_meja", kali(dunia, taruh(200, LANTAI)))
        elif pose != "rebah":
            self._bagian("badan", pinggang, toleh=(depan * .6, 14., 46., -200.))
        if pose == "berdiri":
            if samping:
                self._bagian("lengan", kali(batang, taruh(200 - 26 * mata_angin, 307, -a_dekat * mata_angin, mata_angin)))
            else:
                for sisi, a in ((-1, a_dekat), (1, a_jauh)):
                    self._bagian("lengan", kali(batang, taruh(200 + sisi * 30, 307, -a * sisi, -sisi)))
        elif pose == "tepi" and d["kegiatan"] not in ("buku", "teh"):
            for sisi, a in ((-1, d["lengan"][0]), (1, d["lengan"][1])):
                self._bagian("lengan", kali(batang, taruh(200 + sisi * 30, 307, -a * sisi, -sisi)))
        elif pose == "duduk":
            self._bagian("kaki_duduk", kali(dunia, taruh(200, LANTAI)))
        kerja, ada, w = d["kegiatan"], d["barang"], d["waktu"]
        if kerja == "boneka" or pose == "duduk" and not kerja:
            naik = max(0., math.sin(w * 1.3)) ** 3      # sesekali diangkat dan digoyang
            self._bagian("kucing", kali(pinggang, taruh(0, -13 * naik, math.radians(7 * math.sin(w * 7) * naik))))
        elif kerja == "buku":
            self._bagian("buku", kali(pinggang, taruh(0, 0, 0, ada, ada)))
            balik = (w % 7 - 5.6) / .9                  # membalik halaman
            if 0 < balik < 1:
                self._bagian("halaman", kali(pinggang, taruh(0, -46, 0, math.cos(balik * math.pi), 1)))
        elif kerja == "musik" and pose == "duduk":
            self._bagian("pangku", pinggang)
        # muka: raut, kedip, dan mulut bergeser bersama arah tolehnya
        self._bagian("wajah", leher)
        lx, ly = d["lihat"]
        dx, raut, pejam = depan + lx, d["raut"], d["pejam"]
        if pejam > .55 and raut not in ("tertawa", "elus", "pusing"):
            nama, y, sy = "muka_tutup", -60 + ly, 1.
        else:
            nama, y, sy = "muka_" + raut, -60 + ly + 5 * pejam, 1 if raut in ("elus", "pusing") else 1 - .5 * pejam
        self._bagian(nama, kali(leher, taruh(dx, y, 0, 1, sy)), muka=(dx, y, sy))
        if d["mulut"] > .08:
            self._bagian("mulut_buka", kali(leher, taruh(dx * 1.15, -32 + ly, 0, .7 + .3 * d["mulut"], .35 + .75 * d["mulut"])))
        else:
            self._bagian("mulut_tidur" if d["tidur"] else "mulut_" + raut, kali(leher, taruh(dx * 1.15, -32 + ly)))
        self._bagian("poni", leher, lentur=(d["rambut"] * .3, -80., 45.), toleh=(depan * .6, 60., 84., -180.))
        if kerja == "teh":
            self._bagian("cangkir", kali(pinggang, taruh(0, -34 * d["minum"], 0, ada, ada)))
            if d["minum"] < .1:
                self._bagian("uap", kali(pinggang, taruh(3 * math.sin(w * 2), -66 - 5 * math.sin(w * 1.3), 0, ada, ada)))
        elif kerja == "musik":
            self._bagian("kuping", kali(leher, taruh(0, 0, 0, 2 - ada, 2 - ada)))
            for i in (0, 1):
                u = (w * .45 + i * .5) % 1              # nadanya melayang naik lalu mengecil
                besar = ada * math.sin(math.pi * u) ** .5 * 1.25
                self._bagian("nada", kali(leher, taruh((1 - 2 * i) * (128 + 10 * math.sin(w * 3 + i)), -110 - 90 * u, .2 * math.sin(w * 3 + i), besar, besar)))
        if pose == "meja":
            self._bagian("cangkir_meja", kali(dunia, taruh(200, LANTAI)))
        if d["bintang"] is not None:        # berputar mengelilingi kepala; yang di belakang tidak digambar
            for i in range(3):
                u = d["bintang"] + i * 2.094
                if math.sin(u) > -.35:
                    self._bagian("bintang", kali(leher, taruh(118 * math.cos(u), -196 + 24 * math.sin(u), u, .8 + .25 * math.sin(u), .8 + .25 * math.sin(u))))
        if pose == "rebah":
            self._bagian("lengan_rebah", kali(dunia, taruh(200, LANTAI)))
        self.halus.scissor = None
        for x, y, a, besar in d["genggam"]:     # y ke atas di layar, jadi putarannya dibalik
            self._bagian("genggam", kali((s, 0, 0, -s, self.ukuran[0] / 2 + x, d["pijak"] + y), taruh(0, 0, a, besar, besar)))
        self.lapis.use()
        self.v2.render()
        self.gl.copy_framebuffer(self.fbo, self.halus)
        self.fbo.read_into(tujuan, components=4)

    def tutup(self):
        self.gl.release()
