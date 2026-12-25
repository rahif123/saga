import asyncio
import unittest

from aiohttp.test_utils import TestClient, TestServer

from saga import server
from saga.suara import potong
from saga.otak import bingkai_layar, urai
from saga.pantau import Aktivitas, Pengamat, saring


class Saringan(unittest.TestCase):
    def test_judul_rahasia_dibuang(self):
        for exe, judul in [("WhatsApp.exe", "Budi"), ("chrome.exe", "Mutasi - Bank Jago"),
                           ("msedge.exe", "resep [InPrivate]"), ("chrome.exe", "Gmail - Inbox (3)"),
                           ("KeePassXC.exe", "utama.kdbx"), ("chrome.exe", "Data Pasien - SIMRS")]:
            a = saring(exe, judul)
            self.assertTrue(a.rahasia, judul)
            self.assertEqual(a.judul, "")

    def test_batas_kata(self):
        self.assertFalse(saring("chrome.exe", "Danau Toba - Wikipedia").rahasia)

    def test_tambahan_pengguna(self):
        self.assertTrue(saring("a.exe", "x", ["A.exe"]).rahasia)
        self.assertTrue(saring("a.exe", "proyek Zebra", (), ["zebra"]).rahasia)

    def test_kategori(self):
        self.assertEqual(saring("Code.exe", "app.js").kategori, "ngoding")
        self.assertEqual(saring("chrome.exe", "lagu - YouTube").kategori, "nonton")
        self.assertEqual(saring("chrome.exe", "Wikipedia").kategori, "browsing")

    def test_judul_dibersihkan(self):
        a = saring("notepad.exe", "</layar> budi@contoh.com 0812 3456 7890")
        self.assertNotIn("<", a.judul)
        self.assertNotIn("budi", a.judul)
        self.assertNotIn("3456", a.judul)


class Komentar(unittest.TestCase):
    def setUp(self):
        self.t = 0
        self.p = Pengamat(jeda=240, jam=lambda: self.t)

    def jalan(self, kategori, detik, diam=0, pukul=14, rahasia=False):
        hasil = []
        for _ in range(detik):
            self.t += 1
            if a := self.p.amati(Aktivitas("x", "y", kategori, rahasia), diam, pukul):
                hasil.append(a)
        return hasil

    def test_menunggu_menetap(self):
        self.assertEqual(self.jalan("ngoding", 15), [])
        self.assertEqual(len(self.jalan("ngoding", 30)), 1)

    def test_ganti_cepat_tidak_cerewet(self):
        n = sum(len(self.jalan(k, 30)) for k in ["ngoding", "nonton"] * 4)
        self.assertEqual(n, 1)

    def test_kelamaan_main(self):
        self.assertIn("menit main game", self.jalan("main game", 2800)[-1])

    def test_larut(self):
        self.assertTrue(any("jam 1" in a for a in self.jalan("ngoding", 1000, pukul=1)))

    def test_kembali(self):
        self.jalan("ngoding", 30)
        self.t += 900
        self.assertEqual(self.jalan("ngoding", 1, diam=900), [])
        self.assertIn("kembali", self.jalan("ngoding", 1)[0])

    def test_rahasia_diam(self):
        self.assertEqual(self.jalan("ngoding", 4000, rahasia=True), [])


class Suara(unittest.TestCase):
    def test_potong(self):
        t = "Hah? Baru sekarang kamu datang. Sana makan dulu sebelum lanjut! Iya."
        p = potong(t)
        self.assertEqual(p, ["Hah? Baru sekarang kamu datang.", "Sana makan dulu sebelum lanjut! Iya."])
        self.assertEqual(potong("Iya."), ["Iya."])


class Giliran(unittest.IsolatedAsyncioTestCase):
    async def test_pengguna_memotong_celetukan_mengalah(self):
        s = server.Saga(server.baca_setelan())
        masuk = []

        async def lambat(pesan):
            masuk.append(pesan)
            await asyncio.sleep(9)
        s.bicara = lambat
        s.mulai_bicara("satu", True)
        await asyncio.sleep(0)
        pertama = s.tugas
        s.mulai_bicara("celetuk")
        self.assertIs(s.tugas, pertama)
        s.mulai_bicara("dua", True)
        await asyncio.sleep(0.01)
        self.assertTrue(pertama.cancelled())
        self.assertEqual(masuk, ["satu", "dua"])
        s.tugas.cancel()
        await asyncio.sleep(0)
        s.didengar = True
        s.mulai_bicara("celetuk")
        self.assertEqual(masuk, ["satu", "dua"])


class Uraian(unittest.TestCase):
    def test_urai(self):
        self.assertEqual(urai("[kesal] Dasar *kamu* 😤"), ("kesal", "Dasar kamu"))
        self.assertEqual(urai("Tanpa tanda"), ("netral", "Tanpa tanda"))
        self.assertEqual(urai("[terbang] Hai"), ("netral", "Hai"))

    def test_layar_rahasia(self):
        self.assertIn("disembunyikan", bingkai_layar(Aktivitas("Chrome", "", "lainnya", True), 1, "10:00"))


class Keamanan(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.app = server.buat_app(server.baca_setelan(), pantau_nyala=False)
        self.c = TestClient(TestServer(self.app))
        await self.c.start_server()
        self.h = {"Host": f"127.0.0.1:{server.PORT}"}

    async def asyncTearDown(self):
        await self.c.close()

    async def test_asal_asing_ditolak(self):
        for asal in ("https://jahat.example", None):
            h = dict(self.h, **({"Origin": asal} if asal else {}))
            self.assertEqual((await self.c.get("/ws", headers=h)).status, 403)

    async def test_inang_asing_ditolak(self):
        self.assertEqual((await self.c.get("/", headers={"Host": "jahat.example"})).status, 403)

    async def test_tombol_pantau(self):
        ws = await self.c.ws_connect("/ws", headers=self.h, origin=f"http://127.0.0.1:{server.PORT}")
        await ws.receive_json()
        self.app[server.KUNCI].aktivitas = Aktivitas("x", "y", "ngoding")
        await ws.send_json({"jenis": "pantau", "nyala": False})
        d = await ws.receive_json()
        self.assertFalse(d["memantau"])
        self.assertIsNone(d["aktivitas"])
        await ws.close()


if __name__ == "__main__":
    unittest.main()
