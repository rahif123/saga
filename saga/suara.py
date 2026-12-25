"""Mulut Tsumii: teks menjadi MP3.

Suara utama ElevenLabs (lebih ekspresif), bila kunci dan id suaranya ada.
Bila tidak ada, gagal, atau jatahnya habis: suara stok Microsoft Edge.
"""
import asyncio
import hashlib
import os
import re
from pathlib import Path

import aiohttp
import edge_tts

from .otak import AKAR, JEPANG

ALAMAT = "https://api.elevenlabs.io"
# Arahan akting untuk tiap ekspresi, dibaca model suara dan tidak diucapkan.
ARAHAN = {"kesal": "[annoyed]", "malu": "[flustered]", "senyum": "[playfully]", "tertawa": "[laughs]", "kaget": "[surprised]",
          "khawatir": "[gently]", "ngantuk": "[sleepily]"}

# Gumaman pendek selagi berpikir. Direkam sekali, lalu diputar dari laptop tanpa menunggu jaringan.
GUMAM = [("んー……。", "Hmm..."), ("えっとね……。", "Gini, ya..."), ("そうねえ……。", "Gimana, ya..."),
         ("あのね……。", "Jadi gini..."), ("ん？そうね……。", "Hm? Iya, ya...")]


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
        self.libur = False      # jatah habis atau kunci ditolak: berhenti mencoba

    @property
    def utama(self):
        return bool(self.kunci and self.id and not self.libur)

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
        if self.sesi:
            await self.sesi.close()

    async def rekam_gumam(self, folder=AKAR / ".cache-suara"):
        """[(ucapan, subtitle, mp3)] dari cache; yang belum ada dibuat sekali saja."""
        hasil = []
        for ucapan, subtitle in GUMAM if self.utama else ():
            sidik = f"{self.id}|{self.s.get('model_elevenlabs')}|{self.s.get('kestabilan_suara')}|{ucapan}"
            berkas = folder / (hashlib.sha256(sidik.encode()).hexdigest()[:20] + ".mp3")
            try:
                if not berkas.exists():
                    async with self.jatah:
                        mp3 = await asyncio.wait_for(self._elevenlabs(ucapan, "netral"), 10)
                    folder.mkdir(exist_ok=True)
                    berkas.write_bytes(mp3)
                hasil.append((ucapan, subtitle, berkas.read_bytes()))
            except Exception as e:
                print(f"[suara] gumaman dilewati: {type(e).__name__}: {e}")
                break
        return hasil

    async def ucapkan(self, teks, ekspresi="netral"):
        """MP3 (bytes), atau None bila semua gagal; halaman lalu memakai suara browser."""
        if self.utama:
            try:
                async with self.jatah:      # antre di luar batas waktu; urutannya sesuai kalimat
                    return await asyncio.wait_for(self._elevenlabs(teks, ekspresi), 10)
            except Exception as e:
                print(f"[suara] ElevenLabs gagal, pakai suara Edge: {type(e).__name__}: {e}")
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
                    self.libur = True
                raise RuntimeError(f"{r.status} {pesan}")
            return await r.read() or None

    async def _edge(self, teks):
        potongan = bytearray()
        async for p in edge_tts.Communicate(teks, self.s["suara_jepang" if JEPANG.search(teks) else "suara"], pitch=self.s["nada"],
                                            rate=self.s["tempo"]).stream():
            if p["type"] == "audio":
                potongan += p["data"]
        return bytes(potongan)
