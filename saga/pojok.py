"""Badan Tsumii di pojok layar, seperti VTuber: tanpa jendela, tanpa bingkai.

Shader dan ekspresinya sama dengan halaman web. Hasil gambarnya ditempel ke layar sebagai
jendela berlapis Windows, jadi bagian kosongnya tembus klik dengan sendirinya.
"""
import array
import asyncio
import base64
import collections
import ctypes
import json
import math
import os
import queue
import random
import threading
import time
import tkinter as tk
from ctypes import wintypes

import aiohttp
import miniaudio
import moderngl
from PIL import Image, ImageDraw, ImageFont

from . import awal, chibi, jendela
from .bola import RAIH, SENDIRI, Bola
from .badan import AKAR, EKSPRESI, TITIK, halus, jepit
from .lagu import PRIBADI
from .otak import JEPANG
from .pantau import lama_diam
from .permainan import TANGAN
from .sentuh import Sentuhan

PORT = int(os.environ.get("SAGA_PORT", 8765))
INGAT = AKAR / ".pojok.json"
BIDANG = (230., -70., 1040., 770.)      # bagian ilustrasi yang tampak; tepi bawahnya sengaja disisakan
UKURAN = {"Kecil": .32, "Sedang": .42, "Besar": .56}    # tinggi badan dibanding tinggi layar
LAJU = 44100
ANGKA = [k for k in EKSPRESI["netral"] if k != "dekor"]


# --- gerak -------------------------------------------------------------------
def _bukit(p):
    return math.sin(math.pi * p)


# Tiap tingkah: (lama detik, fungsi(kemajuan 0..1) -> tambahan pada pose).
# x, y, condong: seluruh badan | kx, ky, kr: kepala | pejam: mata | px: arah pandang
TINGKAH = {
    "condong_kiri": (2.6, lambda p: {"x": -26 * _bukit(p), "condong": -2.6 * _bukit(p), "kr": 4 * _bukit(p)}),
    "condong_kanan": (2.6, lambda p: {"x": 26 * _bukit(p), "condong": 2.6 * _bukit(p), "kr": -4 * _bukit(p)}),
    "lompat": (.9, lambda p: {"y": -26 * abs(math.sin(2 * math.pi * p)) * (1 - p * .5), "ky": 5 * math.sin(4 * math.pi * p)}),
    "angguk": (.9, lambda p: {"ky": 9 * math.sin(4 * math.pi * p) * (1 - p), "y": 3 * _bukit(p)}),
    "geleng": (1.1, lambda p: {"kx": 13 * math.sin(6 * math.pi * p) * (1 - p), "px": math.sin(6 * math.pi * p) * (1 - p)}),
    "tengok": (3.2, lambda p: {"px": math.sin(2 * math.pi * p), "kx": 9 * math.sin(2 * math.pi * p), "condong": 1.2 * math.sin(2 * math.pi * p)}),
    "miring": (2.4, lambda p: {"kr": 8 * halus(min(p, 1 - p) * 4), "x": 8 * _bukit(p)}),
    "regang": (3.0, lambda p: {"y": -24 * halus(min(p, 1 - p) * 3), "ky": -8 * _bukit(p), "pejam": halus(min(p, 1 - p) * 5),
                               "condong": 1.5 * math.sin(3 * math.pi * p)}),
    "buang_muka": (2.2, lambda p: {"kx": -12 * halus(min(p, 1 - p) * 4), "px": -.9 * halus(min(p, 1 - p) * 5), "condong": -2 * _bukit(p)}),
    "sembunyi": (5.0, lambda p: {"y": 640 * halus(p / .12) * (1 - halus((p - .9) / .08)) - 330 * halus((p - .4) / .1) * (1 - halus((p - .9) / .08)),
                                 "px": 1.2 * math.sin(4 * math.pi * jepit((p - .5) / .35, 0, 1))}),
}
SANTAI = ["condong_kiri", "condong_kanan", "tengok", "miring", "angguk", "tengok", "regang", "sembunyi", "lompat"]
# Makin akrab makin lincah; selagi canggung dia lebih sering membuang muka. Kuncinya tahap di akrab.py, 1 = biasa.
SANTAI_AKRAB = {0: (["tengok", "miring", "angguk", "buang_muka", "buang_muka", "sembunyi"], 1.3), 1: (SANTAI, 1.), 2: ([*SANTAI, "lompat"], .85),
                3: ([*SANTAI, "lompat", "lompat", "tengok"], .65)}
SAAT_BICARA = {"netral": "angguk", "kesal": "geleng", "malu": "buang_muka", "senyum": "lompat", "tertawa": "lompat",
               "kaget": "lompat", "khawatir": "miring", "ngantuk": "condong_kiri"}


class Gerak:
    """Pose dari waktu ke waktu; tidak tahu apa-apa soal jendela, jadi bisa diuji sendiri."""

    def __init__(self, acak=random):
        self.acak = acak
        self.kini = {k: EKSPRESI["netral"][k] for k in ANGKA}
        self.nama = "netral"
        self.t = 0.0
        self.mulut = 0.0
        self.pandang = (0.0, 0.0)
        self.kepala = [0.0, 0.0]
        self.rambut = [0.0, 0.0]
        self.rot_lama = None
        self.kedip = (-9.0, 1.5, 1.0)           # mulai, berikutnya, lama
        self.lirikan = (0.0, 0.0, 2.0)
        self.tingkah = None                     # (nama, mulai)
        self.berikut = 5.0
        self.sibuk = False                      # sedang bicara atau berpikir
        self.tidur = 0.0
        self.mau_tidur = False
        self.naik = [780.0, 0.0]                # muncul dari bawah: posisi, laju
        self.pergi = False
        self.tarik = 0.0                        # condong karena diseret
        self.akrab = 1

    def ekspresi(self, nama, lakukan=False):
        nama = nama if nama in EKSPRESI else "netral"
        if nama != self.nama:
            self.kedip = (self.kedip[0], self.t, 1.0)       # orang berkedip saat raut mukanya berganti
        self.nama = nama
        if lakukan:
            self.lakukan(SAAT_BICARA[nama])

    def lakukan(self, nama):
        self.tingkah = (nama, self.t)

    def langkah(self, dt):
        """Majukan waktu dan kembalikan nilai uniform untuk shader."""
        dt = jepit(dt, 0, .05)
        self.t = t = self.t + dt
        k, tuju = self.kini, EKSPRESI[self.nama]
        for n in ANGKA:
            k[n] += (tuju[n] - k[n]) * (1 - math.exp(-dt * 10))

        if self.tingkah and t - self.tingkah[1] >= TINGKAH[self.tingkah[0]][0]:
            self.tingkah = None
            self.berikut = t + self.acak.uniform(4, 11) * SANTAI_AKRAB[self.akrab][1]
        if not self.tingkah and not self.sibuk and not self.mau_tidur and t > self.berikut:
            self.lakukan(self.acak.choice(SANTAI_AKRAB[self.akrab][0]))
        g = collections.defaultdict(float)
        if self.tingkah:
            lama, f = TINGKAH[self.tingkah[0]]
            g.update(f((t - self.tingkah[1]) / lama))
        self.tidur += ((1.0 if self.mau_tidur else 0.0) - self.tidur) * (1 - math.exp(-dt * (.8 if self.mau_tidur else 7)))

        # Mata bergerak lebih dulu, kepala menyusul, rambut paling akhir.
        if t > self.lirikan[2]:
            self.lirikan = (self.acak.uniform(-.25, .25), self.acak.uniform(-.15, .15), t + self.acak.uniform(1, 4))
        ax, ay = (0, 0) if self.mau_tidur else self.pandang
        px = jepit(ax + self.lirikan[0] + k["lirik"] + g["px"], -1, 1)
        py = jepit(ay + self.lirikan[1] + k["lirik"] * .4, -1, 1)
        h, lama_x, susul = self.kepala, self.kepala[0], 1 - math.exp(-dt * 5)
        h[0] += (ax * 11 - k["lirik"] * 6 + g["kx"] - h[0]) * susul
        h[1] += (ay * 7 + g["ky"] + self.tidur * 13 - h[1]) * susul
        rot = (k["miring"] + math.sin(t * .8) * .9 + ax * 1.8 + g["kr"]
               + self.tidur * (6 + 1.5 * math.sin(t * .9)) + self.mulut * 1.2)
        condong = math.sin(t * .55 + .4) * .9 + ax * .9 + g["condong"] + self.tarik
        r = self.rambut
        putaran = rot + condong
        r[1] += (-r[0] * 60 - r[1] * 6 - (h[0] - lama_x) * 160 - (putaran - (self.rot_lama or putaran)) * 220) * dt
        r[0] = jepit(r[0] + r[1] * dt, -14, 14)
        self.rot_lama = putaran

        # Kedip: menutup cepat, tertahan sebentar, membuka lebih pelan. Kadang dua kali, kadang lama.
        if t > self.kedip[1]:
            a, sayu = self.acak.random(), tuju["kelopak"] > .3 or tuju["lirik"] > .5
            self.kedip = (t, t + (.34 if a > .82 else self.acak.uniform(1.8, 5)), 2.6 if a < (.5 if sayu else .12) else 1.0)
        u, panjang = t - self.kedip[0], self.kedip[2]
        tutup = halus(u / .075) * (1 - halus((u - .075 - .045 * panjang ** 2) / (.15 * panjang)))
        tutup = max(tutup, g["pejam"], halus(self.tidur * 1.3))

        n = self.naik
        n[1] += ((800 if self.pergi else 0) - n[0]) * 60 * dt - n[1] * 11 * dt
        n[0] += n[1] * dt
        napas = math.sin(t * (1.2 if self.mau_tidur else 1.9)) * 2.4
        return {
            "kepala": (h[0], h[1] - self.mulut * 3 - napas * .5, math.radians(rot), r[0] + math.sin(t * 1.3) * 2.2),
            "matanya": (k["kelopak"] + (1 - k["kelopak"]) * tutup, k["bawah"] + (1 - k["bawah"]) * .1 * tutup, px * 17, py * 9),
            "alisMulut": (k["alis"] + tutup * 5, k["tekuk"], k["senyum"], max(k["buka"], .1 + self.mulut * 1.25)),
            "lain": (k["rona"], napas),
            "badan": (math.sin(t * .55) * 7 + g["x"], g["y"] + n[0] - self.mulut * 4, math.radians(condong)),
        }


# --- gambar ------------------------------------------------------------------

class Kanvas:
    """Shader badan ditambah satu lapisan (balon ucapan, tanda emosi). Keluarannya BGRA premultiplied."""

    def __init__(self, lebar, tinggi, badan):
        self.ukuran, self.badan = (lebar, tinggi), badan        # badan = tinggi bagian bawah untuk karakternya
        self.gl = gl = moderngl.create_standalone_context()
        kode = (AKAR / "web/karakter.glsl").read_text("utf-8").replace("precision highp float;", "").replace("void main(){", "void utama(){")
        kode = ("#version 330\n#define varying in\n#define texture2D texture\nout vec4 hasil;\n#define gl_FragColor hasil\n"
                + kode + "\nvoid main(){ utama(); hasil = hasil.bgra; }")
        self.p = gl.program(vertex_shader=TITIK, fragment_shader=kode)
        self.p2 = gl.program(vertex_shader=TITIK, fragment_shader="#version 330\nin vec2 v; out vec4 h; uniform sampler2D g;"
                             " void main(){ h = texture(g, vec2(v.x, 1.-v.y)).bgra; }")
        segitiga = gl.buffer(array.array("f", [-1, -1, 3, -1, -1, 3]).tobytes())
        self.v, self.v2 = (gl.vertex_array(p, [(segitiga, "2f", "a")]) for p in (self.p, self.p2))
        im = Image.open(AKAR / "web/saga.webp").convert("RGBA")
        self.t = gl.texture(im.size, 4, im.convert("RGBa").tobytes())
        self.t.build_mipmaps()
        self.t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        self.t.repeat_x = self.t.repeat_y = False
        self.lapis = gl.texture(self.ukuran, 4, bytes(lebar * tinggi * 4))
        self.fbo = gl.framebuffer([gl.renderbuffer(self.ukuran, 4)])
        self.p["bidang"].value = BIDANG
        gl.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA

    def pasang_lapis(self, im):
        self.lapis.write(im.convert("RGBa").tobytes())

    def gambar(self, pose, tujuan):
        self.fbo.use()
        self.fbo.clear()
        for n, nilai in pose.items():
            self.p[n].value = nilai
        self.gl.disable(moderngl.BLEND)
        self.fbo.viewport = (0, 0, self.ukuran[0], self.badan)
        self.t.use()
        self.v.render()
        self.gl.enable(moderngl.BLEND)
        self.fbo.viewport = (0, 0, *self.ukuran)
        self.lapis.use()
        self.v2.render()
        self.fbo.read_into(tujuan, components=4)

    def tutup(self):
        self.gl.release()


def _huruf(ukuran, *nama):
    for n in nama:
        try:
            return ImageFont.truetype(n, ukuran)
        except OSError:
            continue
    return ImageFont.load_default(ukuran)


def _bungkus(teks, huruf, lebar, per_huruf=False):
    baris, kini = [], ""
    for k in (teks if per_huruf else teks.split(" ")):
        coba = kini + ("" if per_huruf or not kini else " ") + k
        if kini and huruf.getlength(coba) > lebar:
            baris.append(kini)
            kini = k
        else:
            kini = coba
    return baris + [kini] if kini else baris


def gambar_lapis(ukuran, badan, teks="", asli="", dekor="", tampak=None, kepala=None):
    """Balon ucapan di atas kepala dan tanda emosi. tampak = (kiri, kanan) bagian yang ada di dalam layar. kepala = (puncak, kaki) tinggi ujung rambut chibi dari dasar gambar; kaki diisi bila balonnya harus di bawah kaki karena di atas tidak ada tempat. Digambar dua kali lebih besar supaya tepinya halus."""
    L, T = ukuran[0] * 2, ukuran[1] * 2
    im = Image.new("RGBA", (L, T))
    d = ImageDraw.Draw(im)
    s = badan * 2 / BIDANG[3]
    puncak = T - badan * 2 + 62 * s             # ujung rambut
    kiri_d, atas_d, kanan_d = 195 * s, T - badan * 2 + 215 * s, 850 * s
    besar, tengah = max(28, int(badan * .092)), L / 2 - 20 * s
    if kepala:
        s, puncak, tengah, besar = badan / 300, T - kepala[0] * 2, L / 2, 30
        kiri_d, atas_d, kanan_d = tengah - 215 * s, puncak + 92 * s, tengah + 205 * s
    if teks:
        h1, h2 = _huruf(besar, *(("YuGothB.ttc", "meiryob.ttc") if JEPANG.search(teks) else ("seguisb.ttf", "segoeui.ttf"))), _huruf(int(besar * .74), "YuGothM.ttc", "meiryo.ttc", "msgothic.ttc")
        kiri, kanan = (tampak[0] * 2 + 8, tampak[1] * 2 - 8) if tampak else (8, L - 8)
        isi = min(L * .9, kanan - kiri) - besar * 2
        a, b = _bungkus(asli, h2, isi, True)[:2] if asli else [], _bungkus(teks, h1, isi)[:4]
        ta, tb = int(besar * 1.05), int(besar * 1.32)
        lebar = max([h2.getlength(x) for x in a] + [h1.getlength(x) for x in b]) + besar * 1.7
        tinggi = len(a) * ta + len(b) * tb + besar * 1.0
        x, y = jepit((L - lebar) / 2, kiri, max(kiri, kanan - lebar)), max(4, puncak - tinggi - besar * .7)
        ekor, tepi, arah = tengah, y + tinggi, 1
        if kepala and kepala[1] is not None:            # balon di bawah kaki, ekornya menunjuk ke atas
            y = min(T - kepala[1] * 2 + besar * .7, T - tinggi - 4)
            tepi, arah = y, -1
        d.polygon([(ekor - besar * .5, tepi - 6 * arah), (ekor + besar * .5, tepi - 6 * arah), (ekor + besar * .1, tepi + besar * .62 * arah)], fill="#a78be0")
        d.rounded_rectangle((x, y, x + lebar, y + tinggi), besar * .75, fill=(38, 36, 56, 240), outline="#a78be0", width=5)
        d.polygon([(ekor - besar * .36, tepi - 6 * arah), (ekor + besar * .36, tepi - 6 * arah), (ekor + besar * .08, tepi + besar * .4 * arah)], fill=(38, 36, 56, 255))
        ty = y + besar * .42
        for k in a:
            d.text((x + lebar / 2, ty), k, "#c3b6ee", h2, "ma")
            ty += ta
        for k in b:
            d.text((x + lebar / 2, ty), k, "#ffffff", h1, "ma")
            ty += tb
    if dekor:
        kiri, atas, kanan, tebal = kiri_d, atas_d, kanan_d, int(11 * s)
        if dekor == "kesal":
            for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                d.line([(kiri + sx * 34 * s, atas + sy * 10 * s), (kiri + sx * 13 * s, atas + sy * 13 * s), (kiri + sx * 10 * s, atas + sy * 34 * s)],
                       fill="#f0626c", width=tebal, joint="curve")
        elif dekor == "kaget":
            for sudut in (-75, -45, -15):
                c, i = math.cos(math.radians(sudut)), math.sin(math.radians(sudut))
                d.line([(kanan + c * 24 * s, atas + i * 24 * s), (kanan + c * 66 * s, atas + i * 66 * s)], fill="#ffd45e", width=tebal)
        elif dekor == "malu":
            for j, r in enumerate((30, 21, 12)):
                d.arc((kanan - r * s, atas - r * .8 * s, kanan + r * s, atas + r * .8 * s), j * 70, j * 70 + 300, fill="#f38aa0", width=int(6 * s))
        elif dekor == "ngantuk":
            for j, b in enumerate((34, 48, 64)):
                d.text((kanan + (j * 30 - 30) * s, atas - j * 42 * s), "z", "#eeedf5", _huruf(int(b * s), "seguisb.ttf"), "mm",
                       stroke_width=int(4 * s), stroke_fill="#5b5488")
    return im.resize(ukuran, Image.LANCZOS)


# --- suara -------------------------------------------------------------------
class Pemutar:
    def __init__(self):
        self.alat = None
        self.keras = self.posisi = 0.0      # posisi: detik yang sudah diputar
        self.habis = True

    def putar(self, data):
        self.henti()
        bunyi = miniaudio.decode(data, output_format=miniaudio.SampleFormat.SIGNED16, nchannels=1, sample_rate=LAJU).samples
        self.habis = False

        def alir():
            i, perlu = 0, (yield b"")
            while i < len(bunyi):
                potong = bunyi[i:i + perlu]
                i += perlu
                self.posisi = i / LAJU
                contoh = potong[::16]
                self.keras = math.sqrt(sum(x * x for x in contoh) / max(1, len(contoh))) / 32768
                perlu = yield potong
            self.keras = 0.0
            yield array.array("h", bytes(perlu * 2))        # penutup senyap supaya ujungnya tidak terpotong
            self.habis = True

        isi = alir()
        next(isi)
        # Alat hanya dibuka selagi bicara: aliran audio yang terus terbuka mencegah laptop tidur.
        self.alat = miniaudio.PlaybackDevice(output_format=miniaudio.SampleFormat.SIGNED16, nchannels=1, sample_rate=LAJU, buffersize_msec=60)
        self.alat.start(isi)

    def henti(self):
        if self.alat:
            self.alat.close()
            self.alat = None
        self.keras, self.posisi, self.habis = 0.0, 0.0, True


# --- sambungan ke server -----------------------------------------------------
class Sambungan(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.masuk = queue.Queue()
        self.loop = self.ws = None

    def run(self):
        asyncio.run(self._jalan())

    async def _jalan(self):
        self.loop = asyncio.get_running_loop()
        gagal = 0
        async with aiohttp.ClientSession() as s:
            while gagal < 20:
                try:
                    async with s.ws_connect(f"http://127.0.0.1:{PORT}/ws", origin=f"http://127.0.0.1:{PORT}", max_msg_size=0, heartbeat=25) as self.ws:
                        gagal = 0
                        self.masuk.put({"jenis": "tersambung"})
                        async for m in self.ws:
                            if m.type == aiohttp.WSMsgType.TEXT:
                                self.masuk.put(json.loads(m.data))
                except (aiohttp.ClientError, OSError):
                    pass
                gagal += 1
                await asyncio.sleep(.5)
        self.masuk.put({"jenis": "tamat"})

    def kirim(self, **data):
        if self.ws and not self.ws.closed:
            asyncio.run_coroutine_threadsafe(self.ws.send_json(data), self.loop)


# --- Windows -----------------------------------------------------------------
class _Campur(ctypes.Structure):
    _fields_ = [("op", ctypes.c_byte), ("bendera", ctypes.c_byte), ("alfa", ctypes.c_ubyte), ("bentuk", ctypes.c_byte)]


class _KepalaGambar(ctypes.Structure):
    _fields_ = [("ukuran", wintypes.DWORD), ("lebar", wintypes.LONG), ("tinggi", wintypes.LONG), ("bidang", wintypes.WORD),
                ("bit", wintypes.WORD), ("sisa", wintypes.DWORD * 6)]


U = ctypes.WinDLL("user32", use_last_error=True)
G = ctypes.WinDLL("gdi32", use_last_error=True)
for _f in (U.GetDC, U.GetParent, U.GetForegroundWindow, U.MonitorFromWindow, G.CreateCompatibleDC, G.CreateDIBSection, G.SelectObject):
    _f.restype = ctypes.c_void_p
U.GetParent.argtypes = U.SetForegroundWindow.argtypes = [ctypes.c_void_p]
U.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD)]
U.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.RECT)]
U.GetClassNameW.argtypes = [ctypes.c_void_p, wintypes.LPWSTR, ctypes.c_int]
U.GetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int]
U.SetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int, wintypes.LONG]
U.ReleaseDC.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
U.UpdateLayeredWindow.argtypes = [ctypes.c_void_p] * 6 + [wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
G.CreateCompatibleDC.argtypes = G.DeleteDC.argtypes = G.DeleteObject.argtypes = [ctypes.c_void_p]
G.CreateDIBSection.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD]
G.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]


class Lembar:
    """Memori gambar yang bisa ditulis OpenGL dan langsung ditempel Windows."""

    def __init__(self, lebar, tinggi):
        kepala = _KepalaGambar(40, lebar, tinggi, 1, 32)        # tinggi positif: baris bawah lebih dulu, sama seperti OpenGL
        alamat = ctypes.c_void_p()
        self.dc = G.CreateCompatibleDC(None)
        self.bmp = G.CreateDIBSection(self.dc, ctypes.byref(kepala), 0, ctypes.byref(alamat), None, 0)
        self.semula = G.SelectObject(self.dc, self.bmp)
        self.memori = (ctypes.c_ubyte * (lebar * tinggi * 4)).from_address(alamat.value)
        self.ukuran = wintypes.SIZE(lebar, tinggi)

    def tempel(self, jendela, letak=None):
        nol, campur = wintypes.POINT(0, 0), _Campur(0, 0, 255, 1)
        return U.UpdateLayeredWindow(jendela, None, letak and ctypes.byref(wintypes.POINT(*letak)), ctypes.byref(self.ukuran), self.dc, ctypes.byref(nol), 0, ctypes.byref(campur), 2)

    def tutup(self):
        G.SelectObject(self.dc, self.semula)
        G.DeleteObject(self.bmp)
        G.DeleteDC(self.dc)


def layar_penuh():
    """Ada game atau film layar penuh di depan?"""
    h = U.GetForegroundWindow()
    if not h:
        return False
    nama = ctypes.create_unicode_buffer(64)
    U.GetClassNameW(h, nama, 64)
    r = wintypes.RECT()
    U.GetWindowRect(h, ctypes.byref(r))
    return nama.value not in ("Progman", "WorkerW", "Shell_TrayWnd", "XamlExplorerHostIslandWindow") and (
        r.left, r.top, r.right, r.bottom) == (0, 0, U.GetSystemMetrics(0), U.GetSystemMetrics(1))


def urai_pintasan(teks):
    """'ctrl+alt+t' -> (pengubah, kode tombol); None bila tidak dikenal."""
    *pengubah, tombol = [x.strip().lower() for x in teks.split("+")]
    nilai = {"alt": 1, "ctrl": 2, "shift": 4, "win": 8}
    if not pengubah or any(p not in nilai for p in pengubah):
        return None
    if len(tombol) == 1 and tombol.isascii() and tombol.isalnum():
        kode = ord(tombol.upper())
    elif tombol[:1] == "f" and tombol[1:].isdigit() and 1 <= int(tombol[1:]) <= 12:
        kode = 0x6F + int(tombol[1:])
    else:
        return None
    return sum({nilai[p] for p in pengubah}) | 0x4000, kode


def tombol_cepat(teks, antre, berhasil=lambda: None):
    """Tombol yang berlaku di mana pun, termasuk saat main game. Hanya kombinasi ini yang diterima, bukan semua ketikan."""
    kombinasi = teks and urai_pintasan(teks)
    if not kombinasi or not U.RegisterHotKey(None, 1, *kombinasi):
        if teks:
            print(f"[pojok] tombol cepat {teks} tidak bisa dipakai; mungkin sudah dipakai program lain")
        return
    berhasil()
    pesan = wintypes.MSG()
    while U.GetMessageW(ctypes.byref(pesan), None, 0, 0) > 0:
        if pesan.message == 0x312:
            antre.put({"jenis": "pintasan"})


def fokus_sendiri():
    pid = wintypes.DWORD()
    U.GetWindowThreadProcessId(U.GetForegroundWindow(), ctypes.byref(pid))
    return pid.value == os.getpid()


def jendela_melayang(j):
    """LAYERED | TOOLWINDOW (tidak di Alt+Tab) | NOACTIVATE (tidak merebut fokus). Kembalikan pegangannya."""
    j.update_idletasks()
    h = U.GetParent(j.winfo_id())
    U.SetWindowLongW(h, -20, U.GetWindowLongW(h, -20) | 0x80000 | 0x80 | 0x8000000)
    return h


class JendelaBola:
    """Bola di jendela kecilnya sendiri, bisa digenggam dan dilempar dengan mouse."""

    def __init__(self, pojok):
        self.p, s = pojok, pojok.gerak.skala
        kiri, atas, kanan, bawah = pojok.area
        self.bola = Bola(jepit(pojok.gerak.x + 260 * s * (1 if pojok.gerak.x < (kiri + kanan) / 2 else -1), kiri + 60, kanan - 60), (bawah - atas) * .45, s)
        self.sisi = int(2 * self.bola.jari) + 8
        self.lembar, self.jejak, self.kunci = Lembar(self.sisi, self.sisi), [], None
        x, y, l, t, *_ = chibi.BAGIAN["bola"]
        with Image.open(chibi.LEMBAR) as im:
            im = im.convert("RGBA")
            self.gambar = [im.crop((x, y + i * chibi.TINGGI_VERSI, x + l, y + i * chibi.TINGGI_VERSI + t)).resize((self.sisi - 4,) * 2, Image.LANCZOS) for i in range(chibi.VERSI)]
        self.j = j = tk.Toplevel(pojok.akar)
        j.withdraw()
        j.title("Tsumii · bola")
        j.overrideredirect(True)
        j.attributes("-topmost", True)
        j.geometry(f"{self.sisi}x{self.sisi}+0+0")
        j.configure(cursor="hand2")
        self.h = jendela_melayang(j)
        j.bind("<ButtonPress-1>", self.genggam)
        j.bind("<B1-Motion>", self.genggam)
        j.bind("<ButtonRelease-1>", self.lepas)
        j.bind("<Button-3>", lambda _: pojok.simpan_bola())
        self.tempel(0)
        j.deiconify()
        for jeda in (1, 60, 250):
            pojok.akar.after(jeda, pojok.kembalikan_fokus)

    def genggam(self, e):
        t = time.perf_counter()
        self.jejak = [q for q in self.jejak if t - q[0] < .09] + [(t, e.x_root, e.y_root)]
        self.bola.pegang(jepit(e.x_root, self.p.area[0] + 20, self.p.area[2] - 20), self.p.area[3] - e.y_root - self.bola.jari)

    def lepas(self, _):
        (t0, x0, y0), (t1, x1, y1) = self.jejak[0], self.jejak[-1]
        lama, baru = t1 - t0, time.perf_counter() - t1 < .1
        self.bola.lempar(*((x1 - x0) / lama, (y0 - y1) / lama) if lama > .015 and baru else (0, 0))

    def tempel(self, dt):
        b, a = self.bola, self.p.area
        kiri, kanan = self.p.gerak.lantai
        b.langkah(dt, kiri - RAIH * b.skala, kanan + RAIH * b.skala, a[3] - a[1])
        kunci = (round(math.degrees(b.putar) / 6) % 60, int(time.perf_counter() * 5) % chibi.VERSI)
        if kunci != self.kunci:
            self.kunci = kunci
            im = Image.new("RGBA", (self.sisi, self.sisi))
            im.paste(self.gambar[kunci[1]].rotate(-kunci[0] * 6, Image.BICUBIC), (2, 2))
            ctypes.memmove(self.lembar.memori, im.convert("RGBa").tobytes("raw", "BGRa", 0, -1), self.sisi ** 2 * 4)
        self.lembar.tempel(self.h, (int(b.x - self.sisi / 2), int(a[3] - b.z - self.sisi)))

    def tutup(self):
        self.j.destroy()
        self.lembar.tutup()


class Pojok:
    def __init__(self, sambungan=None):
        self.semula = U.GetForegroundWindow()       # sebelum Tk sempat mengambil fokus
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except (AttributeError, OSError):
            pass
        self.ingat = {"x": 1.0, "ukuran": "Sedang", "bentuk": "besar", "ukuran_chibi": "Sedang", "tetap": False, "hati": 0.0, "dipanggil": False}
        try:
            self.ingat.update(json.loads(INGAT.read_text("utf-8")))
        except (OSError, ValueError):
            pass
        self.akar = tk.Tk()
        self.akar.withdraw()
        self.j = tk.Toplevel(self.akar)
        self.j.withdraw()
        self.j.title("Tsumii · badan")
        self.j.overrideredirect(True)
        self.j.attributes("-topmost", True)
        self.gerak, self.pemutar = chibi.GerakChibi() if self.chibi else Gerak(), Pemutar()
        self.s = sambungan or Sambungan()
        self.antre = collections.deque()
        self.kini = None                # yang sedang diucapkan
        self.bisu_sampai = 0            # kalimat tanpa audio: tampil selama ini
        self.balon_sampai = 0
        self.balon = ("", "", "")
        self.berakhir = True
        self.memantau, self.fokus, self.pintasan = True, 0, ""
        self.mik = ""                   # "", menyiapkan, mengunduh, siap, bicara
        self.mode_mik = "mati"          # mati, panggil (menunggu namanya disebut), atau bebas
        self.bola = self.suit = None
        self.mik_gagal = self.berbunyi = False
        self.terdengar = ""
        self.kotak = self.buku = self.kanvas = self.lembar = None
        self.menu_buka = self.jeda_vokal = False
        self.kuat = 1                   # mulut tetap terbuka lebar walau dia menyanyi pelan
        self.seret = None
        self.lalu = self.cek = time.perf_counter()
        self.sentuhan, self.elus_lalu = Sentuhan(), 0.0
        self.cek_atap, self.kotak_alas = 0.0, None
        self.pijak = 0                  # letak lantai di dalam gambar chibi, dari bawah
        self.disapa = self.tersembunyi = False
        self.siapkan_ukuran()
        self.j.bind("<ButtonPress-1>", self.tekan)
        self.j.bind("<B1-Motion>", self.geser)
        self.j.bind("<ButtonRelease-1>", self.lepas)
        self.j.bind("<Button-3>", self.menu)
        self.j.configure(cursor="hand2")

    # ukuran dan letak
    @property
    def chibi(self):
        return self.ingat["bentuk"] == "chibi"

    def siapkan_ukuran(self):
        for x in (self.kanvas, self.lembar):
            if x:
                x.tutup()
        r = wintypes.RECT()
        U.SystemParametersInfoW(48, 0, ctypes.byref(r), 0)          # layar tanpa taskbar
        self.area = (r.left, r.top, r.right, r.bottom)
        if self.chibi:
            self.badan = int((r.bottom - r.top) * chibi.UKURAN.get(self.ingat["ukuran_chibi"], .22))
            self.bawah = int(self.badan * .16)                      # tempat kaki yang menjuntai
            self.lebar, self.tinggi, self.pijak = max(440, int(self.badan * 1.7)), self.badan + 170 + self.bawah, self.bawah
            self.gerak.skala = self.badan / chibi.TINGGI
        else:
            self.badan = int((r.bottom - r.top) * UKURAN.get(self.ingat["ukuran"], .42))
            self.lebar = int(self.badan * BIDANG[2] / BIDANG[3])
            self.tinggi = self.badan + int(self.badan * .3)         # ruang balon di atas kepala
        self.kanvas = (chibi.KanvasChibi if self.chibi else Kanvas)(self.lebar, self.tinggi, self.badan)
        self.lembar = Lembar(self.lebar, self.tinggi)
        self.letakkan()
        self.hwnd = jendela_melayang(self.j)
        self.perbarui_lapis(True)

    def batas(self):
        if self.chibi:                                              # yang dijaga tetap di layar badannya, bukan ruang balonnya
            sela = self.lebar // 2 - int(self.badan * .42)
            return self.area[0] - sela, self.area[2] - self.lebar + sela
        tepi = int(self.badan * .1)                                 # ruang kosong di kiri dan kanan badan
        return self.area[0] - tepi, self.area[2] - self.lebar + tepi

    def letakkan(self):
        a, b = self.batas()
        self.x = int(a + (b - a) * jepit(self.ingat["x"], 0, 1))
        self.j.geometry(f"{self.lebar}x{self.tinggi}+{self.x}+{self.area[3] - self.tinggi + self.pijak}")
        if self.chibi:
            g, m = self.gerak, self.lebar / 2
            g.lantai, g.x, g.tetap = (a + m, b + m), self.x + m, self.ingat["tetap"]
            g.langit, g.hati, g.tempat = self.area[3] - self.area[1], jepit(float(self.ingat["hati"]), -1, 1), None
            if g.keadaan == "intip":
                g.ganti("diam")

    def ganti_bentuk(self):
        self.simpan_bola(diam=True)
        self.ingat["bentuk"] = "besar" if self.chibi else "chibi"
        if not self.chibi:
            self.ingat["x"] = 1.0 if self.ingat["x"] > .5 else 0.0
        self.simpan()
        nama, akrab, self.gerak = self.gerak.nama, self.gerak.akrab, chibi.GerakChibi() if self.chibi else Gerak()
        self.gerak.akrab = akrab
        self.gerak.nama, self.pijak, self.kotak_alas = nama, 0, None
        self.siapkan_ukuran()
        if self.chibi:
            self.gerak.jatuhkan(self.area[3] * .5)

    def alih_tetap(self):
        self.ingat["tetap"] = self.gerak.tetap = not self.ingat["tetap"]
        self.simpan()

    def simpan(self):
        try:
            INGAT.write_text(json.dumps(self.ingat), "utf-8")
        except OSError:
            pass

    # mouse
    def tekan(self, e):
        self.seret = [e.x_root, self.x, False, e.x_root]
        if self.chibi:
            self.pegang = (e.y_root, self.gerak.z, self.gerak.x)
            self.lempar = [(time.perf_counter(), e.x_root)]

    def geser(self, e):
        if not self.seret:
            return
        mulai, x, sudah, lalu = self.seret
        if self.chibi:
            y0, z0, x0 = self.pegang
            if sudah or math.hypot(e.x_root - mulai, e.y_root - y0) >= 6:
                if not sudah:
                    self.gerak.ekspresi("kaget")
                self.gerak.seret(x0 + e.x_root - mulai, min(z0 + y0 - e.y_root, self.area[3] - self.badan * .9))
                self.gerak.tarik = jepit(self.gerak.tarik + (e.x_root - lalu) * .12, -8, 8)
                self.seret[2:] = [True, e.x_root]
                self.lempar = [q for q in self.lempar if time.perf_counter() - q[0] < .1] + [(time.perf_counter(), e.x_root)]
            return
        if not sudah and abs(e.x_root - mulai) < 6:
            return
        if not sudah:
            self.gerak.ekspresi("kaget")
        a, b = self.batas()
        self.x = int(jepit(x + e.x_root - mulai, a, b))
        self.gerak.tarik = jepit(self.gerak.tarik + (e.x_root - lalu) * .12, -5, 5)
        self.seret[2:] = [True, e.x_root]
        self.ingat["x"] = (self.x - a) / max(1, b - a)
        self.j.geometry(f"+{self.x}+{self.area[3] - self.tinggi}")

    def di_kepala(self, x, y):
        """Apakah kursornya di atas rambut atau wajahnya?"""
        if self.chibi:
            kaki, b = self.area[3] - self.gerak.z, self.badan
            puncak = chibi.letak_kepala(self.gerak, b)
            return abs(x - self.gerak.x) < b * .34 and puncak - b * .5 < kaki - y < puncak
        return abs(x - self.x - self.lebar * .47) < self.badan * .24 and self.badan * .58 < self.area[3] - y < self.badan * .95

    def rasakan(self, t, x, y):
        """Elusan di kepala, dan kejadian yang menimpa badannya."""
        g, s = self.gerak, self.sentuhan
        lama = s.dielus
        mulai = s.kursor(t, not self.seret and not self.menu_buka and not self.tersembunyi and self.di_kepala(x, y), x)
        if mulai or s.dielus and t - self.elus_lalu > 9:
            self.elus_lalu = t
            tolak = self.chibi and g.mulai_dielus() == "tolak"
            g.ekspresi("kesal" if tolak else "malu", not self.chibi)
            self.akar.after(1800, lambda: self.kini or self.gerak.ekspresi("netral"))
            self.s.kirim(jenis="sentuh", apa="tolak" if tolak else "elus", suasana=g.suasana if self.chibi else None)
        if self.chibi:
            g.dielus = s.dielus
            for apa in g.kejadian_baru():
                self.s.kirim(jenis="sentuh", apa=apa)
            if lama and not s.dielus and g.suasana == "senang":
                g.ekspresi("senyum", True)                          # elusannya selesai, dan dia menyukainya

    def ikuti_jendela(self, t, dt):
        """Cari tepi jendela yang bisa dipijak, dan ikut bergerak bersama jendela yang sedang dipijak."""
        g = self.gerak
        if g.alas:
            h, k = g.alas[0], jendela.kotak(g.alas[0])
            lama = self.kotak_alas[1] if self.kotak_alas and self.kotak_alas[0] == h else k
            self.kotak_alas = (h, k)
            if k is None:
                g.terpeleset()                                      # ditutup atau diperkecil
            else:
                dx = k[0] - lama[0] if k[2] != lama[2] else 0       # yang berubah hanya lebarnya: dia diam saja
                g.ikut(dx, lama[1] - k[1], dt)
        if t - self.cek_atap > (.12 if g.alas or g.tempat or g.keadaan in ("jatuh", "loncat") else .7):
            self.cek_atap = t
            terbuka = jendela.daftar()
            g.sisi = jendela.sisi_tampak(terbuka, self.area, self.badan)
            g.perbarui_atap(jendela.tepi_tampak(terbuka, self.area, self.badan))

    def tutup_kotak(self):
        if self.kotak:
            self.kotak.destroy()
            self.kotak = None
            self.akar.after(30, self.kembalikan_fokus)

    def lepas(self, _):
        digeser, self.seret = self.seret and self.seret[2], None
        if digeser:
            if self.chibi:
                (t0, a), (t1, b) = self.lempar[0], self.lempar[-1]
                laju = (b - a) / (t1 - t0) if t1 - t0 > .02 and time.perf_counter() - t1 < .1 else 0
                self.gerak.jatuhkan(self.gerak.z, jepit(laju, -1800, 1800))
            self.gerak.ekspresi("kesal", True)
            self.akar.after(1800, lambda: self.kini or self.gerak.ekspresi("netral"))
            self.simpan()
        elif self.sentuhan.klik(time.perf_counter()):
            self.tutup_kotak()
            self.henti()
            self.s.kirim(jenis="potong")
            if self.chibi:
                self.gerak.goda()
            else:
                self.gerak.ekspresi("kesal", True)
            self.s.kirim(jenis="sentuh", apa="goda", suasana=self.gerak.suasana if self.chibi else None)
        elif self.kini or self.antre:
            self.henti()
            self.s.kirim(jenis="potong")
        else:
            self.tulis()

    def menu(self, e):
        m = tk.Menu(self.akar, tearoff=0, font=("Segoe UI", 10))
        m.add_command(label="Tulis ke Tsumii", command=self.tulis)
        m.add_command(label="Berhenti mendengarkan" if self.mode_mik == "bebas" else "Dengarkan aku (mik)", accelerator=self.pintasan, command=self.alih_mik)
        m.add_command(label=("✓ " if self.ingat["dipanggil"] else "") + "Menengok kalau dipanggil \"Tsumii\" (mik terus menyala)", command=self.alih_panggil)
        if self.mik_gagal:
            m.add_command(label="Mik lewat jendela Edge", command=lambda: self.s.kirim(jenis="panel"))
        m.add_command(label="Lihat layarku", command=lambda: self.s.kirim(jenis="tanya", teks="Coba lihat layarku. Menurutmu gimana?"))
        m.add_command(label=f"Hentikan fokus (sisa {self.fokus} menit)" if self.fokus else "Temani fokus 25 menit",
                      command=lambda: self.s.kirim(jenis="fokus", menit=0 if self.fokus else 25))
        m.add_command(label="Rangkuman hari ini", command=lambda: self.s.kirim(jenis="rangkuman"))
        b = tk.Menu(m, tearoff=0, font=("Segoe UI", 10))
        b.add_command(label="Suit", command=lambda: self.s.kirim(jenis="main", apa="suit"))
        b.add_command(label="Tebak-tebakan", command=lambda: self.s.kirim(jenis="main", apa="tebak"))
        b.add_command(label="Simpan bolanya" if self.bola else "Lempar bola", command=self.simpan_bola if self.bola else lambda: self.s.kirim(jenis="main", apa="bola"))
        m.add_cascade(label="Main bareng", menu=b)
        m.add_command(label="Nyanyi dong", command=lambda: self.s.kirim(jenis="nyanyi"))
        m.add_command(label="Folder lagu pribadi", command=self.buka_lagu)
        m.add_command(label="Ingatan dan pengingat", command=lambda: self.s.kirim(jenis="ingatan"))
        m.add_command(label="Intip buku hariannya", command=lambda: self.s.kirim(jenis="ingatan", hanya="diari"))
        m.add_separator()
        m.add_command(label="Lanjutkan pantauan" if not self.memantau else "Jeda pantauan", command=self.alih_pantau)
        m.add_command(label="Jadi ukuran penuh" if self.chibi else "Jadi chibi", command=self.ganti_bentuk)
        if self.chibi:
            m.add_command(label="Boleh jalan-jalan lagi" if self.ingat["tetap"] else "Diam di tempat", command=self.alih_tetap)
        u = tk.Menu(m, tearoff=0, font=("Segoe UI", 10))
        for n in UKURAN:
            u.add_command(label=("✓ " if n == self.ingat["ukuran_chibi" if self.chibi else "ukuran"] else "    ") + n, command=lambda n=n: self.ganti_ukuran(n))
        m.add_cascade(label="Ukuran", menu=u)
        for nama, x in (("Pindah ke kiri", 0), ("Pindah ke kanan", 1)):
            m.add_command(label=nama, command=lambda x=x: self.pindah(x))
        m.add_separator()
        nyala = awal.menyala()
        m.add_command(label=("✓ " if nyala else "") + "Nyala saat laptop dinyalakan", command=lambda: self.alih_awal(not nyala))
        m.add_command(label="Tidurkan Tsumii", command=self.tidurkan)
        if not fokus_sendiri():
            self.semula = U.GetForegroundWindow()
        U.SetForegroundWindow(self.hwnd)        # tanpa ini menunya tidak menutup saat kamu klik di tempat lain
        self.menu_buka = True
        m.tk_popup(e.x_root, e.y_root)
        m.grab_release()
        self.menu_buka = False
        self.akar.after(30, self.kembalikan_fokus)

    def alih_awal(self, nyala):
        try:
            jadi = awal.pasang(nyala)
            pesan = "Oke, mulai besok aku bangun duluan begitu laptopmu nyala." if jadi else "Ya sudah, bangunkan aku sendiri nanti."
        except OSError:
            pesan = "Windows nggak ngizinin aku ngubah itu."
        self.balon, self.balon_sampai = (pesan, "", self.gerak.nama), time.perf_counter() + 5

    def alih_mik(self):
        """Tombol mik: dengarkan semuanya, atau kembali ke keadaan semula."""
        semula = "panggil" if self.ingat["dipanggil"] else "mati"
        self.s.kirim(jenis="telinga", mode=semula if self.mode_mik == "bebas" else "bebas")

    def alih_panggil(self):
        self.ingat["dipanggil"] = nyala = not self.ingat["dipanggil"]
        self.simpan()
        if not nyala:
            self.balon, self.balon_sampai = ("Oke, mikmu kumatikan.", "", self.gerak.nama), time.perf_counter() + 4
        self.s.kirim(jenis="telinga", mode="panggil" if nyala else "mati")

    # main bareng
    def main_bola(self):
        if self.bola:
            return
        if not self.chibi:
            self.ganti_bentuk()                     # cuma badan kecilnya yang bisa berlari
        self.bola = JendelaBola(self)
        self.gerak.bola = self.bola.bola

    def simpan_bola(self, diam=False):
        if not self.bola:
            return
        self.bola.tutup()
        self.bola = None
        if self.chibi:
            self.gerak.bola = None
        if not diam:
            self.s.kirim(jenis="main", apa="bola_selesai")

    def buka_suit(self, buka):
        """Tiga tombol di dekatnya; tidak merebut fokus."""
        if not buka or self.suit:
            if not buka and self.suit:
                self.suit.destroy()
                self.suit = None
            return
        j = self.suit = tk.Toplevel(self.akar, bg="#262438", padx=10, pady=8)
        j.withdraw()
        j.title("Tsumii · suit")
        j.overrideredirect(True)
        j.attributes("-topmost", True)
        for i, (nama, gambar) in enumerate(zip(TANGAN, "✊✌✋")):
            tk.Button(j, text=f"{gambar}\n{nama.capitalize()}", width=8, relief="flat", bg="#3a3656", fg="#ffffff", activebackground="#a78be0", font=("Segoe UI Emoji", 12),
                      cursor="hand2", command=lambda n=nama: self.s.kirim(jenis="tangan", tangan=n)).grid(row=0, column=i, padx=4)
        j.update_idletasks()
        l, t = j.winfo_reqwidth(), j.winfo_reqheight()
        kaki = self.area[3] - (int(self.gerak.z) if self.chibi else 0)
        x = self.x + (self.lebar + int(self.badan * .9)) // 2 if self.x + self.lebar // 2 < self.area[2] // 2 else self.x + (self.lebar - int(self.badan * .9)) // 2 - l
        j.geometry(f"+{jepit(x, self.area[0] + 8, self.area[2] - l - 8)}+{int(jepit(kaki - t - 40, self.area[1] + 8, self.area[3] - t - 8))}")
        h = U.GetParent(j.winfo_id())
        U.SetWindowLongW(h, -20, U.GetWindowLongW(h, -20) | 0x80 | 0x8000000)
        j.deiconify()
        self.akar.after(1, self.kembalikan_fokus)

    def buka_ingatan(self, d):
        """Jendela kecil berisi semua yang dia ingat; tiap baris bisa dihapus."""
        j = self.buku
        if not (j and j.winfo_exists()):
            j = self.buku = tk.Toplevel(self.akar, bg="#262438", padx=18, pady=14)
            j.title("Tsumii · ingatan")
            j.geometry(f"560x480+{(self.area[2] - 560) // 2}+{(self.area[3] - 480) // 2}")
            j.minsize(420, 240)
        for w in j.winfo_children():
            w.destroy()
        kanvas = tk.Canvas(j, bg="#262438", highlightthickness=0)
        gulir = tk.Scrollbar(j, command=kanvas.yview)
        isi = tk.Frame(kanvas, bg="#262438")
        kanvas.configure(yscrollcommand=gulir.set)
        kanvas.pack(fill="both", expand=True)
        bingkai = kanvas.create_window(0, 0, window=isi, anchor="nw")

        def sesuaikan(_):
            kanvas.configure(scrollregion=kanvas.bbox("all"))
            if isi.winfo_reqheight() > kanvas.winfo_height() > 1:
                gulir.pack(side="right", fill="y", before=kanvas)
            else:
                gulir.pack_forget()
        isi.bind("<Configure>", sesuaikan)
        kanvas.bind("<Configure>", lambda e: kanvas.itemconfigure(bingkai, width=e.width))
        j.bind("<MouseWheel>", lambda e: gulir.winfo_ismapped() and kanvas.yview_scroll(-e.delta // 120, "units"))
        j.bind("<Escape>", lambda _: j.destroy())
        bagian = (("Buku harian Tsumii (rahasia, katanya)", "diari", "Belum ada. Dia menulis tiap malam sesudah kamu cukup lama di laptop."),)
        if d.get("hanya") != "diari":
            bagian = (("Hubungan kalian", "akrab", ""),
                      ("Pengingat", "pengingat", "Belum ada. Coba bilang: ingetin aku makan jam 7 malam."),
                      ("Yang kuingat tentangmu", "catatan", "Belum ada. Ceritakan sesuatu tentang dirimu."),
                      ("Lama kegiatanmu", "harian", "Belum ada."), *bagian)
        for judul, apa, kosong in bagian:
            tk.Label(isi, text=judul, bg="#262438", fg="#c3b6ee", font=("Segoe UI Semibold", 12)).pack(anchor="w", pady=(4, 6))
            for x in d.get(apa) or [None]:
                baris = tk.Frame(isi, bg="#262438")
                baris.pack(fill="x", pady=2)
                teks = kosong if x is None else x["teks"] if apa != "pengingat" else f"{x['kapan'][8:10]}/{x['kapan'][5:7]} {x['kapan'][11:16].replace(':', '.')}  {x['teks']}"
                if x and "id" in x:
                    tk.Button(baris, text="Hapus", relief="flat", bg="#3a3656", fg="#ffffff", activebackground="#a78be0", font=("Segoe UI", 9), cursor="hand2",
                              command=lambda x=x, apa=apa: self.s.kirim(jenis="hapus", apa=apa, id=x["id"], hanya=d.get("hanya"))).pack(side="right", padx=(10, 6))
                tk.Label(baris, text=teks, bg="#262438", fg="#ffffff" if x else "#a9a6bd", font=("Segoe UI", 11), wraplength=400, justify="left").pack(side="left", anchor="w")
            tk.Frame(isi, bg="#262438", height=12).pack()
        j.lift()
        j.focus_force()

    def alih_pantau(self):
        self.memantau = not self.memantau
        self.s.kirim(jenis="pantau", nyala=self.memantau)

    def ganti_ukuran(self, nama):
        self.ingat["ukuran_chibi" if self.chibi else "ukuran"] = nama
        self.simpan()
        self.siapkan_ukuran()

    def pindah(self, x):
        self.ingat["x"] = float(x)
        if self.chibi:
            if self.gerak.alas:
                self.gerak.turun()
                return self.akar.after(1100, lambda: self.chibi and self.gerak.pergi_ke(self.gerak.lantai[x], True))
            return self.gerak.pergi_ke(self.gerak.lantai[x], True)
        self.simpan()
        self.letakkan()
        self.gerak.naik = [780.0, 0.0]

    def tidurkan(self):
        self.henti()
        self.simpan()
        self.gerak.pergi = True
        self.akar.after(700, lambda: self.s.kirim(jenis="tidur"))
        self.akar.after(3000, self.akar.destroy)

    # kotak tulis
    def tulis(self):
        if self.kotak:
            self.kotak.focus_force()
            return
        if not fokus_sendiri():
            self.semula = U.GetForegroundWindow()
        k = self.kotak = tk.Toplevel(self.akar, bg="#a78be0", padx=2, pady=2)
        k.title("Tsumii · tulis")
        k.overrideredirect(True)
        k.attributes("-topmost", True)
        d = tk.Frame(k, bg="#262438", padx=12, pady=8)
        d.pack()
        tk.Label(d, text="Tulis ke Tsumii, lalu tekan Enter", bg="#262438", fg="#c3b6ee", font=("Segoe UI", 9)).pack(anchor="w")
        isi = tk.Entry(d, width=34, bg="#262438", fg="#ffffff", insertbackground="#ffffff", relief="flat", font=("Segoe UI", 12))
        isi.pack(pady=(4, 0))

        def tutup(_=None):
            self.tutup_kotak()

        def kirim(_):
            teks = isi.get().strip()[:1000]
            tutup()
            if teks:
                self.s.kirim(jenis="tanya", teks=teks)
        isi.bind("<Return>", kirim)
        k.bind("<Escape>", tutup)
        # Fokus yang pindah ke kolom isian juga memicu FocusOut, jadi pastikan dulu fokusnya benar-benar keluar.
        k.bind("<FocusOut>", lambda _: self.akar.after(120, lambda: self.kotak is k and k.focus_get() is None and tutup()))
        k.update_idletasks()
        l, t = k.winfo_reqwidth(), k.winfo_reqheight()
        x = jepit(self.x + (self.lebar - l) // 2, self.area[0] + 8, self.area[2] - l - 8)
        kaki = self.area[3] - (int(self.gerak.z) if self.chibi else 0)
        y = kaki - self.badan - t
        k.geometry(f"+{x}+{y if y >= self.area[1] + 8 else min(kaki + 40, self.area[3] - t - 8)}")
        k.focus_force()
        isi.focus_set()

    # percakapan
    def henti(self):
        self.antre.clear()
        self.pemutar.henti()
        self.kini, self.bisu_sampai, self.berakhir = None, 0, True
        self.balon_sampai = 0

    def terima(self, d):
        jenis = d["jenis"]
        if jenis == "tersambung" and not self.disapa:
            self.disapa = True
            self.s.kirim(jenis="tanya", teks="(baru saja membangunkanmu)")
            if self.ingat["dipanggil"]:
                self.s.kirim(jenis="telinga", mode="panggil")
        elif jenis == "tamat":
            self.akar.destroy()
        elif jenis == "layar":
            self.memantau, self.fokus = d.get("memantau", self.memantau), d.get("fokus", 0)
            self.gerak.akrab = int(jepit(d.get("akrab", 1), 0, 3))
        elif jenis == "ingatan":
            self.buka_ingatan(d)
        elif jenis == "pintasan":
            self.alih_mik()
        elif jenis == "terdengar":
            self.terdengar = d["teks"]
        elif jenis == "melihat":
            self.gerak.lakukan("tengok")
        elif jenis == "telinga":
            self.kabar_mik(d["keadaan"], d.get("mb"), d.get("mode"))
        elif jenis == "main":
            self.main_bola()
        elif jenis == "suit":
            self.buka_suit(d["buka"])
        elif jenis == "mikir":
            if d.get("pengguna"):
                self.henti()
        elif jenis in ("gumam", "ucap", "lanjut"):
            self.berakhir = False
            self.antre.append(d)
        elif jenis == "selesai":
            self.berakhir = True
        elif jenis == "diam":
            self.henti()
        elif jenis == "galat":
            self.henti()
            self.gerak.ekspresi("khawatir")
            self.balon, self.balon_sampai = (d.get("teks", ""), "", "khawatir"), time.perf_counter() + 6

    def buka_lagu(self):
        PRIBADI.mkdir(exist_ok=True)
        os.startfile(PRIBADI)

    def kabar_mik(self, keadaan, mb=None, mode=None):
        tadi, self.mode_mik = self.mode_mik, mode or self.mode_mik
        if keadaan == "dipanggil":                      # langsung menengok ke arahmu
            self.gerak.lakukan("miring")
            self.gerak.ekspresi("kaget", True)
            self.akar.after(700, lambda: self.kini or self.gerak.ekspresi("netral"))
            return
        if keadaan == "senyap":
            if not self.kini:
                self.balon, self.balon_sampai = ("Dari tadi nggak kedengeran apa-apa. Mikmu mati kali? Coba cek tombol mik di keyboard.", "", self.gerak.nama), time.perf_counter() + 9
            return
        pesan = {"menyiapkan": "Bentar, aku siapin telinga dulu.", "mengunduh": f"Aku lagi ngunduh pendengaran, sekitar {mb or 460} MB. Sekali ini aja.",
                 "galat": "Mik-nya nggak bisa kupakai. Coba cek izin mik di Windows."}.get(keadaan)
        if keadaan == "siap" and (self.mik in ("menyiapkan", "mengunduh") or tadi != self.mode_mik):
            pesan = "Oke, aku dengerin. Ngomong aja." if self.mode_mik == "bebas" else "Panggil aja namaku kalau perlu. Yang lain nggak kusimak."
        if keadaan == "bicara" and not self.kini:
            self.gerak.lakukan("miring")                # memiringkan kepala tanda menyimak
        self.mik_gagal = keadaan == "galat" or self.mik_gagal and keadaan != "siap"
        self.mik = "" if keadaan in ("galat", "mati") else keadaan
        if pesan and not self.kini:
            self.balon, self.balon_sampai = (pesan, "", self.gerak.nama), time.perf_counter() + 5

    def obrolan(self, t):
        if self.kini and self.pemutar.habis and t > self.bisu_sampai:
            self.kini = None
            self.balon_sampai = t + (1.6 if self.berakhir and not self.antre else 6)
        if self.kini is None and self.antre:
            d = self.kini = self.antre.popleft()
            teks = d.get("kalimat") or d.get("teks") or ""
            if d["jenis"] == "gumam" and self.terdengar:
                teks, d["asli"], self.terdengar = f"“{self.terdengar}”", "", ""     # tunjukkan apa yang didengarnya
            if d["jenis"] != "gumam":
                self.gerak.ekspresi(d.get("ekspresi"), True)
            self.balon, self.balon_sampai = (teks, d.get("asli") or "", self.gerak.nama), math.inf
            try:
                self.pemutar.putar(base64.b64decode(d["audio"]))
            except Exception as e:      # tanpa audio, atau alat suara sedang tidak ada: teksnya tetap terbaca
                if d.get("audio"):
                    print(f"[pojok] suara tidak bisa diputar: {type(e).__name__}: {e}")
                self.pemutar.henti()
                self.bisu_sampai = t + .9 + len(teks) * .055
        if self.kini and self.kini.get("lagu"):         # lirik berjalan mengikuti lagunya
            lirik = [*self.kini["lagu"]["lirik"], [self.kini["lagu"]["selesai"], "", ""]]
            kini = next((x for x, y in zip(lirik, lirik[1:]) if x[0] <= self.pemutar.posisi < y[0]), None)
            self.balon = (f"♪ {kini[2]}", kini[1], self.gerak.nama) if kini else (self.kini["kalimat"], "", self.gerak.nama)
            self.jeda_vokal = len(lirik) > 1 and not kini       # selagi hanya gitar, mulutnya diam
            self.kuat = self.kini["lagu"].get("kuat", 1)
        else:
            self.jeda_vokal, self.kuat = False, 1
        if self.berakhir and self.kini is None and t > self.balon_sampai and self.balon[0]:
            self.balon = ("", "", "")
            self.gerak.ekspresi("netral")
        self.gerak.sibuk = bool(self.kini or self.antre or self.balon[0] or self.mik == "bicara")
        bunyi = bool(self.kini or self.antre or not self.berakhir)
        if bunyi != self.berbunyi:
            self.berbunyi = bunyi
            self.s.kirim(jenis="bunyi", nyala=bunyi)    # telinganya ditutup selagi dia sendiri bersuara

    def perbarui_lapis(self, paksa=False):
        dekor = EKSPRESI[self.gerak.nama].get("dekor", "")
        if self.gerak.mau_tidur:
            dekor = "ngantuk"
        tampak = (max(0, self.area[0] - self.x), min(self.lebar, self.area[2] - self.x))
        kepala = None
        if self.chibi:
            di_bawah = self.pijak != self.bawah
            kepala = (chibi.letak_kepala(self.gerak, self.badan) + self.pijak - 4, self.pijak - self.bawah if di_bawah else None)
        kunci = (self.balon[0], self.balon[1], dekor, tampak if self.balon[0] else None, kepala if self.balon[0] or dekor else None)
        if paksa or kunci != getattr(self, "kunci_lapis", None):
            self.kunci_lapis = kunci
            self.kanvas.pasang_lapis(gambar_lapis((self.lebar, self.tinggi), self.badan, *kunci))

    def detak(self):
        t = time.perf_counter()
        dt, self.lalu = t - self.lalu, t
        try:
            while True:
                self.terima(self.s.masuk.get_nowait())
        except queue.Empty:
            pass
        except tk.TclError:
            return
        self.obrolan(t)
        if t - self.cek > 1:
            self.cek = t
            if not fokus_sendiri():
                self.semula = U.GetForegroundWindow()
            elif not self.menu_buka and not (self.buku and self.buku.winfo_exists()):
                self.kembalikan_fokus()             # jangan sampai ketikan pengguna tertahan di sini
            diam = lama_diam()
            if self.gerak.mau_tidur and diam < 2:
                self.gerak.ekspresi("kaget", True)
                self.akar.after(1200, lambda: self.kini or self.gerak.ekspresi("netral"))
            self.gerak.mau_tidur = diam > 180 and not self.gerak.sibuk
            self.gerak.ditinggal = diam > 75
            sembunyi = layar_penuh()
            if sembunyi != self.tersembunyi:
                self.tersembunyi = sembunyi
                self.j.withdraw() if sembunyi else self.tampilkan()
        m = wintypes.POINT()
        U.GetCursorPos(ctypes.byref(m))
        mx, my = self.x + self.lebar * .47, self.area[3] - self.badan * .43
        self.gerak.kursor, self.gerak.kursor_z = m.x, self.area[3] - m.y
        self.rasakan(t, m.x, m.y)
        if self.chibi and not self.tersembunyi:
            self.ikuti_jendela(t, dt)
        self.gerak.pandang = (jepit((m.x - mx) / (self.area[2] * .3), -1, 1), jepit((m.y - my) / (self.area[3] * .4), -1, 1))
        if not self.seret:
            self.gerak.tarik *= math.exp(-dt * 6)
        g, tuju = self.gerak, 0 if self.jeda_vokal else jepit((self.pemutar.keras * self.kuat - .012) * 5.5, 0, 1)
        g.mulut += (tuju - g.mulut) * (.6 if tuju > g.mulut else .35)
        pose = g.langkah(dt)
        letak = None
        if self.chibi:
            a, b = self.batas()
            self.x = int(g.x - self.lebar / 2)
            self.ingat["x"], self.ingat["hati"] = jepit((self.x - a) / max(1, b - a), 0, 1), round(g.hati, 3)
            g.tetap = self.ingat["tetap"] or bool(self.fokus)       # selama sesi fokus dia ikut duduk tenang
            sempit = self.area[3] - self.area[1] - g.z < self.badan + 130        # di atas kepalanya tidak ada tempat untuk balon
            self.pijak = pose["pijak"] = self.tinggi - self.badan - 8 if sempit else self.bawah
            letak = (self.x, self.area[3] - self.tinggi - int(g.z) + self.pijak - 4)
        if self.bola:
            self.bola.tempel(min(dt, .05))
            if self.bola.bola.sepi > SENDIRI or self.tersembunyi:
                self.simpan_bola()
        if not self.tersembunyi:
            self.perbarui_lapis()
            self.kanvas.gambar(pose, self.lembar.memori)
            self.lembar.tempel(self.hwnd, letak)
        jarak = 250 if self.tersembunyi and not self.antre else 66 if g.mau_tidur else 30
        if self.bola:
            jarak = 16
        if self.chibi and jarak == 30 and (g.keadaan in ("jalan", "lari", "diseret", "intip", "panjat", "gantung", "gelantung") or g.di_udara or g.goyah > 1):
            jarak = 16                                              # berpindah tempat butuh gambar lebih rapat supaya mulus
        self.akar.after(max(1, jarak - int((time.perf_counter() - t) * 1000)), self.detak)

    def tampilkan(self):
        if not fokus_sendiri():
            self.semula = U.GetForegroundWindow()
        self.j.deiconify()
        self.j.attributes("-topmost", True)
        for jeda in (1, 60, 250):
            self.akar.after(jeda, self.kembalikan_fokus)

    def kembalikan_fokus(self):
        """Tk mengambil fokus saat jendelanya muncul; kembalikan supaya ketikan pengguna tidak salah masuk."""
        if self.semula and not self.kotak and fokus_sendiri():
            U.SetForegroundWindow(self.semula)

    def jalan(self):
        self.s.start()
        kombinasi = os.environ.get("SAGA_PINTASAN", "")
        threading.Thread(target=tombol_cepat, args=(kombinasi, self.s.masuk, lambda: setattr(self, "pintasan", kombinasi.title())), daemon=True).start()
        if self.chibi:
            self.gerak.jatuhkan(self.area[3] * .6)
        self.detak()
        self.tampilkan()
        self.akar.mainloop()
        self.pemutar.henti()


if __name__ == "__main__":
    Pojok().jalan()
