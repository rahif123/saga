"""Lagu akustik Tsumii: lirik, melodi, dan petikan gitarnya orisinal, ditulis untuk proyek ini.

    pip install pyworld
    python -m alat.buat_lagu        # perlu mesin VOICEVOX dan AivisSpeech terpasang

VOICEVOX menyanyikan melodinya, lalu warna suaranya diganti dengan suara Kanon (AivisSpeech) memakai WORLD: tinggi nada dan
temponya dari nyanyian, bunyi vokalnya dari ucapan Kanon. Gitarnya senar tiruan Karplus-Strong. Hasilnya web/lagu/.
"""
import asyncio
import io
import json
import os
import sys
import wave
from pathlib import Path

import aiohttp
import av
import numpy as np
import pyworld as pw

from saga.mesin import Aivis, ikat_umur

KELUAR = Path(__file__).resolve().parent.parent / "web" / "lagu"
R, P, FPS = 24000, 5., 93.75
# VOICEVOX: 波音リツ (melodi) dan 四国めたん (suara). Jangan diganti sembarangan: aturan sebagian suara lain (misalnya もち子さん) melarang dipakai di karya audio.
MELODI, PENYANYI = 6000, 3002
KORD = {"C": "x32010", "G": "320003", "Am": "x02210", "Em": "022000", "F": "133211", "D": "xx0232", "Bm": "x24432", "D/F#": "2x0232"}
SENAR = (40, 45, 50, 55, 59, 64)

# Tiap baris: (lirik, subtitle, not). Not = suku/tinggi/ketukan; tanpa ketukan berarti setengah.
LAGU = {
    "Jendela Begadang": dict(tempo=78, birama=4, baris=2, kord="F G C C  C G Am Em F C F G  F G Em Am F G C C  F G C C", lirik=[
        ("窓の明かり、ひとつだけ。", "Tinggal satu jendela yang menyala", "マ/67 ド/67 ノ/69 ア/67 カ/64 リ/67/1.5 ヒ/67 ト/67 ツ/71 ダ/69/1 ケ/67/1.5"),
        ("君はまだ、起きてるの。", "Kamu belum tidur juga, ya?", "キ/69 ミ/69 ワ/72 マ/71 ダ/69/2 オ/67 キ/67 テ/69 ル/67/1 ノ/64/1.5"),
        ("知らないふり、してるけど。", "Aku pura-pura nggak tahu, sih", "シ/69 ラ/69 ナ/72 イ/72 フ/74 リ/72/1.5 シ/72 テ/72 ル/74 ケ/72/1 ド/67/1.5"),
        ("本当はね、見ているよ。", "Sebenarnya... aku lihat, kok", "ホ/69 ン/69 ト/72 ワ/71 ネ/72/2 ミ/71 テ/71 イ/72 ル/74/1 ヨ/74/1.5"),
        ("おやすみって、言えないまま。", "Belum sempat bilang selamat tidur", "オ/76 ヤ/76 ス/77 ミ/76 テ/72/2 イ/74 エ/74 ナ/76 イ/74 マ/71 マ/74/1.5"),
        ("夜がまた、明けていく。", "Malamnya keburu berganti pagi", "ヨ/76 ル/76 ガ/79 マ/76 タ/74/2 ア/72 ケ/72 テ/76 イ/74/1 ク/72/1.5"),
        ("別にいいの、となりにいる。", "Nggak apa-apa, aku tetap di sini", "ベ/72 ツ/72 ニ/74 イ/76 イ/77 ノ/76/1.5 ト/74 ナ/74 リ/76 ニ/74 イ/71 ル/74/1.5"),
        ("それだけの、歌だから。", "Lagu ini memang cuma soal itu", "ソ/72 レ/72 ダ/74 ケ/76 ノ/74/2 ウ/71 タ/71 ダ/74 カ/72/1 ラ/72/2")]),
    "Pulang Memutar": dict(tempo=92, birama=3, baris=2, kord="C D G G  G D/F# Em Bm C G Am D  C D Bm Em C D G G  C D G G", lirik=[
        ("放課後の、風が吹く。", "Angin sepulang sekolah berembus", "ホ/67 オ/67 カ/69 ゴ/71 ノ/74/1 カ/74 ゼ/71 ガ/69 フ/69 ク/69/1"),
        ("帰り道、少しだけ。", "Di jalan pulang, sebentar saja", "カ/71 エ/71 リ/74 ミ/71 チ/67/1 ス/66 コ/66 シ/69 ダ/71 ケ/66/1"),
        ("遠回り、してもいい。", "memutar jalan juga boleh", "ト/72 オ/72 マ/71 ワ/69 リ/67/1 シ/67 テ/67 モ/69 イ/71 イ/71/1"),
        ("今日だけは、許すから。", "Hari ini aja kuizinkan", "キョ/69 オ/69 ダ/71 ケ/72 ワ/72/1 ユ/74 ル/74 ス/76 カ/74 ラ/69/1"),
        ("ららららら、ららららら。", "La la la, la la la", "ラ/79/1 ラ/76 ラ/72 ラ/76/1 ラ/74/1 ラ/69 ラ/72 ラ/74/1"),
        ("夕焼けが、きれいだね。", "Senjanya cantik, ya", "ユ/74 ウ/74 ヤ/78 ケ/76 ガ/74/1 キ/71 レ/71 イ/74 ダ/71 ネ/71/1"),
        ("言わないで、おくけれど。", "Nggak akan kubilang, tapi...", "イ/76 ワ/76 ナ/74 イ/72 デ/76/1 オ/74 ク/74 ケ/76 レ/78 ド/74/1"),
        ("楽しいの、少しだけ。", "aku senang. Sedikit aja, kok", "タ/74 ノ/74 シ/76 イ/74 ノ/71/1 ス/69 コ/69 シ/71 ダ/69 ケ/67/1.5")]),
    "Ramen Jam Dua": dict(tempo=100, birama=4, baris=2, kord="C Am F G  C Am F G Em Am F G  C Am F G Em Am F C  F G C C", lirik=[
        ("夜中の二時に。", "Jam dua pagi...", "ヨ/64 ナ/67 カ/69 ノ/67/1 ニ/69 ジ/72 ニ/69/1.5"),
        ("ラーメン食べたい。", "aku pengen makan ramen", "ラ/72 ア/72 メ/74 ン/72/1 タ/69 ベ/67 タ/69/1 イ/67/1.5"),
        ("だめ、だめ、太るよ。", "Jangan, jangan, nanti gendut", "ダ/76 メ/74/1 ダ/76 メ/74/1 フ/72 ト/69 ル/72 ヨ/74/1.5"),
        ("でも、一口だけ。", "Tapi... sesuap aja, deh", "デ/72 モ/69/1.5 ヒ/67 ト/67 ク/69 チ/72 ダ/69/1 ケ/71/1.5"),
        ("お湯を沸かして。", "Rebus airnya dulu", "オ/64 ユ/67 オ/69 ワ/67/1 カ/69 シ/72 テ/69/1.5"),
        ("三分待って。", "Tunggu tiga menit", "サ/72 ン/72 プ/74 ン/72/1 マ/69/1 テ/71/1.5"),
        ("卵も乗せよう。", "Pakai telur juga, yuk", "タ/76 マ/74 ゴ/71 モ/74/1 ノ/72 セ/74 ヨ/72 オ/69/1.5"),
        ("私の分もね。", "Punyaku juga, ya", "ワ/72 タ/72 シ/74 ノ/72/1 ブ/71 ン/71 モ/74 ネ/72/2")]),
}


def baca(isi):
    with wave.open(io.BytesIO(isi)) as w:
        x, laju = np.frombuffer(w.readframes(-1), "<i2").reshape(-1, w.getnchannels())[:, 0] / 32768., w.getframerate()
    return x if laju == R else np.interp(np.arange(int(len(x) * R / laju)) * laju / R, np.arange(len(x)), x)


# --- suara
def urai(x):
    f, t = pw.harvest(x, R, f0_floor=120, f0_ceil=1100, frame_period=P)
    f = pw.stonemask(x, f, t, R)
    return f, pw.cheaptrick(x, f, t, R, f0_floor=71.), pw.d4c(x, f, t, R)


def kepstrum(sp):
    frek, m = np.linspace(0, R / 2, sp.shape[1]), np.linspace(0, 2595 * np.log10(1 + 8000 / 700), 34)
    hz = 700 * (10 ** (m / 2595) - 1)
    saringan = np.array([np.interp(frek, hz[i:i + 3], [0, 1, 0], 0, 0) for i in range(32)])
    c = np.log(sp @ saringan.T + 1e-9) @ np.cos(np.pi * np.outer(np.arange(14), np.arange(32) + .5) / 32).T
    c[:, 0] *= .6
    return (c - c.mean(0)) / c.std(0)


def jajarkan(a, b):
    """Untuk tiap bingkai nyanyian a, bingkai ucapan b yang bunyinya sama (dynamic time warping)."""
    d = np.sqrt(((a[:, None] - b[None]) ** 2).sum(-1))
    n, m = d.shape
    total, asal = np.full((n, m), 1e18), np.zeros((n, m), "i1")
    total[0, :3] = d[0, :3]
    for i in range(1, n):
        c = np.stack([total[i - 1], np.r_[1e18, total[i - 1, :-1]], np.r_[1e18, 1e18, total[i - 1, :-2]] + 1])
        asal[i], total[i] = c.argmin(0), c.min(0) + d[i]
    p = np.zeros(n, int)
    p[-1] = m - 1 - np.argmin(total[-1, ::-1][:4])
    for i in range(n - 1, 0, -1):
        p[i - 1] = p[i] - asal[i, p[i]]
    return p


def ganti_suara(nyanyi, ucapan):
    """Nyanyian dengan warna suara dari ucapan. Konsonan tak bersuara dibiarkan dari nyanyian supaya liriknya jelas."""
    keras = np.flatnonzero(np.abs(ucapan) > .01)
    ucapan = ucapan[max(0, keras[0] - 600):keras[-1] + 1200]
    ucapan = ucapan * np.sqrt((nyanyi ** 2).mean() / (ucapan ** 2).mean())
    f, sa, aa = urai(nyanyi)
    _, sb, ab = urai(ucapan)
    daya = sa.sum(1)
    isi = np.flatnonzero(daya > daya.max() * 1e-5)
    s, t = isi[0], isi[-1] + 1
    p = np.convolve(np.pad(jajarkan(kepstrum(sa[s:t]), kepstrum(sb)), 4, "edge"), np.hanning(11)[1:-1] / np.hanning(11).sum(), "valid")
    p = p.clip(0, len(sb) - 1)
    lo = p.astype(int)
    hi, w = np.minimum(lo + 1, len(sb) - 1), (p - lo)[:, None]
    log = lambda x: np.log(x + 1e-12)
    baru, desis = log(sa), aa.copy()
    kanon = log(sb[lo]) * (1 - w) + log(sb[hi]) * w
    kanon += (log(sa[s:t]).mean(1) - kanon.mean(1))[:, None]
    vokal = np.convolve((f > 0).astype(float), np.ones(7) / 7, "same")[s:t, None]
    baru[s:t] = log(sa[s:t]) * (1 - .7 * vokal) + kanon * .7 * vokal
    desis[s:t] = np.minimum(aa[s:t], ab[lo] * .5 + aa[s:t] * .5)
    sp = np.exp(baru)
    imbang = np.sqrt((sa.sum(1) + 1e-12) / (sp.sum(1) + 1e-12))
    sp *= (np.convolve(imbang, np.ones(5) / 5, "same") ** 2)[:, None]       # keras-lembutnya mengikuti nyanyian
    return pw.synthesize(f, np.ascontiguousarray(sp), np.ascontiguousarray(desis.clip(1e-4, 1)), R, P)


# --- gitar
def senar(nada, detik, keras, acak):
    """Karplus-Strong: derau pendek yang berputar dan melembut di sepanjang senar."""
    frek = 440 * 2 ** ((nada - 69) / 12)
    n = int(R / frek)
    putar = acak.uniform(-1, 1, n)
    for _ in range(4 if keras < .8 else 3):             # petikan jari, bukan pick
        putar = (putar + np.roll(putar, 1)) / 2
    k = int(n * .18)
    putar = putar - np.roll(putar, k)                   # letak jari memetik
    putar *= keras / max(1e-6, np.abs(putar).max())
    redam, hasil = .5 ** (1 / (frek * (2.4 - nada * .02))), []
    for _ in range(int(detik * R / n) + 1):
        hasil.append(putar)
        putar = redam * (.5 * putar + .5 * np.roll(putar, 1))
    x = np.concatenate(hasil)
    x = np.interp(np.arange(int(detik * R)) * frek * (n + .5) / R, np.arange(len(x)), x)
    x[-600:] *= np.linspace(1, 0, 600)
    return x


def gitar(kord, birama, ketuk, acak):
    hasil = np.zeros(int((len(kord) * birama * ketuk + 5) * R))
    pola = (0, 3, 4, 3, 5, 3, 4, 3) if birama == 4 else (0, 3, 4, 5, 4, 3)
    for b, nama in enumerate(kord):
        bunyi = [SENAR[i] + int(c) if c != "x" else None for i, c in enumerate(KORD[nama])]
        dasar = next(i for i, x in enumerate(bunyi) if x is not None)
        akhir = b == len(kord) - 1
        petik = [(i * .06, s) for i, s in enumerate(range(dasar, 6))] if akhir else [(i / 2, dasar if s == 0 else s) for i, s in enumerate(pola)]
        if birama == 4 and not akhir:
            petik.append((2, min(dasar + 1 + (nama in ("G", "Em", "F")), 3)))
        for saat, s in petik:
            if bunyi[s] is None:
                continue
            t = (b * birama + saat) * ketuk + abs(acak.normal(0, .006))
            keras = (.95 if saat == 0 else .6) * acak.uniform(.85, 1.05)
            x = senar(bunyi[s], 4.5 if akhir else min(2.6, (birama - saat) * ketuk + .25), keras, acak)
            i = int(t * R)
            hasil[i:i + len(x)] += x[:len(hasil) - i]
    spektrum, f = np.fft.rfft(hasil), np.fft.rfftfreq(len(hasil), 1 / R)        # badan kayu: gaung rendah, ujung lembut
    badan = 1 + 1.1 * np.exp(-((f - 110) / 35) ** 2) + .8 * np.exp(-((f - 215) / 60) ** 2)
    return np.fft.irfft(spektrum * badan / np.sqrt(1 + (f / 4200) ** 4) * (f / np.sqrt(f ** 2 + 70 ** 2)), len(hasil))


def ruang(x, acak, kadar, detik=1.1):
    n = int(detik * R)
    ir = acak.normal(0, 1, n) * np.exp(-np.arange(n) / (R * detik / 6))
    ir = np.convolve(ir, np.ones(6) / 6, "same")
    ir /= np.sqrt((ir ** 2).sum())
    m = len(x) + n
    return x + kadar * np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:len(x)]


def tulis_mp3(berkas, x):
    with av.open(str(berkas), "w") as w:
        a = w.add_stream("libmp3lame", rate=R, layout="mono")
        a.bit_rate = 80000
        for i in range(0, len(x), 1152):
            f = av.AudioFrame.from_ndarray((x[None, i:i + 1152].clip(-1, 1) * 32767).astype("<i2"), format="s16p", layout="mono")
            f.sample_rate, f.pts = R, i
            w.mux(a.encode(f))
        w.mux(a.encode(None))


def susun(nama, isi, suara):
    acak, ketuk = np.random.default_rng(len(nama)), 60 / isi["tempo"]
    kord = isi["kord"].split()
    musik = gitar(kord, isi["birama"], ketuk, acak)
    vokal, waktu = np.zeros_like(musik), []
    awal = 4 * isi["birama"] * ketuk                    # empat birama pembuka
    for i, ((jepang, indonesia, _), (nyanyi, ucapan)) in enumerate(zip(isi["lirik"], suara)):
        t = awal + i * isi["baris"] * isi["birama"] * ketuk
        x = ganti_suara(nyanyi, ucapan)
        j = int((t - 12 / FPS) * R)
        vokal[j:j + len(x)] += x[:len(vokal) - j]
        waktu.append([round(t, 2), jepang.rstrip("。"), indonesia])
    rms = lambda x: np.sqrt((x[np.abs(x) > .01 * np.abs(x).max()] ** 2).mean())
    campur = ruang(vokal / rms(vokal), acak, .2) + .4 * ruang(musik / rms(musik), acak, .15)
    akhir = awal + len(isi["lirik"]) * isi["baris"] * isi["birama"] * ketuk
    campur = np.tanh(campur / np.percentile(np.abs(campur), 99.8) * .85)
    campur[-R:] *= np.linspace(1, 0, R)
    berkas = nama.lower().replace(" ", "-") + ".mp3"
    tulis_mp3(KELUAR / berkas, campur)
    return {"judul": nama, "berkas": berkas, "lirik": waktu, "selesai": round(akhir, 2)}, vokal


async def rekam(isi, sesi, aivis):
    async def minta(jalur, data):
        async with sesi.post(jalur, json=data) as r:
            if r.status != 200:
                raise RuntimeError(await r.text())
            return await r.read()

    hasil = []
    for jepang, _, not_ in isi["lirik"]:
        nada, sisa = [{"key": None, "frame_length": 12, "lyric": ""}], 0.
        for suku, kunci, *k in (x.split("/") for x in not_.split()):
            pas = float(k[0] if k else .5) * 60 / isi["tempo"] * FPS + sisa
            nada.append({"key": int(kunci), "frame_length": round(pas), "lyric": suku})
            sisa = pas - round(pas)                     # pembulatan tidak boleh menumpuk jadi meleset dari gitar
        nada.append({"key": None, "frame_length": 30, "lyric": ""})
        q = json.loads(await minta(f"/sing_frame_audio_query?speaker={MELODI}", {"notes": nada}))
        q["outputSamplingRate"] = R
        nyanyi = baca(await minta(f"/frame_synthesis?speaker={PENYANYI}", q))
        q = json.loads(await aivis._minta("POST", "/audio_query", 20, params={"text": jepang, "speaker": aivis.gaya}))
        q.update(speedScale=.8, outputStereo=False)     # diucapkan pelan supaya tiap bunyinya utuh
        hasil.append((nyanyi, baca(await aivis._minta("POST", "/synthesis", 20, params={"speaker": aivis.gaya}, json=q))))
    return hasil


async def main():
    from concurrent.futures import ProcessPoolExecutor
    exe = next((Path(os.environ["LOCALAPPDATA"]) / "voicevox-engine").rglob("run.exe"))
    mesin = await asyncio.create_subprocess_exec(str(exe), "--host", "127.0.0.1", "--port", "50121", cwd=exe.parent,
                                                 stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL, creationflags=0x08000000)
    job, aivis = ikat_umur(mesin.pid), Aivis("花音")        # noqa: F841  (job menjaga mesin ikut mati)
    KELUAR.mkdir(exist_ok=True)
    async with aiohttp.ClientSession("http://127.0.0.1:50121") as sesi:
        if not await aivis.nyalakan():
            sys.exit("AivisSpeech atau suara 花音 belum terpasang")
        for _ in range(100):
            try:
                await (await sesi.get("/version")).read()
                break
            except aiohttp.ClientError:
                await asyncio.sleep(.5)
        suara = {n: await rekam(i, sesi, aivis) for n, i in LAGU.items()}
    await aivis.tutup()
    with ProcessPoolExecutor(3) as kolam:
        jadi = list(kolam.map(susun, LAGU, LAGU.values(), suara.values()))
    (KELUAR / "lagu.json").write_text(json.dumps([d for d, _ in jadi], ensure_ascii=False, indent=1), "utf-8")
    if "--vokal" in sys.argv:                           # vokal tanpa gitar, untuk diperiksa
        np.savez(sys.argv[sys.argv.index("--vokal") + 1], **{d["judul"]: v for d, v in jadi})


if __name__ == "__main__":
    asyncio.run(main())
