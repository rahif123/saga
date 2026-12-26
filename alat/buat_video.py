"""Membuat media/tsumii.mp4: badan, gerak, dan balon asli Tsumii di atas layar pura-pura.

Layar dan dialognya ditulis tangan; layar pengguna tidak direkam. Suaranya AivisSpeech 花音.
Jalankan: .venv\\Scripts\\python -m alat.buat_video
"""
import asyncio
import math
import random
import sys
from pathlib import Path

import av
import miniaudio
import numpy as np
from PIL import Image, ImageDraw

from saga import chibi
from saga.bola import RAIH, Bola
from saga.mesin import Aivis
from saga.pojok import AKAR, BIDANG, EKSPRESI, LAJU, Gerak, Kanvas, _bungkus, _huruf, gambar_lapis, jepit

PRATINJAU = "--pratinjau" in sys.argv        # hanya cuplikannya, ke .cache-suara/papan.png
L, T, FPS = 1280, 720, 30
BADAN = 390
KL, KT = int(BADAN * BIDANG[2] / BIDANG[3]), int(BADAN * 1.3)
X = L - KL + 26

LANTAI, KECIL = T - 46, 235                 # tepi atas taskbar; tinggi badan chibi
PIJAK = 40                                  # ruang di bawah lantai untuk kaki yang menjuntai
CL, CT = 440, KECIL + 170 + PIJAK
CATATAN = (400, 270)                        # ukuran jendela yang dinaiki chibi

# Bagian pertama, badan ukuran penuh. (adegan, "kamu", ucapan) | (adegan, ekspresi, Jepang, subtitle) | (adegan, "jeda", detik)
NASKAH = [
    ("kode", "jeda", 1.8),
    ("video", "jeda", 1.3),
    ("video", "kesal", "はあ？また動画？コードはどうしたのよ。", "Hah? Nonton video lagi? Kodemu gimana?"),
    ("video", "malu", "べ、別に心配してるわけじゃないから。", "B-bukannya aku khawatir, ya."),
    ("galat", "jeda", .7),
    ("galat", "kamu", "Tsumii, lihat layarku deh. Ini kenapa error?"),
    ("galat", "netral", "ゼロで割ってるじゃない、これ。", "Kamu membagi dengan nol, tuh."),
    ("galat", "senyum", "空のリストかどうか、先に確認しなさい。", "Cek dulu listnya kosong atau nggak."),
    ("beres", "menu", 2.0),
]
# Bagian kedua, chibi. (adegan, tingkah, detik paling sedikit, ekspresi, Jepang, subtitle)
NASKAH_CHIBI = [
    ("jendela", "jatuh", 1.0, "netral", "", ""),
    ("jendela", "diam", 0, "kaget", "えっ、ちっちゃくなってる！？", "Eh, kok aku jadi kecil!?"),
    ("jendela", "naik", 1.9, "netral", "", ""),
    ("jendela", "baca", 2.2, "netral", "", ""),
    ("jendela", "panggil", 1.3, "netral", "", ""),
    ("jendela", "jawab", 0, "senyum", "なによ、聞いてるわよ。", "Apa sih, aku dengerin kok."),
    ("jendela", "gantung", 2.5, "netral", "", ""),
    ("jendela", "intip", 3.6, "netral", "", ""),
    ("jendela", "ketahuan", 0, "kaget", "ひゃっ、見つかった！", "Hyaa, ketahuan!"),
    ("jendela", "keluar", 1.3, "malu", "", ""),
    ("jendela", "tarik", 1.1, "netral", "", ""),
    ("jendela", "sentak", 1.3, "kaget", "きゃっ！", "Kyaa!"),
    ("jendela", "menghentak", 0, "kesal", "ちょっと、動かさないで！", "Hei, jendelanya jangan digeser!"),
    ("jendela", "diangkat", 2.1, "kaget", "ちょ、ちょっと！下ろしてよ！", "T-tunggu! Turunin aku!"),
    ("jendela", "dilempar", 1.0, "kaget", "", ""),
    ("jendela", "pusing", 2.0, "khawatir", "目が、回る……。", "Kepalaku... muter-muter..."),
    ("jendela", "tolak", 0, "kesal", "今さら撫でても、許さないんだから。", "Baru sekarang ngelus? Belum kumaafin."),
    ("cabut", "diam", .7, "netral", "", ""),
    ("cabut", "menghentak", 0, "kesal", "ちょっと、私のごはん！", "Hei, itu makananku!"),
    ("main", "bola_ajak", 0, "tertawa", "ほら、投げて投げて！", "Ayo, lempar, lempar!"),
    ("main", "bola", 6.0, "senyum", "", ""),
    ("malam", "duduk", .6, "netral", "", ""),
    ("malam", "duduk", 0, "senyum", "今日はプログラミング三時間十分ね。", "Hari ini kamu ngoding tiga jam sepuluh menit."),
    ("diari", "duduk", 2.6, "netral", "", ""),
    ("diari", "diam", 0, "malu", "ちょっ、み、見ないでよ！", "H-hei, jangan dibaca!"),
    ("larut", "tidur", 2.2, "netral", "", ""),
    ("tutup", "pamit", 0, "malu", "ま、また明日ね。", "S-sampai besok, ya."),
    ("tutup", "pamit", 1.6, "senyum", "", ""),
]
JAM = {"kode": "16.02", "video": "16.10", "galat": "16.31", "beres": "16.33", "jendela": "16.35", "cabut": "16.52", "main": "17.05", "malam": "21.00", "diari": "22.10", "larut": "22.15", "tutup": "21.00"}
KODE = ["def rata_rata(nilai):", "    return sum(nilai) / len(nilai)", "", "data = []", "print(rata_rata(data))"]
BERES = ["def rata_rata(nilai):", "    if not nilai:", "        return 0", "    return sum(nilai) / len(nilai)", "", "data = []", "print(rata_rata(data))"]


def layar(adegan):
    im = Image.new("RGB", (L, T), "#31566b")
    d = ImageDraw.Draw(im)
    mono, biasa, tebal = _huruf(21, "consola.ttf"), _huruf(18, "segoeui.ttf"), _huruf(30, "seguisb.ttf")
    if adegan == "tutup":
        d.rectangle((0, 0, L, T), fill="#262438")
        d.text((90, 210), "Tsumii", "#ffffff", _huruf(92, "seguisb.ttf"))
        d.text((94, 330), "Teman virtual yang tinggal di pojok layar.", "#c3b6ee", _huruf(28, "segoeui.ttf"))
        for i, k in enumerate(("Python, OpenGL, Whisper lokal, Claude", "Suara: AivisSpeech 花音", "Chibi digambar lewat kode, ilustrasi besarnya dibuat dengan ChatGPT", "Layar dan dialog di video ini ditulis untuk demo")):
            d.text((94, 420 + i * 32), k, "#a9a6bd", _huruf(19, "YuGothM.ttc", "meiryo.ttc"))
        return im
    if adegan in ("jendela", "cabut", "main", "malam", "diari", "larut"):
        d.rounded_rectangle((50, 150, 590, 640), 10, fill="#1f2130")
        d.rounded_rectangle((50, 150, 590, 190), 10, fill="#2b2e42")
        d.text((70, 157), "nilai.py", "#c9cce0", biasa)
        for i, k in enumerate(BERES):
            d.text((74, 212 + i * 32), f"{i + 1:>2}", "#666b88", mono)
            d.text((120, 212 + i * 32), k, "#e5e7f2", mono)
        d.rectangle((0, T - 46, L, T), fill="#1d2733")
        d.text((L - 20, T - 36), JAM[adegan], "#ffffff", biasa, "ra")
        baterai(d, L - 128, T - 32, adegan != "cabut")
        if adegan == "diari":
            halaman_diari(d)
        return im
    d.rounded_rectangle((50, 40, 1010, 640), 10, fill="#ffffff" if adegan == "video" else "#1f2130")
    d.rounded_rectangle((50, 40, 1010, 80), 10, fill="#d9dee3" if adegan == "video" else "#2b2e42")
    judul = "Kompilasi kucing kaget - TontonYuk" if adegan == "video" else "nilai.py"
    d.text((70, 47), judul, "#30343a" if adegan == "video" else "#c9cce0", biasa)
    if adegan == "video":
        d.rectangle((80, 105, 700, 455), fill="#12151c")
        d.polygon([(365, 240), (365, 320), (430, 280)], fill="#ffffff")
        d.rectangle((80, 447, 330, 455), fill="#d8453e")
        d.text((80, 475), "Kompilasi kucing kaget, bagian 47", "#1c1f24", tebal)
        d.text((80, 520), "2,1 juta kali ditonton", "#5b6068", biasa)
        for i in range(4):
            d.rectangle((725, 105 + i * 112, 865, 185 + i * 112), fill=("#9db4c0", "#c2a99b", "#a3b89a", "#b3a3c2")[i])
            d.rectangle((880, 112 + i * 112, 985, 122 + i * 112), fill="#c4c9cf")
            d.rectangle((880, 134 + i * 112, 950, 144 + i * 112), fill="#dde1e5")
    else:
        for i, k in enumerate(BERES if adegan == "beres" else KODE):
            d.text((80, 108 + i * 32), f"{i + 1:>2}", "#666b88", mono)
            d.text((128, 108 + i * 32), k, "#e5e7f2", mono)
        d.line((50, 400, 1010, 400), fill="#3b3f58", width=2)
        d.text((74, 412), "Terminal", "#9aa0c0", biasa)
        if adegan == "galat":
            for i, k in enumerate(("Traceback (most recent call last):", '  File "nilai.py", line 5, in <module>', '  File "nilai.py", line 2, in rata_rata', "ZeroDivisionError: division by zero")):
                d.text((74, 448 + i * 30), k, "#ff8d8d" if i == 3 else "#c9cce0", mono)
        elif adegan == "beres":
            d.text((74, 448), "0", "#b7e3a1", mono)
    d.rectangle((0, T - 46, L, T), fill="#1d2733")
    d.text((L - 20, T - 36), JAM[adegan], "#ffffff", biasa, "ra")
    return im


def baterai(d, x, y, dicolok):
    d.rounded_rectangle((x, y, x + 32, y + 17), 4, outline="#ffffff", width=2)
    d.rectangle((x + 33, y + 5, x + 35, y + 12), fill="#ffffff")
    d.rectangle((x + 4, y + 4, x + (24 if dicolok else 13), y + 13), fill="#8fd694" if dicolok else "#f0c46a")
    if dicolok:
        d.polygon([(x + 18, y - 4), (x + 9, y + 10), (x + 16, y + 10), (x + 13, y + 21), (x + 24, y + 6), (x + 17, y + 6)], fill="#ffffff", outline="#1d2733")
    else:
        d.ellipse((x - 14, y - 15, x + 48, y + 31), outline="#ff8d8d", width=3)


def halaman_diari(d):
    """Halaman buku harian yang sedang dibaca pengguna."""
    d.rounded_rectangle((90, 90, 640, 470), 12, fill="#fff8ef", outline="#a78be0", width=3)
    d.text((124, 112), "Buku harian Tsumii", "#7a5fc0", _huruf(27, "seguisb.ttf"))
    d.text((124, 150), "Rahasia. Jangan dibaca!", "#b0708a", _huruf(17, "segoeui.ttf"))
    baris = ("Hari ini dia ngoding tiga jam sepuluh menit.", "Dia bilang aku lucu. Agak senang, sih...", "", "Ah, cuma kebetulan aja, kok!", "Bukannya aku nungguin dia besok.")
    for i, k in enumerate(baris):
        d.line((124, 226 + i * 44, 606, 226 + i * 44), fill="#e3d3f0", width=2)
        d.text((126, 194 + i * 44), k, "#3b1626", _huruf(21, "segoeprint.ttf", "segoepr.ttf", "segoeui.ttf"))


def catatan(im, x, y):
    """Jendela kecil yang bisa digeser."""
    d, (l, t), biasa = ImageDraw.Draw(im), CATATAN, _huruf(18, "segoeui.ttf")
    d.rounded_rectangle((x, y, x + l, y + t), 10, fill="#fffdf6")
    d.rounded_rectangle((x, y, x + l, y + 40), 10, fill="#ead9a8")
    d.rectangle((x, y + 28, x + l, y + 40), fill="#ead9a8")
    d.text((x + 18, y + 7), "Catatan", "#4a3f22", biasa)
    d.text((x + l - 26, y + 7), "×", "#4a3f22", biasa, "ma")
    for i, k in enumerate(("Bab 2: perbaiki tabel", "Balas pesan dosen", "Beli kertas A4")):
        d.rectangle((x + 22, y + 66 + i * 42, x + 38, y + 82 + i * 42), outline="#8d8468", width=2)
        d.text((x + 52, y + 61 + i * 42), k, "#3d3a30", _huruf(19, "segoeui.ttf"))
    return im


def ucapan_kamu(im, teks):
    d = ImageDraw.Draw(im)
    huruf = _huruf(25, "seguisb.ttf")
    baris = _bungkus(teks, huruf, 560)
    lebar, tinggi = max(huruf.getlength(b) for b in baris) + 48, len(baris) * 34 + 54
    x, y = 90, T - 70 - tinggi
    d.rounded_rectangle((x, y, x + lebar, y + tinggi), 16, fill="#ffffff", outline="#2f7d6b", width=3)
    d.text((x + 24, y + 10), "Kamu", "#2f7d6b", _huruf(17, "seguisb.ttf"))
    for i, b in enumerate(baris):
        d.text((x + 24, y + 33 + i * 34), b, "#1c1f24", huruf)
    return im


async def suara():
    mesin, hasil = Aivis("花音"), {}
    if not await mesin.nyalakan():
        raise SystemExit("AivisSpeech belum terpasang")
    for ekspresi, teks in [(b[1], b[2]) for b in NASKAH if len(b) == 4] + [(b[3], b[4]) for b in NASKAH_CHIBI if b[4]]:
        if teks not in hasil:
            wav = await mesin.ucapkan(teks, ekspresi)
            hasil[teks] = np.array(miniaudio.decode(wav, output_format=miniaudio.SampleFormat.SIGNED16, nchannels=1, sample_rate=LAJU).samples, "f4") / 32768
    await mesin.tutup()
    return hasil


def menu(im, maju):
    """Menu klik kanan; pilihan "Jadi chibi" disorot sesaat sebelum ditekan."""
    d, huruf = ImageDraw.Draw(im), _huruf(17, "segoeui.ttf")
    pilihan = ("Tulis ke Tsumii", "Dengarkan aku (mik)", "Lihat layarku", "Temani fokus 25 menit", "Jadi chibi", "Tidurkan Tsumii")
    x, y = 690, 330
    d.rectangle((x, y, x + 260, y + 34 * len(pilihan) + 12), fill="#f6f6f8", outline="#a9acb5")
    for i, k in enumerate(pilihan):
        if i == 4 and maju > .5:
            d.rectangle((x + 4, y + 6 + i * 34, x + 256, y + 38 + i * 34), fill="#d8cdf7")
        d.text((x + 22, y + 10 + i * 34), k, "#22242c", huruf)


class Rekaman:
    def __init__(self, tujuan):
        self.wadah = av.open(str(tujuan), "w", options={"movflags": "faststart"})
        self.v = self.wadah.add_stream("libx264", rate=FPS)
        self.v.width, self.v.height, self.v.pix_fmt = L, T, "yuv420p"
        self.v.options = {"crf": "21", "preset": "veryfast"}
        self.a = self.wadah.add_stream("aac", rate=LAJU, layout="mono")
        self.potongan, self.tetikus, self.n = [], [640., 400.], 0

    def suara(self, audio, lama):
        """Senyap sepanjang adegan dengan ucapan di awalnya; hasilnya dibagi per bingkai."""
        bingkai = round(lama * FPS)
        diam = np.zeros(bingkai * LAJU // FPS, "f4")
        diam[:len(audio)] = audio[:len(diam)]
        self.potongan.append(diam)
        return [diam[i * LAJU // FPS:(i + 1) * LAJU // FPS] for i in range(bingkai)]

    def gerakkan(self, x, y, cepat=.07):
        for s, tuju in ((0, x), (1, y)):
            self.tetikus[s] += (tuju + 14 * math.sin(self.n * .05 + s) * (cepat < .1) - self.tetikus[s]) * cepat

    def simpan(self, latar, isi, lebar, tinggi, x, y, kursor=True, lapisan=None):
        hasil, badan = latar.copy(), np.frombuffer(isi, "u1").reshape(tinggi, lebar, 4)[::-1].astype("f4")
        a, b, c, d = max(0, x), max(0, y), min(L, x + lebar), min(T, y + tinggi)
        potong = badan[b - y:d - y, a - x:c - x]
        hasil[b:d, a:c] = (hasil[b:d, a:c] * (1 - potong[..., 3:] / 255) + potong[..., 2::-1]).clip(0, 255)
        im = Image.fromarray(hasil)
        if lapisan:
            lapisan(im)
        if kursor:
            mx, my = self.tetikus
            ImageDraw.Draw(im).polygon([(mx, my), (mx, my + 22), (mx + 6, my + 17), (mx + 15, my + 16)], fill="#ffffff", outline="#111111")
        if not PRATINJAU:
            self.wadah.mux(self.v.encode(av.VideoFrame.from_image(im)))
        self.n += 1
        return im

    def tutup(self):
        self.wadah.mux(self.v.encode())
        semua = (np.concatenate(self.potongan) * 32000).clip(-32767, 32767).astype("<i2")
        f = av.AudioFrame.from_ndarray(semua[None], format="s16", layout="mono")
        f.sample_rate = LAJU
        self.wadah.mux(self.a.encode(f))
        self.wadah.mux(self.a.encode())
        self.wadah.close()


def tempel_bola(im, b, gambar, n):
    sisi = round(2 * b.jari)
    im.paste(q := gambar[n // 6 % len(gambar)].resize((sisi, sisi)).rotate(-math.degrees(b.putar), Image.BICUBIC), (round(b.x - b.jari), round(LANTAI - b.z - sisi)), q)


def buka_mulut(g, jendela):
    tuju = jepit((float(np.sqrt((jendela ** 2).mean())) - .012) * 5.5, 0, 1)
    g.mulut += (tuju - g.mulut) * (.6 if tuju > g.mulut else .35)


def bagian_besar(r, rekaman):
    kanvas, isi = Kanvas(KL, KT, BADAN), bytearray(KL * KT * 4)
    g = Gerak(random.Random(4))
    g.berikut = 1e9
    arah = {"kode": (420, 230), "video": (400, 280), "galat": (330, 540), "beres": (380, 200)}
    for b in NASKAH:
        adegan, jenis, ucap = b[0], b[1], len(b) == 4
        dasar = layar(adegan)
        audio = rekaman[b[2]] if ucap else np.zeros(0, "f4")
        lama = 2.5 if jenis == "kamu" else len(audio) / LAJU + .35 if ucap else b[2]
        teks, asli = (b[3], b[2]) if ucap else ("", "")
        if jenis == "kamu":
            dasar = ucapan_kamu(dasar, b[2])
            g.lakukan("miring")
        g.ekspresi(jenis if ucap else "netral", ucap)
        g.sibuk = bool(teks)
        kanvas.pasang_lapis(gambar_lapis((KL, KT), BADAN, teks, asli, EKSPRESI[g.nama].get("dekor", ""), (0, L - X)))
        latar, bagian = np.asarray(dasar), r.suara(audio, lama)
        for i, jendela in enumerate(bagian):
            maju = i / len(bagian)
            if jenis == "menu":
                r.gerakkan(*((980, 480) if maju < .3 else (745, 478)), .16)
                g.pergi = maju > .8
            else:
                r.gerakkan(*arah[adegan])
            g.pandang = (jepit((r.tetikus[0] - X - KL * .47) / (L * .3), -1, 1), jepit((r.tetikus[1] - LANTAI + BADAN * .43) / (T * .4), -1, 1))
            buka_mulut(g, jendela)
            pose = g.langkah(1 / FPS)
            if PRATINJAU and i != int(len(bagian) * .7):
                r.n += 1
                continue
            kanvas.gambar(pose, isi)
            im = r.simpan(latar, isi, KL, KT, X, LANTAI - KT, lapisan=(lambda im: menu(im, maju)) if jenis == "menu" and .3 < maju < .8 else None)
            if (teks or jenis == "menu") and i == int(len(bagian) * .7):
                contoh.append(im)
    kanvas.tutup()


def bagian_chibi(r, rekaman):
    ukuran, kanvas, isi, lantai, badan = (CL, CT), None, bytearray(CL * CT * 4), LANTAI, KECIL
    g = chibi.GerakChibi((130, L - 130), KECIL / chibi.TINGGI, 880, random.Random(7))
    g.tetap, pijak, letak = True, PIJAK, [650., 345.]
    x, y, l, t, *_ = chibi.BAGIAN["bola"]
    lembar = Image.open(chibi.LEMBAR).convert("RGBA")
    gambar_bola = [lembar.crop((x, y + i * chibi.TINGGI_VERSI, x + l, y + i * chibi.TINGGI_VERSI + t)) for i in range(chibi.VERSI)]
    atap = lambda: [(1, letak[0] + 8, letak[0] + CATATAN[0] - 8, LANTAI - letak[1])]
    for adegan, tingkah, sedikit, raut, jepang, teks in NASKAH_CHIBI:
        if kanvas is None or adegan == "tutup" and badan == KECIL:
            if adegan == "tutup":               # kartu penutup: lebih besar, berdiri di tepi bawah
                kanvas.tutup()
                ukuran, badan, lantai, pijak = (640, 640), 400, T - 60, 4
                g.alas, g.z, g.atap = None, 0., ()
                isi, g.skala, g.x = bytearray(640 * 640 * 4), 400 / chibi.TINGGI, 960
                g.lantai = (0, L)
            kanvas = chibi.KanvasChibi(*ukuran, badan)
        audio = rekaman[jepang] if jepang else np.zeros(0, "f4")
        bagian, dasar = r.suara(audio, max(sedikit, len(audio) / LAJU + .45 if jepang else 0)), layar(adegan)
        if adegan != "tutup":
            g.perbarui_atap(atap())
        g.sampai, g.sibuk, g.mau_tidur, g.dielus = g.t + 99, bool(jepang), tingkah == "tidur", tingkah == "elus"
        if tingkah == "jatuh":
            g.jatuhkan(520)
            g.abaikan = 1
        elif tingkah == "naik":
            g.tetap = False
            g.naik(g.atap[0])
        elif tingkah in ("tepi", "duduk", "pamit"):
            if g.keadaan != (mau := "diam" if tingkah == "pamit" else tingkah):
                g.ganti(mau)
            g.sampai = g.t + 99
        elif tingkah == "dilempar":
            g.jatuhkan(g.z, 1500)
            g.abaikan = 1
        elif tingkah == "baca":
            g.ganti("tepi")
            g.kegiatan, g.barang, g.sampai = "buku", 0., g.t + 99
        elif tingkah in ("panggil", "jawab"):
            g.sampai = g.t + 99
            if tingkah == "panggil":
                dasar = ucapan_kamu(dasar, "Tsumii...")
        elif tingkah == "gantung":
            g.tetap = False
            g.gantung()
        elif tingkah == "intip":
            g.ganti("diam")
            g.z = g.dasar
            g.bersembunyi(("atas", 1, 0, g.dasar))
            g.tahap_sampai = g.t + 99
        elif tingkah == "keluar":
            g.tahap = "keluar"
        elif tingkah == "tarik":
            g.tetap = True
            g.ganti("tepi")
            g.kegiatan, g.sampai = None, g.t + 99
        elif tingkah == "tolak":
            g.pusing, g.gaya_elus, g.dielus, g.hati = -1., "tolak", True, -.8
            g.hentak = g.balik = g.t
        elif tingkah == "bola_ajak":
            g.hati, g.bola, g.tetap = 0., Bola(r.tetikus[0], 300, g.skala), False
        elif tingkah == "bola":
            g.bola.lempar(-900, 500)
        if adegan == "malam" and g.bola:
            g.bola, g.tetap = None, True
        g.ekspresi(raut, tingkah in ("diam", "menghentak", "jawab") and bool(jepang) or tingkah == "pamit" and bool(jepang))
        mulai = list(letak)
        for i, jendela in enumerate(bagian):
            maju, detik = i / len(bagian), i / FPS
            mx, my = r.tetikus
            if tingkah == "diangkat":
                if maju < .25:
                    r.gerakkan(g.x + 8, lantai - KECIL * .62, .3)
                else:
                    r.gerakkan(560 + 150 * math.sin(maju * 9), 210, .2)
                    g.seret(r.tetikus[0] - 8, lantai - KECIL * .62 - r.tetikus[1])
                    g.tarik = jepit(g.tarik * .8 + (r.tetikus[0] - mx) * .16, -8, 8)
            elif tingkah in ("intip", "ketahuan", "keluar"):
                if tingkah == "intip":
                    if maju > .3 and g.tahap == "sembunyi":
                        g.tahap, g.tahap_sampai = "intip", g.t + 99
                    r.gerakkan(*((330, 560) if maju < .75 else (g.x + 60, letak[1] - 60)), .07 if maju < .75 else .16)
                elif tingkah == "ketahuan" and maju > .55:
                    g.tahap, g.tahap_sampai, g.sibuk = "sembunyi", g.t + 99, False
                else:
                    r.gerakkan(g.x + 60, letak[1] - 60)
            elif tingkah == "bola_ajak":
                r.gerakkan(620, 330, .12)
                g.bola.pegang(r.tetikus[0] + 4, LANTAI - r.tetikus[1] - g.bola.jari)
            elif tingkah == "bola":
                r.gerakkan(980 if g.x < 640 else 300, 330)
                g.bola.langkah(1 / FPS, g.lantai[0] - RAIH * g.skala, g.lantai[1] + RAIH * g.skala, T)
            elif tingkah == "duduk" and adegan == "diari":
                r.gerakkan(330 + 190 * math.sin(detik * 1.7), 250 + 60 * detik)
            elif tingkah in ("elus", "tolak"):
                r.tetikus[0] += (g.x + 34 * math.sin(r.n * .32) - mx) * .45
                r.tetikus[1] += (lantai - KECIL * .8 - my) * .3
            elif tingkah in ("tarik", "sentak"):
                lama = list(letak)
                if tingkah == "tarik":              # memegang judul jendelanya, lalu menggesernya pelan
                    letak[0] = mulai[0] + 50 * jepit((detik - .5) / .6, 0, 1)
                    r.gerakkan(letak[0] + 330, letak[1] + 20, .25 if detik < .5 else 1)
                else:                               # lalu disentak
                    u = jepit(detik / .22, 0, 1)
                    letak[:] = mulai[0] + 170 * u, mulai[1] + 20 * u
                    r.tetikus[:] = letak[0] + 330, letak[1] + 20
                if letak != lama:
                    g.ikut(letak[0] - lama[0], lama[1] - letak[1], 1 / FPS)
                    g.perbarui_atap(atap())
                    g.abaikan = 1                   # jangan mendarat lagi di jendela yang masih bergerak
            else:
                r.gerakkan(*((620, 250) if tingkah not in ("dilempar", "pusing") else (700, 330)))
                g.tarik *= .85
            if tingkah == "naik" and g.keadaan == "diam":
                g.sampai, g.tetap = g.t + 99, True
            latar = np.asarray(dasar if adegan == "tutup" else catatan(dasar.copy(), *map(round, letak)))
            g.kursor, g.pandang = (r.tetikus[0], (0, jepit((r.tetikus[1] - lantai + KECIL * .5) / (T * .4), -1, 1))) if adegan != "tutup" else (620, (0, 0))
            buka_mulut(g, jendela)
            d = g.langkah(1 / FPS)
            dekor = "ngantuk" if g.mau_tidur else EKSPRESI[g.nama].get("dekor", "")
            kanvas.pasang_lapis(gambar_lapis(ukuran, badan, teks, jepang, dekor, None, (chibi.letak_kepala(g, badan) + pijak - 4, None)))
            d["pijak"] = pijak
            if PRATINJAU and i not in (cuplik := {int(len(bagian) * q) for q in (.3, .6, .9)}):
                r.n += 1
                continue
            kanvas.gambar(d, isi)
            im = r.simpan(latar, isi, *ukuran, int(g.x - ukuran[0] / 2), int(lantai - ukuran[1] - g.z + pijak - 4), adegan != "tutup",
                          (lambda im: tempel_bola(im, g.bola, gambar_bola, r.n)) if g.bola else None)
            if PRATINJAU or i == int(len(bagian) * .6):
                contoh.append(im)
    kanvas.tutup()


contoh = []
if __name__ == "__main__":
    ucapan, tujuan = asyncio.run(suara()), Path(sys.argv[1]) if sys.argv[1:] and not PRATINJAU else AKAR / "media/tsumii.mp4"
    r = Rekaman(tujuan if not PRATINJAU else AKAR / ".cache-suara/pratinjau.mp4")
    bagian_besar(r, ucapan)
    bagian_chibi(r, ucapan)
    if not PRATINJAU:
        r.tutup()
        print(f"{tujuan.stat().st_size / 1e6:.1f} MB")
    print(f"{r.n / FPS:.1f} detik")
    papan = Image.new("RGB", (320 * 6, 180 * math.ceil(len(contoh) / 6)))
    for i, im in enumerate(contoh):
        papan.paste(im.resize((320, 180)), (i % 6 * 320, i // 6 * 180))
    papan.save(Path(AKAR) / ".cache-suara/papan.png")
