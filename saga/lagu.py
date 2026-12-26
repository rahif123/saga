"""Lagu yang bisa dinyanyikan Tsumii.

Bawaannya lagu akustik orisinal di web/lagu (dibuat alat/buat_lagu.py). Kalau folder lagu-pribadi berisi berkas audio,
yang diputar hanya isi folder itu. Folder itu tidak ikut ke Git, jadi lagu milik orang lain tetap di laptopmu.
"""
import io
import json
import random
import re
import wave
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
PRIBADI, BAWAAN = AKAR / "lagu-pribadi", AKAR / "web" / "lagu"
AUDIO = {".mp3", ".m4a", ".wav", ".flac", ".ogg", ".opus", ".webm", ".aac"}
LAJU = 24000
KERAS, LIRIH = .15, .04     # lirih dipakai selagi mik menyala: musik yang keras menenggelamkan suaramu saat menyela


def _lirik(berkas):
    """Lirik berjalan untuk lagu pribadi, dari berkas .json bernama sama: {"lirik": [[detik, Jepang, Indonesia]], "selesai": detik}."""
    try:
        d = json.loads(berkas.with_suffix(".json").read_text("utf-8"))
        return {"lirik": [[float(t), str(a), str(b)] for t, a, b in d["lirik"]], "selesai": float(d["selesai"])}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def daftar():
    """[{"judul", "berkas", "lirik"?, "selesai"?}]"""
    if PRIBADI.is_dir():
        milik = [{"judul": " ".join(re.sub(r"\[[^\]]*\]|\([^)]*\)|_", " ", f.stem).split()) or f.stem, "berkas": f, **_lirik(f)}
                 for f in sorted(PRIBADI.rglob("*")) if f.suffix.lower() in AUDIO]
        if milik:
            return milik
    try:
        return [{**d, "berkas": BAWAAN / d["berkas"]} for d in json.loads((BAWAAN / "lagu.json").read_text("utf-8"))]
    except (OSError, ValueError):
        return []


def pilih(ada, sudah=(), cari=""):
    """Lagu yang judulnya diminta; kalau tidak ada, yang paling lama tidak dinyanyikan. `sudah`: yang terbaru di depan."""
    if not ada:
        return None
    kata = set(re.findall(r"\w{3,}", cari.lower()))
    cocok = max(ada, key=lambda d: len(kata & set(re.findall(r"\w{3,}", d["judul"].lower()))))
    if kata & set(re.findall(r"\w{3,}", cocok["judul"].lower())):
        return cocok
    baru = [d for d in ada if d["judul"] not in sudah]
    return random.choice(baru) if baru else max(ada, key=lambda d: list(sudah).index(d["judul"]))


def siapkan(lagu, paling_lama=90, keras=KERAS):
    """(audio WAV, lamanya dalam detik). Lagu yang panjang dipudarkan di paling_lama detik."""
    import av
    import numpy as np
    potong, n = [], 0
    with av.open(str(lagu["berkas"])) as w:
        ubah = av.AudioResampler("s16", "mono", LAJU)
        for f in w.decode(audio=0):
            for g in ubah.resample(f):
                potong.append(g.to_ndarray()[0])
                n += len(potong[-1])
            if n >= paling_lama * LAJU:
                break
    x = np.concatenate(potong)[:int(paling_lama * LAJU)].astype("f4")
    if n >= paling_lama * LAJU:
        x[-3 * LAJU:] *= np.linspace(1, 0, len(x[-3 * LAJU:]))
    x *= min(4., keras / max(1e-6, float(np.sqrt((x ** 2).mean())) / 32768))      # semua lagu sama kerasnya
    isi = io.BytesIO()
    with wave.open(isi, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(LAJU)
        w.writeframes(x.clip(-32767, 32767).astype("<i2").tobytes())
    return isi.getvalue(), len(x) / LAJU
