// Menjalankan web/chibi.js dengan daftar kejadian dari stdin; dipakai KembarUji di test_saga.py.
import { GerakChibi, Bola } from "../web/chibi.js";
let teks = "";
for await (const x of process.stdin) teks += x;
const { benih, langkah, kejadian } = JSON.parse(teks);
let b = benih;
const random = () => (b = (b * 48271) % 2147483647) / 2147483647;
const acak = {
  random, uniform: (a, c) => a + (c - a) * random(), choice: (d) => d[Math.floor(random() * d.length)], randint: (a, c) => a + Math.floor(random() * (c - a + 1)),
  bobot: (d, w) => { let r = random() * w.reduce((x, y) => x + y); for (const [i, x] of w.entries()) if ((r -= x) < 0) return d[i]; return d[0]; },
};
const g = new GerakChibi([0, 1900], .5, 700, acak);
g.langit = 1000;
const lakukan = {
  atap: (a) => g.perbaruiAtap(a), sisi: (a) => (g.sisi = a), kursor: ([x, z]) => ([g.kursor, g.kursorZ] = [x, z]), goda: () => g.goda(), elus: (a) => ((g.dielus = a) ? g.mulaiDielus() : 0),
  seret: ([x, z]) => g.seret(x, z), jatuhkan: ([z, v]) => g.jatuhkan(z, v), sibuk: (a) => (g.sibuk = a), tidur: (a) => (g.mauTidur = a), ditinggal: (a) => (g.ditinggal = a), tetap: (a) => (g.tetap = a),
  bola: (a) => (g.bola = a && new Bola(...a, .5)), ikut: ([x, z]) => g.ikut(x, z, 1 / 60), ekspresi: (a) => g.ekspresi(a, true), hati: (a) => (g.hati = a), gantung: () => g.alas && g.keadaan !== "intip" && g.ganti("gantung"), panjat: (a) => !g.alas && !g.diUdara && g.keadaan !== "intip" && g.panjat(a),
};
const hasil = [];
for (let i = 0; i < langkah; i++) {
  for (const [nama, isi] of kejadian[i] ?? []) lakukan[nama](isi);
  g.bola?.langkah(1 / 60, -52, 1952, 1000);
  const d = g.langkah(1 / 60);
  if (i % 6 === 0) hasil.push([g.keadaan, g.kegiatan, d.raut, d.genggam.length, g.x, g.z, g.hati, d.hadap, d.turun, d.condong, d.angguk, d.rambut, d.gepeng, d.putar, d.pejam, ...d.kaki.flat(), ...d.lengan, g.bola?.x ?? 0]);
  g.kejadianBaru();
}
console.log(JSON.stringify(hasil));
