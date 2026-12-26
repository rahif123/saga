"""Mulut Tsumii: teks menjadi audio.

Urutannya: ElevenLabs selama jatahnya ada, lalu AivisSpeech di laptop sendiri (tanpa jatah),
lalu suara stok Microsoft Edge bila keduanya tidak bisa.
"""
import asyncio
import hashlib
import os
import re
import time
from pathlib import Path

import aiohttp
import edge_tts

from .mesin import Aivis
from .otak import AKAR, JEPANG

ALAMAT = "https://api.elevenlabs.io"
MENIPIS = 400           # sisa kredit saat mesin cadangan mulai disiapkan
LIBUR = 3600            # jatah habis: coba ElevenLabs lagi tiap sekian detik
# Arahan akting untuk tiap ekspresi, dibaca model suara dan tidak diucapkan.
ARAHAN = {"kesal": "[annoyed]", "malu": "[flustered]", "senyum": "[playfully]", "tertawa": "[laughs]", "kaget": "[surprised]",
          "khawatir": "[gently]", "ngantuk": "[sleepily]"}

# Gumaman pendek selagi berpikir. Direkam sekali, lalu diputar dari laptop tanpa menunggu jaringan.
GUMAM = [("んー……。", "Hmm..."), ("えっとね……。", "Gini, ya..."), ("そうねえ……。", "Gimana, ya..."),
         ("あのね……。", "Jadi gini..."), ("ん？そうね……。", "Hm? Iya, ya...")]

# Reaksi seketika saat disentuh: (ucapan, subtitle, ekspresi). Direkam sekali juga, jadi tidak menunggu Claude.
SERUAN = {
    "elus": [("ちょっ……な、なに撫でてるのよ。", "H-hei... ngapain ngelus-ngelus!", "malu"),
             ("べ、別に嬉しくなんかないから。", "B-bukannya aku senang, ya.", "malu"),
             ("も、もうちょっとだけなら……。", "K-kalau sebentar lagi sih... boleh.", "malu")],
    "goda": [("もう、しつこい！", "Iih, usil banget!", "kesal"), ("つつかないでってば！", "Dibilang jangan dicolek-colek!", "kesal"),
             ("ふん、もう知らない！", "Hmph, terserah deh!", "kesal")],
    "pusing": [("目が、回る……。", "Kepalaku... muter-muter...", "khawatir"), ("投げないでよ、ばか！", "Jangan dilempar, dong!", "kesal")],
    "nyanyi": [("な、なによ、聴いてたの？", "A-apa? Kamu dengerin?!", "malu"), ("べ、別に練習してたわけじゃないから。", "B-bukannya aku latihan, ya.", "malu"),
               ("ふふん、うまいでしょ。", "Hehe. Bagus, kan?", "senyum")],
    "jatuh": [("きゃっ！", "Kyaa!", "kaget"), ("ちょっと、動かさないで！", "Hei, jendelanya jangan digeser!", "kesal")],
}


def baca_env(berkas):
    """Muat .env sederhana tanpa menimpa yang sudah ada di lingkungan."""
    berkas = Path(berkas)
    if not berkas.exists():
        return
    for baris in berkas.read_text("utf-8-sig").splitlines():
        kunci, ada, nilai = baris.partition("=")
        if ada and not kunci.lstrip().startswith("#"):
            os.environ.setdefault(kunci.strip(), nilai.strip().strip("\"'"))


def kalimat_jadi(teks, selesai=False, minimal=22, awal=True):
    """Ambil kalimat yang sudah utuh dari teks yang masih mengalir: (daftar, sisa).

    Kalimat pertama boleh pendek supaya Tsumii cepat mulai bicara; berikutnya
    digabung bila terlalu pendek agar nadanya tidak terpotong-potong.
    """
    hasil, mulai = [], 0
    for m in re.finditer(r"[.!?\u2026]+[\"')]*(?=\s)", teks):
        batas = 4 if awal and not hasil else minimal
        if len(teks[mulai:m.end()].strip()) >= batas:
            hasil.append(teks[mulai:m.end()].strip())
            mulai = m.end()
    sisa = teks[mulai:]
    if selesai and sisa.strip():
        hasil.append(sisa.strip())
        sisa = ""
    return hasil, sisa


class Suara:
    def __init__(self, setelan, alamat=ALAMAT):
        self.s, self.alamat = setelan, alamat
        self.kunci = os.environ.get("ELEVENLABS_API_KEY", "")
        self.id = setelan.get("suara_elevenlabs", "")
        self.sesi = None
        self.pemanas = None
        self.jatah = asyncio.Semaphore(2)   # paket gratis: paling banyak 2 suara sekaligus
        self.libur_sampai = 0   # jatah habis atau kunci ditolak: jangan mencoba dulu
        self.sisa = None        # kredit ElevenLabs, None bila tidak diketahui
        self.aivis = Aivis(setelan.get("suara_aivis", ""), setelan.get("aivis_exe", ""))
        self.cadangan = None    # tugas penyalaan mesin cadangan
        self.gumam = {}         # sumber suara: [(ucapan, subtitle, audio)]
        self.seruan = {}        # sumber suara: {kejadian: [(ucapan, subtitle, ekspresi, audio)]}

    @property
    def utama(self):
        return bool(self.kunci and self.id and time.monotonic() >= self.libur_sampai)

    @property
    def sumber(self):
        return "elevenlabs" if self.utama else "aivis" if self.aivis.siap else "edge"

    async def mulai(self):
        """Saat server menyala: periksa jatah, lalu siapkan gumaman dan (bila perlu) mesin cadangan."""
        if self.utama:
            try:
                async with self._sesi().get(f"{self.alamat}/v1/user/subscription", headers={"xi-api-key": self.kunci},
                                            timeout=aiohttp.ClientTimeout(total=8)) as r:
                    r.raise_for_status()
                    d = await r.json()
                    self.sisa = d["character_limit"] - d["character_count"]
                    print(f"[suara] sisa jatah ElevenLabs: {self.sisa} kredit")
            except (aiohttp.ClientError, asyncio.TimeoutError, KeyError) as e:
                print(f"[suara] sisa jatah tidak terbaca ({type(e).__name__}), mesin cadangan disiapkan")
        if self.sisa is None or self.sisa < MENIPIS:
            self.siapkan_cadangan()
        if self.utama:
            await self.rekam_semua("elevenlabs")

    def siapkan_cadangan(self):
        if not self.aivis.siap and (self.cadangan is None or self.cadangan.done()):
            self.cadangan = asyncio.create_task(self._nyalakan_cadangan())

    async def _nyalakan_cadangan(self):
        try:
            if await self.aivis.nyalakan():
                print(f"[suara] mesin cadangan siap: AivisSpeech {self.aivis.nama}")
                await self.rekam_semua("aivis")
        except Exception as e:
            print(f"[suara] mesin cadangan gagal: {type(e).__name__}: {e}")

    def _sesi(self):
        if self.sesi is None:
            self.sesi = aiohttp.ClientSession(connector=aiohttp.TCPConnector(keepalive_timeout=60))
        return self.sesi

    def siapkan(self):
        """Buka sambungan selagi Claude masih berpikir, supaya kalimat pertama tidak menunggu TLS."""
        if self.utama and (self.pemanas is None or self.pemanas.done()):
            self.pemanas = asyncio.create_task(self._hangatkan())

    async def _hangatkan(self):
        try:
            async with self._sesi().head(self.alamat, timeout=aiohttp.ClientTimeout(total=3)) as r:
                await r.read()
        except (aiohttp.ClientError, asyncio.TimeoutError):
            pass                # hanya pemanasan; galat sungguhan muncul saat bicara

    async def tutup(self):
        if self.pemanas:
            self.pemanas.cancel()
        if self.cadangan:
            self.cadangan.cancel()
        await self.aivis.tutup()
        if self.sesi:
            await self.sesi.close()

    async def rekam_semua(self, sumber):
        self.gumam[sumber] = await self.rekam_gumam(sumber=sumber)
        for apa, daftar in SERUAN.items():
            jadi = await self.rekam_gumam(sumber=sumber, daftar=daftar)
            self.seruan.setdefault(sumber, {})[apa] = [(u, t, e, mp3) for (u, t, e), (_, _, mp3) in zip(daftar, jadi)]

    async def rekam_gumam(self, folder=AKAR / ".cache-suara", sumber="elevenlabs", daftar=GUMAM):
        """[(ucapan, subtitle, audio)] dari cache; yang belum ada dibuat sekali saja."""
        hasil = []
        for ucapan, subtitle, *ekspresi in daftar:
            ekspresi = ekspresi[0] if ekspresi else "netral"
            sidik = f"aivis|{self.aivis.nama}|{ucapan}" if sumber == "aivis" else f"{self.id}|{self.s.get('model_elevenlabs')}|{self.s.get('kestabilan_suara')}|{ucapan}"
            sidik += "" if ekspresi == "netral" else f"|{ekspresi}"
            berkas = folder / (hashlib.sha256(sidik.encode()).hexdigest()[:20] + ".mp3")
            try:
                if not berkas.exists():
                    if sumber == "aivis":
                        mp3 = await self.aivis.ucapkan(ucapan, ekspresi)
                    else:
                        async with self.jatah:
                            mp3 = await asyncio.wait_for(self._elevenlabs(ucapan, ekspresi), 10)
                    folder.mkdir(exist_ok=True)
                    berkas.write_bytes(mp3)
                hasil.append((ucapan, subtitle, berkas.read_bytes()))
            except Exception as e:
                print(f"[suara] rekaman dilewati: {type(e).__name__}: {e}")
                break
        return hasil

    async def ucapkan(self, teks, ekspresi="netral"):
        """Audio (bytes), atau None bila semua gagal; halaman lalu memakai suara browser."""
        if self.utama:
            try:
                async with self.jatah:      # antre di luar batas waktu; urutannya sesuai kalimat
                    if not self.utama:
                        raise RuntimeError("jatah baru saja habis")
                    return await asyncio.wait_for(self._elevenlabs(teks, ekspresi), 10)
            except Exception as e:
                print(f"[suara] ElevenLabs gagal, pindah ke cadangan: {type(e).__name__}: {e}")
                self.siapkan_cadangan()
        else:
            self.siapkan_cadangan()
        if self.aivis.siap and JEPANG.search(teks):
            try:
                return await self.aivis.ucapkan(teks, ekspresi)
            except Exception as e:
                print(f"[suara] AivisSpeech gagal, pakai suara Edge: {type(e).__name__}: {e}")
        try:
            return await asyncio.wait_for(self._edge(teks), 12) or None
        except Exception as e:
            print(f"[suara] Edge gagal, pakai suara browser: {type(e).__name__}: {e}")
            return None

    async def _elevenlabs(self, teks, ekspresi):
        isi = {"text": f"{ARAHAN.get(ekspresi, '')} {teks}".strip(), "language_code": "ja" if JEPANG.search(teks) else "id",
               "model_id": self.s.get("model_elevenlabs", "eleven_v4_turbo"),
               "voice_settings": {"stability": self.s.get("kestabilan_suara", 0.2), "similarity_boost": 1.0}}
        async with self._sesi().post(
                f"{self.alamat}/v1/text-to-speech/{self.id}/stream", json=isi,
                params={"output_format": "mp3_44100_128"}, headers={"xi-api-key": self.kunci}) as r:
            if r.status != 200:
                pesan = (await r.text())[:200]
                if r.status in (401, 402, 403) or "quota" in pesan:
                    self.libur_sampai, self.sisa = time.monotonic() + LIBUR, 0
                raise RuntimeError(f"{r.status} {pesan}")
            if self.sisa is not None:
                self.sisa -= int(r.headers.get("character-cost", 0))
                if self.sisa < MENIPIS:
                    self.siapkan_cadangan()
            return await r.read() or None

    async def _edge(self, teks):
        potongan = bytearray()
        async for p in edge_tts.Communicate(teks, self.s["suara_jepang" if JEPANG.search(teks) else "suara"], pitch=self.s["nada"],
                                            rate=self.s["tempo"]).stream():
            if p["type"] == "audio":
                potongan += p["data"]
        return bytes(potongan)
