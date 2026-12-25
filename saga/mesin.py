"""Mesin suara lokal AivisSpeech: dinyalakan bila perlu, dan selalu ikut mati bersama Tsumii."""
import asyncio
import ctypes
import json
import os
from ctypes import wintypes
from pathlib import Path

import aiohttp

LOKAL = Path(os.environ.get("LOCALAPPDATA", ""))
TEMPAT = (LOKAL / "aivisspeech-engine/isi/Windows-x64/run.exe",
          LOKAL / "Programs/AivisSpeech/AivisSpeech-Engine/run.exe")
# (tempo, dinamika tempo, kekuatan gaya). Tinggi nada sengaja tidak diubah: hasilnya jadi seperti robot.
GERAK = {"netral": (1.05, 1.2, 1.0), "kesal": (1.18, 1.5, 1.3), "malu": (1.14, 1.5, 1.3), "senyum": (1.08, 1.3, 1.3),
         "tertawa": (1.12, 1.5, 1.5), "kaget": (1.2, 1.6, 1.5), "khawatir": (.97, 1.1, 1.1), "ngantuk": (.88, 1.0, .8)}


def ikat_umur(pid):
    """Masukkan proses ke Job Windows, supaya ikut mati walau server ditutup paksa. Kembalikan pegangannya."""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = k.OpenProcess.restype = wintypes.HANDLE
    k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    job = k.CreateJobObjectW(None, None)
    info = (ctypes.c_byte * 144)()                      # JOBOBJECT_EXTENDED_LIMIT_INFORMATION (64-bit)
    ctypes.c_uint32.from_buffer(info, 16).value = 0x2000    # KILL_ON_JOB_CLOSE
    k.SetInformationJobObject(job, 9, info, 144)
    proses = k.OpenProcess(0x0101, False, pid)          # SET_QUOTA | TERMINATE
    if not (job and proses and k.AssignProcessToJobObject(job, proses)):
        print(f"[mesin] tidak bisa mengikat umur proses (galat {ctypes.get_last_error()})")
    if proses:
        k.CloseHandle(proses)
    return job


class Aivis:
    def __init__(self, suara, exe="", alamat="http://127.0.0.1:10101"):
        self.nama, self.alamat = suara, alamat
        self.exe = Path(exe) if exe else next((p for p in TEMPAT if p.exists()), None)
        self.proses = self.job = self.gaya = self.sesi = None
        self.giliran = asyncio.Lock()

    @property
    def siap(self):
        return self.gaya is not None and (self.proses is None or self.proses.returncode is None)

    async def _minta(self, cara, jalur, detik=30, **k):
        if self.sesi is None:
            self.sesi = aiohttp.ClientSession()
        async with self.sesi.request(cara, self.alamat + jalur, timeout=aiohttp.ClientTimeout(total=detik), **k) as r:
            r.raise_for_status()
            return await r.read()

    async def _hidup(self):
        try:
            await self._minta("GET", "/version", 2)
            return True
        except (aiohttp.ClientError, asyncio.TimeoutError):
            return False

    async def nyalakan(self):
        """Nyalakan mesin (atau pakai yang sudah menyala), cari suaranya, lalu panaskan. True bila siap."""
        self.gaya = None
        if not self.nama:
            return False
        if not await self._hidup():
            if not (self.exe and self.exe.exists()):
                print("[mesin] AivisSpeech belum terpasang")
                return False
            self.proses = await asyncio.create_subprocess_exec(
                str(self.exe), "--host", "127.0.0.1", "--port", self.alamat.rsplit(":", 1)[1], "--use_gpu",
                cwd=self.exe.parent, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL,
                creationflags=0x08000000)
            self.job = ikat_umur(self.proses.pid)
            for _ in range(120):
                if self.proses.returncode is not None:
                    print(f"[mesin] AivisSpeech berhenti saat dinyalakan (kode {self.proses.returncode})")
                    return False
                if await self._hidup():
                    break
                await asyncio.sleep(.5)
            else:
                return False
        for s in json.loads(await self._minta("GET", "/speakers")):
            if s["name"].startswith(self.nama):
                gaya = s["styles"][0]["id"]
                await self._buat("準備できたわよ。", gaya, "netral", 60)       # yang pertama lambat, jadi dipancing di sini
                self.gaya = gaya
                return True
        print(f"[mesin] suara {self.nama} belum terpasang di AivisSpeech")
        return False

    async def _buat(self, teks, gaya, ekspresi, detik=10):
        q = json.loads(await self._minta("POST", "/audio_query", detik, params={"text": teks, "speaker": gaya}))
        tempo, dinamika, kuat = GERAK.get(ekspresi, GERAK["netral"])
        q.update(speedScale=tempo, tempoDynamicsScale=dinamika, intonationScale=kuat, outputStereo=False)
        return await self._minta("POST", "/synthesis", detik, params={"speaker": gaya}, json=q)

    async def ucapkan(self, teks, ekspresi):
        async with self.giliran:        # satu per satu, supaya kalimat pertama tidak berebut kartu grafis
            return await self._buat(teks, self.gaya, ekspresi)

    async def tutup(self):
        if self.sesi:
            await self.sesi.close()
        if self.job:                    # menutup Job mematikan mesin beserta anak prosesnya
            ctypes.WinDLL("kernel32").CloseHandle(wintypes.HANDLE(self.job))
            self.job = None
            await self.proses.wait()
