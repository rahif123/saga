"""Lagu akustik Tsumii: lirik, melodi, dan petikan gitarnya orisinal, ditulis untuk proyek ini.

    python -m alat.buat_lagu --mentah FOLDER    # VOICEVOX menyanyi, AivisSpeech merekam contoh suara Kanon
    # di folder Seed-VC (https://github.com/Plachtaa/seed-vc), untuk tiap lagu:
    python inference.py --source FOLDER/LAGU.wav --target FOLDER/kanon.wav --output FOLDER/jadi --f0-condition True --diffusion-steps 40
    python -m alat.buat_lagu --suara FOLDER/jadi    # dicampur dengan gitar, hasilnya web/lagu/

Seed-VC mengganti suara penyanyinya menjadi suara Kanon, dengan nada dan tempo yang sama. Gitarnya senar tiruan Karplus-Strong.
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
import miniaudio
import numpy as np

from saga.mesin import Aivis, ikat_umur

KELUAR = Path(__file__).resolve().parent.parent / "web" / "lagu"
R, FPS = 24000, 93.75
# VOICEVOX: 波音リツ (melodi) dan 四国めたん (suara). Jangan diganti sembarangan: aturan sebagian suara lain (misalnya もち子さん) melarang dipakai di karya audio.
MELODI, PENYANYI = 6000, 3002
CONTOH = (("おはよう。今日はいい天気ね、少しだけ外を歩かない？", "senyum"), ("別にあなたのためじゃないけど、温かいお茶を入れてあげたわ。", "netral"), ("ねえ、昨日の夜はちゃんと眠れたの？", "khawatir"))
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


def susunan(isi):
    """(detik per ketuk, detik mulai tiap baris, detik nyanyiannya berakhir)."""
    ketuk = 60 / isi["tempo"]
    baris = [(4 + i * isi["baris"]) * isi["birama"] * ketuk for i in range(len(isi["lirik"]) + 1)]     # empat birama pembuka
    return ketuk, baris[:-1], baris[-1]


def campur(nama, isi, vokal):
    """vokal dimulai setengah detik sebelum baris pertama."""
    acak, (ketuk, mulai, akhir) = np.random.default_rng(len(nama)), susunan(isi)
    musik = gitar(isi["kord"].split(), isi["birama"], ketuk, acak)
    jalur, i = np.zeros_like(musik), int((mulai[0] - .5) * R)
    jalur[i:i + len(vokal)] = vokal[:len(jalur) - i]
    rms = lambda x: np.sqrt((x[np.abs(x) > .01 * np.abs(x).max()] ** 2).mean())
    jadi = ruang(jalur / rms(jalur), acak, .2) + .4 * ruang(musik / rms(musik), acak, .15)
    jadi = np.tanh(jadi / np.percentile(np.abs(jadi), 99.8) * .85)
    jadi[-R:] *= np.linspace(1, 0, R)
    berkas = nama.lower().replace(" ", "-") + ".mp3"
    tulis_mp3(KELUAR / berkas, jadi)
    return {"judul": nama, "berkas": berkas, "lirik": [[round(t, 2), jepang.rstrip("。"), indonesia] for t, (jepang, indonesia, _) in zip(mulai, isi["lirik"])],
            "selesai": round(akhir, 2)}


async def rekam(isi, sesi):
    """Tiap baris dinyanyikan VOICEVOX; 12 bingkai pertamanya hening."""
    async def minta(jalur, data):
        async with sesi.post(jalur, json=data) as r:
            if r.status != 200:
                raise RuntimeError(await r.text())
            return await r.read()

    hasil = []
    for _, _, not_ in isi["lirik"]:
        nada, sisa = [{"key": None, "frame_length": 12, "lyric": ""}], 0.
        for suku, kunci, *k in (x.split("/") for x in not_.split()):
            pas = float(k[0] if k else .5) * 60 / isi["tempo"] * FPS + sisa
            nada.append({"key": int(kunci), "frame_length": round(pas), "lyric": suku})
            sisa = pas - round(pas)                     # pembulatan tidak boleh menumpuk jadi meleset dari gitar
        nada.append({"key": None, "frame_length": 30, "lyric": ""})
        q = json.loads(await minta(f"/sing_frame_audio_query?speaker={MELODI}", {"notes": nada}))
        q["outputSamplingRate"] = R
        hasil.append(baca(await minta(f"/frame_synthesis?speaker={PENYANYI}", q)))
    return hasil


def tulis_wav(berkas, x):
    with wave.open(str(berkas), "wb") as w:
        w.setparams((1, 2, R, 0, "NONE", ""))
        w.writeframes((x / np.abs(x).max() * .8 * 32767).astype("<i2").tobytes())


async def mentah(folder):
    folder.mkdir(parents=True, exist_ok=True)
    exe = next((Path(os.environ["LOCALAPPDATA"]) / "voicevox-engine").rglob("run.exe"))
    mesin = await asyncio.create_subprocess_exec(str(exe), "--host", "127.0.0.1", "--port", "50121", cwd=exe.parent,
                                                 stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL, creationflags=0x08000000)
    job = ikat_umur(mesin.pid)                          # noqa: F841  (menjaga mesin ikut mati)
    async with aiohttp.ClientSession("http://127.0.0.1:50121") as sesi:
        for _ in range(100):
            try:
                await (await sesi.get("/version")).read()
                break
            except aiohttp.ClientError:
                await asyncio.sleep(.5)
        for nama, isi in LAGU.items():
            _, mulai, akhir = susunan(isi)
            jalur = np.zeros(int((akhir - mulai[0] + 3.5) * R))
            for t, x in zip(mulai, await rekam(isi, sesi)):
                i = int((t - mulai[0] + .5 - 12 / FPS) * R)
                jalur[i:i + len(x)] += x[:len(jalur) - i]
            tulis_wav(folder / (nama.lower().replace(" ", "-") + ".wav"), jalur)
    mesin.terminate()                                   # kedua mesin tidak muat bersamaan di kartu grafis kecil
    await mesin.wait()
    aivis = Aivis("花音", alamat="http://127.0.0.1:10112")      # bukan pintu milik Tsumii, supaya suaranya tidak terganggu
    if not await aivis.nyalakan():
        sys.exit("AivisSpeech atau suara 花音 belum terpasang")
    contoh = [np.r_[baca(await aivis.ucapkan(teks, raut)), np.zeros(R // 4)] for teks, raut in CONTOH]
    await aivis.tutup()
    tulis_wav(folder / "kanon.wav", np.concatenate(contoh))


def main():
    perintah, folder = (sys.argv[1:] + ["", ""])[:2]
    if perintah == "--mentah" and folder:
        return asyncio.run(mentah(Path(folder)))
    if perintah != "--suara" or not folder:
        sys.exit(__doc__)
    KELUAR.mkdir(exist_ok=True)
    daftar = []
    for nama, isi in LAGU.items():
        berkas = next(Path(folder).glob(f"*{nama.lower().replace(' ', '-')}*.wav"))
        vokal = np.array(miniaudio.decode_file(str(berkas), nchannels=1, sample_rate=R, output_format=miniaudio.SampleFormat.FLOAT32).samples)
        daftar.append(campur(nama, isi, vokal))
    (KELUAR / "lagu.json").write_text(json.dumps(daftar, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    main()
