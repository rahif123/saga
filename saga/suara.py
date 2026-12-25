"""Mulut Saga: teks menjadi MP3 lewat suara Indonesia stok dari Microsoft Edge."""
import asyncio
import re

import edge_tts


def potong(teks, minimal=22):
    """Pecah per kalimat; kalimat yang terlalu pendek digabung dengan berikutnya."""
    hasil, sisa = [], ""
    for k in re.split(r"(?<=[.!?…])\s+", teks.strip()):
        sisa = f"{sisa} {k}".strip()
        if len(sisa) >= minimal:
            hasil.append(sisa)
            sisa = ""
    if sisa:
        if hasil:
            hasil[-1] += " " + sisa
        else:
            hasil.append(sisa)
    return hasil


async def ucapkan(teks, suara, nada, tempo):
    """MP3 (bytes), atau None bila gagal; halaman lalu memakai suara browser."""
    async def ambil():
        potongan = bytearray()
        async for p in edge_tts.Communicate(teks, suara, pitch=nada, rate=tempo).stream():
            if p["type"] == "audio":
                potongan += p["data"]
        return bytes(potongan)
    try:
        return await asyncio.wait_for(ambil(), 12) or None
    except Exception as e:  # layanan daring: apa pun galatnya, Saga tetap harus bisa bicara
        print(f"[suara] gagal, pakai suara browser: {type(e).__name__}: {e}")
        return None
