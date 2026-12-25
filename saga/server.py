"""Server lokal Saga. Hanya mendengarkan di 127.0.0.1."""
import asyncio
import base64
import json
import time
from datetime import datetime

from aiohttp import WSMsgType, web

from . import pantau
from .otak import AKAR, Otak, OtakGagal, bingkai_layar
from .suara import potong, ucapkan

PORT = 8765
ASAL_SAH = {f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"}
INANG_SAH = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}


def baca_setelan():
    s = json.loads((AKAR / "setelan.contoh.json").read_text("utf-8"))
    milik = AKAR / "setelan.json"
    if milik.exists():
        s.update(json.loads(milik.read_text("utf-8-sig")))
    return s


class Saga:
    def __init__(self, setelan):
        self.s = setelan
        self.otak = Otak(setelan["model"], setelan["nama_pengguna"])
        self.pengamat = pantau.Pengamat(setelan["jeda_komentar_detik"])
        self.klien = set()
        self.memantau = True
        self.aktivitas = None
        self.didengar = False   # pengguna sedang bicara ke mik
        self.tugas = None
        self.nomor = 0

    async def siarkan(self, data):
        for ws in list(self.klien):
            try:
                await ws.send_json(data)
            except (ConnectionError, RuntimeError):
                self.klien.discard(ws)

    def status(self):
        return {"jenis": "layar", "memantau": self.memantau,
                "aktivitas": self.aktivitas.untuk_layar() if self.aktivitas else None,
                "lama": int(self.pengamat.lama())}

    async def bicara(self, pesan):
        await self.siarkan({"jenis": "mikir"})
        layar = bingkai_layar(self.aktivitas if self.memantau else None,
                              int(self.pengamat.lama() / 60), datetime.now().strftime("%H:%M"))
        t0 = time.perf_counter()
        try:
            ekspresi, ucapan = await self.otak.pikir(f"{layar}\n{pesan}")
        except OtakGagal as e:
            await self.siarkan({"jenis": "galat", "teks": str(e)})
            return
        t1 = time.perf_counter()
        # Semua kalimat dibuat serentak, tapi dikirim berurutan begitu siap.
        kalimat = potong(ucapan)
        suara = [asyncio.create_task(ucapkan(k, self.s["suara"], self.s["nada"], self.s["tempo"]))
                 for k in kalimat]
        self.nomor += 1
        try:
            for i, (k, tugas) in enumerate(zip(kalimat, suara)):
                mp3 = await tugas
                if i == 0:
                    print(f"[jeda] otak {t1 - t0:.1f} dtk, suara {time.perf_counter() - t1:.1f} dtk")
                await self.siarkan({"jenis": "ucap" if i == 0 else "lanjut", "id": self.nomor,
                                    "ekspresi": ekspresi, "teks": ucapan, "kalimat": k,
                                    "akhir": i == len(kalimat) - 1,
                                    "audio": base64.b64encode(mp3).decode() if mp3 else None})
        finally:
            for tugas in suara:
                tugas.cancel()
        self.pengamat.catat_bicara()

    def mulai_bicara(self, pesan, dari_pengguna=False):
        """Pertanyaan pengguna memotong ucapan yang berjalan; celetukan mengalah."""
        if self.tugas and not self.tugas.done():
            if not dari_pengguna:
                return
            self.tugas.cancel()
        elif self.didengar and not dari_pengguna:
            return
        self.tugas = asyncio.create_task(self.bicara(pesan))

    def lihat(self):
        """Satu kedipan: perbarui aktivitas, kembalikan alasan berkomentar bila ada."""
        mentah = pantau.jendela_aktif()
        # Jendela Saga sendiri tidak dihitung, supaya kegiatan sebelumnya tetap teringat.
        if mentah and not mentah[1].startswith("Saga ·"):
            self.aktivitas = pantau.saring(*mentah, self.s["aplikasi_rahasia"], self.s["kata_rahasia"])
        if not self.aktivitas:
            return None
        return self.pengamat.amati(self.aktivitas, pantau.lama_diam(), datetime.now().hour)

    async def pantau_terus(self):
        while True:
            await asyncio.sleep(1)
            if not (self.memantau and self.klien):
                continue
            try:
                alasan = self.lihat()
            except Exception as e:  # satu jendela aneh tidak boleh mematikan pemantau
                print(f"[pantau] {type(e).__name__}: {e}")
                continue
            await self.siarkan(self.status())
            if alasan:
                self.mulai_bicara(f"<kejadian>{alasan}</kejadian>")


KUNCI = web.AppKey("saga", Saga)


async def ws_masuk(req):
    # Tanpa pemeriksaan ini, situs mana pun yang kamu buka bisa membaca aktivitasmu.
    if req.headers.get("Origin") not in ASAL_SAH:
        raise web.HTTPForbidden(text="asal tidak dikenal")
    saga = req.app[KUNCI]
    ws = web.WebSocketResponse(heartbeat=25, max_msg_size=16 * 1024)
    await ws.prepare(req)
    saga.klien.add(ws)
    await ws.send_json(saga.status())
    try:
        async for m in ws:
            if m.type != WSMsgType.TEXT:
                continue
            try:
                d = json.loads(m.data)
                jenis = d.get("jenis")
            except (ValueError, AttributeError):
                continue
            if jenis == "tanya" and str(d.get("teks", "")).strip():
                saga.mulai_bicara(f"Dia berkata: {str(d['teks']).strip()[:1000]}", dari_pengguna=True)
            elif jenis == "dengar":
                saga.didengar = bool(d.get("nyala"))
            elif jenis == "pantau":
                saga.memantau = bool(d.get("nyala"))
                if not saga.memantau:
                    saga.aktivitas = None
                await saga.siarkan(saga.status())
    finally:
        saga.klien.discard(ws)
        saga.didengar = False
    return ws


@web.middleware
async def jaga_inang(request, handler):  # nama parameter ditentukan aiohttp
    if request.headers.get("Host") not in INANG_SAH:
        raise web.HTTPForbidden(text="inang tidak dikenal")
    r = await handler(request)
    if not r.prepared:
        r.headers["Cache-Control"] = "no-cache"
    return r


def buat_app(setelan=None, pantau_nyala=True):
    app = web.Application(middlewares=[jaga_inang])
    saga = app[KUNCI] = Saga(setelan or baca_setelan())

    async def hidup(_):
        t = asyncio.create_task(saga.pantau_terus()) if pantau_nyala else None
        yield
        if t:
            t.cancel()
        await saga.otak.tutup()

    async def beranda(_):
        return web.FileResponse(AKAR / "web" / "index.html")

    app.cleanup_ctx.append(hidup)
    app.router.add_get("/", beranda)
    app.router.add_get("/ws", ws_masuk)
    app.router.add_static("/", AKAR / "web")
    return app


def main():
    print(f"Saga bangun di http://127.0.0.1:{PORT}  (Ctrl+C untuk menidurkannya)")
    web.run_app(buat_app(), host="127.0.0.1", port=PORT, print=None)


if __name__ == "__main__":
    main()
