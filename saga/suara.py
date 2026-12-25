"""Mulut Saga: teks menjadi MP3.

Suara utama ElevenLabs (lebih ekspresif), bila kunci dan id suaranya ada.
Bila tidak ada, gagal, atau jatahnya habis: suara stok Microsoft Edge.
"""
import asyncio
import base64
import os
import re
from pathlib import Path

import aiohttp
import edge_tts

ALAMAT = ("wss://api.elevenlabs.io/v1/text-to-dialogue/stream-input"
          "?model_id=eleven_v4_turbo&output_format=mp3_44100_64")
# Arahan akting untuk tiap ekspresi, dibaca model suara dan tidak diucapkan.
ARAHAN = {"kesal": "[annoyed]", "malu": "[flustered]", "senyum": "[playfully]", "kaget": "[surprised]",
          "khawatir": "[gently]", "ngantuk": "[sleepily]"}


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

    Kalimat pertama boleh pendek supaya Saga cepat mulai bicara; berikutnya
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
        self.siap = None        # sambungan yang dibuka lebih awal
        self.libur = False      # jatah habis atau kunci ditolak: berhenti mencoba

    @property
    def utama(self):
        return bool(self.kunci and self.id and not self.libur)

    async def _buka(self):
        if self.sesi is None:
            self.sesi = aiohttp.ClientSession()
        ws = await self.sesi.ws_connect(self.alamat, timeout=aiohttp.ClientWSTimeout(ws_close=2))
        await ws.send_json({"voices": [self.id], "xi_api_key": self.kunci})
        return ws

    def siapkan(self):
        """Buka sambungan selagi Claude masih berpikir."""
        if self.utama:
            self._buang()
            self.siap = asyncio.create_task(self._buka())

    def _buang(self):
        t, self.siap = self.siap, None
        if t:
            async def tutup():
                try:
                    await (await t).close()
                except Exception:
                    pass
            asyncio.ensure_future(tutup())

    async def tutup(self):
        self._buang()
        await asyncio.sleep(0)
        if self.sesi:
            await self.sesi.close()

    async def ucapkan(self, teks, ekspresi="netral"):
        """MP3 (bytes), atau None bila semua gagal; halaman lalu memakai suara browser."""
        if self.utama:
            try:
                return await asyncio.wait_for(self._elevenlabs(teks, ekspresi), 8)
            except Exception as e:
                print(f"[suara] ElevenLabs gagal, pakai suara Edge: {type(e).__name__}: {e}")
        try:
            return await asyncio.wait_for(self._edge(teks), 12) or None
        except Exception as e:
            print(f"[suara] Edge gagal, pakai suara browser: {type(e).__name__}: {e}")
            return None

    async def _elevenlabs(self, teks, ekspresi):
        ws = None
        t, self.siap = self.siap, None
        if t:
            try:
                ws = await t
            except Exception:
                ws = None
        if ws is None or ws.closed:
            ws = await self._buka()
        try:
            arahan = ARAHAN.get(ekspresi, "")
            await ws.send_json({"inputs": [{"text": f"{arahan} {teks} ".lstrip(), "voice_id": self.id,
                                            "new_turn": False}]})
            await ws.send_json({"close_socket": True})
            mp3 = bytearray()
            async for m in ws:
                if m.type != aiohttp.WSMsgType.TEXT:
                    break
                d = m.json()
                if d.get("error"):
                    pesan = f"{d.get('error')} {d.get('message', '')}"[:160]
                    if re.search(r"quota|credit|api.?key|unauthor|paid|payment", pesan, re.I):
                        self.libur = True
                    raise RuntimeError(pesan)
                if d.get("audio"):
                    mp3 += base64.b64decode(d["audio"])
                if d.get("is_final"):
                    break
            if not mp3:
                raise RuntimeError(f"tidak ada audio (kode tutup {ws.close_code})")
            return bytes(mp3)
        finally:
            await ws.close()

    async def _edge(self, teks):
        potongan = bytearray()
        async for p in edge_tts.Communicate(teks, self.s["suara"], pitch=self.s["nada"],
                                            rate=self.s["tempo"]).stream():
            if p["type"] == "audio":
                potongan += p["data"]
        return bytes(potongan)
