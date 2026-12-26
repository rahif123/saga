"""Rekam ucapan pendek Tsumii untuk chibi di halaman web (web/suara), dengan suara AivisSpeech 花音.

    python -m alat.suara_web

Kalimatnya sama dengan SERUAN di saga/suara.py, ditambah sapaan khusus halaman web. Terjemahan Inggrisnya ditulis di sini.
"""
import asyncio
import json
from pathlib import Path

import av
import io

from saga.mesin import Aivis
from saga.suara import SERUAN

WEB = Path(__file__).resolve().parent.parent / "web/suara"
KHUSUS = {
    "sapa": [("だ、誰？……べ、別に、待ってたわけじゃないから。", "S-siapa? ...B-bukannya aku nungguin kamu, ya.", "kaget"),
             ("あ、来たの？ちょっとだけ、遊んであげる。", "Oh, kamu datang? Ya udah, kutemani main sebentar.", "senyum")],
    "pulang": [("もう終わり？……また来なさいよ。", "Udahan? ...Datang lagi, ya.", "malu")],
}
INGGRIS = {
    "だ、誰？……べ、別に、待ってたわけじゃないから。": "W-who's there? ...I wasn't waiting for you or anything.", "あ、来たの？ちょっとだけ、遊んであげる。": "Oh, you came? Fine, I'll play with you for a bit.",
    "もう終わり？……また来なさいよ。": "Done already? ...Come back sometime.",
    "ちょっ……な、なに撫でてるのよ。": "H-hey... why are you petting me?!", "べ、別に嬉しくなんかないから。": "I-it's not like I'm happy about it.", "も、もうちょっとだけなら……。": "J-just a little longer is... fine.",
    "もう、しつこい！": "Ugh, you're so persistent!", "つつかないでってば！": "I said stop poking me!", "ふん、もう知らない！": "Hmph, do whatever you want!",
    "目が、回る……。": "Everything's... spinning...", "投げないでよ、ばか！": "Don't throw me, dummy!",
    "今さら撫でても、許さないんだから。": "Petting me now? I still haven't forgiven you.", "さわらないで。まだ怒ってるの。": "Don't touch me. I'm still mad.",
    "ひゃっ、見つかった！": "Eek, you found me!", "み、見てないわよ！": "I-I wasn't peeking!", "きゃっ！": "Kyaa!", "ちょっと、動かさないで！": "Hey, stop moving things around!",
    "なに？": "What?", "ん、呼んだ？": "Hm, did you call me?", "なによ、聞いてるわよ。": "What? I'm listening.", "べ、別に、待ってたわけじゃないから。なに？": "I-I wasn't waiting to be called. What is it?",
    "ボール！？……べ、別に遊びたいわけじゃないけど。": "A ball?! ...N-not that I want to play.", "ほら、投げて投げて！": "Come on, throw it, throw it!",
    "はぁ、疲れた……。ちょっとだけ楽しかった。": "Phew, I'm tired... That was a little fun.", "もう走れない……休憩！": "I can't run anymore... break time!",
}
DARI_APLIKASI = ("elus", "goda", "pusing", "tolak", "intip", "jatuh", "panggil", "bola", "bola_selesai")
# Di halaman web yang bergeser bukan jendela, jadi terjemahannya disesuaikan.
GANTI = {"ちょっと、動かさないで！": "Hei, jangan digeser-geser!"}


def mp3(wav):
    """Mono 44,1 kHz, 64 kbps: sekitar 15 KB per kalimat."""
    keluar = io.BytesIO()
    with av.open(io.BytesIO(wav)) as a, av.open(keluar, "w", "mp3") as b:
        s = b.add_stream("libmp3lame", rate=44100, layout="mono", bit_rate=64000)
        for bingkai in a.decode(audio=0):
            for p in s.encode(bingkai):
                b.mux(p)
        for p in s.encode(None):
            b.mux(p)
    return keluar.getvalue()


async def utama():
    WEB.mkdir(exist_ok=True)
    mesin, daftar = Aivis("花音"), []
    try:
        assert await mesin.nyalakan(), "AivisSpeech tidak bisa dinyalakan"
        for apa, isi in {**KHUSUS, **{k: SERUAN[k] for k in DARI_APLIKASI}}.items():
            for n, (ja, indo, raut) in enumerate(isi, 1):
                berkas = f"{apa}{n}.mp3"
                (WEB / berkas).write_bytes(mp3(await mesin.ucapkan(ja, raut)))
                daftar.append({"apa": apa, "ja": ja, "id": GANTI.get(ja, indo), "en": INGGRIS[ja], "raut": raut, "berkas": berkas})
    finally:
        await mesin.tutup()
    (WEB / "suara.json").write_text(json.dumps({"suara": "AivisSpeech: 花音", "kalimat": daftar}, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
    print(len(daftar), "kalimat,", sum(p.stat().st_size for p in WEB.glob("*.mp3")) // 1024, "KB")


if __name__ == "__main__":
    asyncio.run(utama())
