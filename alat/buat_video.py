"""Membuat media/tsumii.mp4: badan, gerak, dan balon asli Tsumii di atas layar pura-pura.

Layar dan dialognya ditulis tangan; layar pengguna tidak direkam. Suaranya AivisSpeech 花音.
Jalankan: .venv\\Scripts\\python -m alat.buat_video
"""
import asyncio
import math
import random
from pathlib import Path

import av
import miniaudio
import numpy as np
from PIL import Image, ImageDraw

from saga.mesin import Aivis
from saga.pojok import AKAR, BIDANG, EKSPRESI, LAJU, Gerak, Kanvas, _bungkus, _huruf, gambar_lapis, jepit

L, T, FPS = 1280, 720, 30
BADAN = 390
KL, KT = int(BADAN * BIDANG[2] / BIDANG[3]), int(BADAN * 1.3)
X = L - KL + 26

# (adegan, "kamu", ucapan) | (adegan, ekspresi, Jepang, subtitle) | (adegan, "catat", teks) | (adegan, "jeda", detik)
NASKAH = [
    ("kode", "jeda", 2.6),
    ("video", "jeda", 1.6),
    ("video", "kesal", "はあ？また動画？コードはどうしたのよ。", "Hah? Nonton video lagi? Kodemu gimana?"),
    ("video", "malu", "べ、別に心配してるわけじゃないから。", "B-bukannya aku khawatir, ya."),
    ("galat", "jeda", 1.0),
    ("galat", "kamu", "Tsumii, lihat layarku deh. Ini kenapa error?"),
    ("galat", "netral", "ゼロで割ってるじゃない、これ。", "Kamu membagi dengan nol, tuh."),
    ("galat", "senyum", "空のリストかどうか、先に確認しなさい。", "Cek dulu listnya kosong atau nggak."),
    ("beres", "kamu", "Makasih! Oh iya, ingetin aku makan jam 7 malam."),
    ("beres", "malu", "はいはい、七時ね。", "Iya, iya. Jam tujuh, kan."),
    ("beres", "catat", "Pengingat: makan malam, pukul 19.00"),
    ("malam", "jeda", .9),
    ("malam", "kesal", "七時よ！ご飯、食べなさい！", "Udah jam tujuh! Makan, sana!"),
    ("malam", "jeda", .5),
    ("tutup", "senyum", "ま、また明日ね。", "S-sampai besok, ya."),
    ("tutup", "jeda", 1.6),
]
JAM = {"kode": "16.02", "video": "16.10", "galat": "16.31", "beres": "16.33", "malam": "19.00", "tutup": "19.00"}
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
        for i, k in enumerate(("Python, OpenGL, Whisper lokal, Claude", "Suara: AivisSpeech 花音", "Ilustrasi: dibuat dengan ChatGPT", "Layar dan dialog di video ini ditulis untuk demo")):
            d.text((94, 420 + i * 32), k, "#a9a6bd", _huruf(19, "YuGothM.ttc", "meiryo.ttc"))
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
        for i, k in enumerate(BERES if adegan in ("beres", "malam") else KODE):
            d.text((80, 108 + i * 32), f"{i + 1:>2}", "#666b88", mono)
            d.text((128, 108 + i * 32), k, "#e5e7f2", mono)
        d.line((50, 400, 1010, 400), fill="#3b3f58", width=2)
        d.text((74, 412), "Terminal", "#9aa0c0", biasa)
        if adegan == "galat":
            for i, k in enumerate(("Traceback (most recent call last):", '  File "nilai.py", line 5, in <module>', '  File "nilai.py", line 2, in rata_rata', "ZeroDivisionError: division by zero")):
                d.text((74, 448 + i * 30), k, "#ff8d8d" if i == 3 else "#c9cce0", mono)
        elif adegan in ("beres", "malam"):
            d.text((74, 448), "0", "#b7e3a1", mono)
    d.rectangle((0, T - 46, L, T), fill="#1d2733")
    d.text((L - 20, T - 36), JAM[adegan], "#ffffff", biasa, "ra")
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
    for b in NASKAH:
        if len(b) == 4:
            wav = await mesin.ucapkan(b[2], b[1])
            hasil[b[2]] = np.array(miniaudio.decode(wav, output_format=miniaudio.SampleFormat.SIGNED16, nchannels=1, sample_rate=LAJU).samples, "f4") / 32768
    await mesin.tutup()
    return hasil


def utama():
    rekaman = asyncio.run(suara())
    tujuan = AKAR / "media/tsumii.mp4"
    wadah = av.open(str(tujuan), "w", options={"movflags": "faststart"})
    gambar = wadah.add_stream("libx264", rate=FPS)
    gambar.width, gambar.height, gambar.pix_fmt = L, T, "yuv420p"
    gambar.options = {"crf": "21", "preset": "veryfast"}
    bunyi = wadah.add_stream("aac", rate=LAJU, layout="mono")
    kanvas, isi = Kanvas(KL, KT, BADAN), bytearray(KL * KT * 4)
    g = Gerak(random.Random(4))
    g.berikut = 1e9
    potongan, tetikus, n = [], [640., 400.], 0
    arah = {"kode": (420, 230), "video": (400, 280), "galat": (330, 540), "beres": (380, 200), "malam": (380, 200), "tutup": (500, 330)}
    for b in NASKAH:
        adegan, jenis = b[0], b[1]
        dasar = layar(adegan)
        audio = rekaman[b[2]] if len(b) == 4 else np.zeros(0, "f4")
        lama = b[2] if jenis == "jeda" else 2.7 if jenis == "kamu" else 1.9 if jenis == "catat" else len(audio) / LAJU + .4
        teks, asli = (b[3], b[2]) if len(b) == 4 else (b[2], "") if jenis == "catat" else ("", "")
        if jenis == "kamu":
            dasar = ucapan_kamu(dasar, b[2])
            g.lakukan("miring")
        if len(b) == 4:
            g.ekspresi(jenis, True)
        elif jenis != "catat":
            g.ekspresi("netral")
        g.sibuk = bool(teks)
        kanvas.pasang_lapis(gambar_lapis((KL, KT), BADAN, teks, asli, EKSPRESI[g.nama].get("dekor", ""), (0, L - X)))
        latar = np.asarray(dasar, "f4")
        bingkai = round(lama * FPS)
        diam = np.zeros(bingkai * LAJU // FPS, "f4")
        diam[:len(audio)] = audio[:len(diam)]
        potongan.append(diam)
        for i in range(bingkai):
            for s in (0, 1):
                tetikus[s] += (arah[adegan][s] + 14 * math.sin(n * .05 + s) - tetikus[s]) * .07
            g.pandang = (jepit((tetikus[0] - X - KL * .47) / (L * .3), -1, 1), jepit((tetikus[1] - T + 46 + BADAN * .43) / (T * .4), -1, 1))
            jendela = diam[i * LAJU // FPS:(i + 1) * LAJU // FPS]
            tuju = jepit((float(np.sqrt((jendela ** 2).mean())) - .012) * 5.5, 0, 1)
            g.mulut += (tuju - g.mulut) * (.6 if tuju > g.mulut else .35)
            kanvas.gambar(g.langkah(1 / FPS), isi)
            badan = np.frombuffer(isi, "u1").reshape(KT, KL, 4)[::-1].astype("f4")
            hasil = latar.copy()
            y = T - 46 - KT if adegan != "tutup" else T - KT
            lebar = min(KL, L - X)
            daerah = hasil[y:y + KT, X:X + lebar]
            daerah *= 1 - badan[:, :lebar, 3:] / 255
            daerah += badan[:, :lebar, 2::-1]
            im = Image.fromarray(hasil.clip(0, 255).astype("u1"))
            if adegan != "tutup":
                mx, my = tetikus
                ImageDraw.Draw(im).polygon([(mx, my), (mx, my + 22), (mx + 6, my + 17), (mx + 15, my + 16)], fill="#ffffff", outline="#111111")
            wadah.mux(gambar.encode(av.VideoFrame.from_image(im)))
            if n == 0 or (teks and i == bingkai // 2):
                contoh.append(im)
            n += 1
    wadah.mux(gambar.encode())
    semua = (np.concatenate(potongan) * 32000).clip(-32767, 32767).astype("<i2")
    f = av.AudioFrame.from_ndarray(semua[None], format="s16", layout="mono")
    f.sample_rate = LAJU
    wadah.mux(bunyi.encode(f))
    wadah.mux(bunyi.encode())
    wadah.close()
    print(f"{tujuan.name}: {n / FPS:.1f} detik, {tujuan.stat().st_size / 1e6:.1f} MB")


contoh = []
if __name__ == "__main__":
    utama()
    papan = Image.new("RGB", (640 * 3, 360 * 3))
    for i, im in enumerate(contoh[:9]):
        papan.paste(im.resize((640, 360)), (i % 3 * 640, i // 3 * 360))
    papan.save(Path(AKAR) / ".cache-suara/papan.png")
