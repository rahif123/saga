// Chibi Tsumii untuk halaman web: gerak dan gambarnya sama dengan saga/chibi.py, tanpa pustaka tambahan.
// Kesamaan geraknya diperiksa di uji/test_saga.py (KembarUji). Kotak di halaman menggantikan jendela Windows sebagai pijakan.

const jepit = (v, a, b) => Math.min(b, Math.max(a, v));
const halus = (x) => { x = jepit(x, 0, 1); return x * x * (3 - 2 * x); };
const rad = (d) => (d * Math.PI) / 180;
const { sin, cos, abs, exp, hypot, sqrt, max, min, PI } = Math;

const LANTAI = 410, TINGGI = 380;
const TURUN = { berdiri: 0, duduk: 18, tepi: 34, rebah: 94, meja: 40 };
const PAHA = 14, TELAPAK = [[14, 23], [-10, 23]];
const LANGKAH = { jalan: [34, 34, .5], lari: [58, 74, .32] };
const LAJU = Object.fromEntries(Object.entries(LANGKAH).map(([k, [a, , t]]) => [k, (4 * (PAHA + 23) * sin(rad(a))) / t]));
const GRAVITASI = 4700;
const LAMA = { diam: [1.5, 5], duduk: [9, 24], tepi: [14, 40], rebah: [12, 30], meja: [20, 45] };
const KEGIATAN = { duduk: ["boneka", "buku", "teh", "musik"], tepi: ["buku", "teh", "musik", null, null] };
const LAMA_KEGIATAN = [25, 60];
const BUJUR = { sembunyi: -175, intip: -8, keluar: 165 };
const LINTANG = { sembunyi: -(TINGGI + 25), intip: -150, keluar: 0 };
const GENGGAM = 205, PUDAR = 1500, PUSING = 3.4, NGAMBEK = 7;
const RAUT = ["netral", "kesal", "malu", "senyum", "tertawa", "kaget", "khawatir", "ngantuk"];

export const acakBiasa = {
  random: Math.random,
  uniform: (a, b) => a + (b - a) * Math.random(),
  choice: (d) => d[Math.floor(Math.random() * d.length)],
  randint: (a, b) => a + Math.floor(Math.random() * (b - a + 1)),
  bobot: (d, w) => { let r = Math.random() * w.reduce((x, y) => x + y); return d[w.findIndex((x) => (r -= x) < 0)] ?? d[0]; },
};

export class GerakChibi {
  constructor(lantai = [0, 1000], skala = 1, x = 500, acak = acakBiasa) {
    Object.assign(this, {
      acak, lantai, skala, x, z: 0, vz: 0, vx: 0, arah: -1, t: 0, fase: 0, sejak: 0, keadaan: "diam", sampai: 2, tujuan: x, nama: "netral",
      sibuk: false, mauTidur: false, tetap: false, mulut: 0, tarik: 0, laju: 0, pegas: [0, 0], kedip: [-9, 1.5], kursor: x, hentak: -9, pejam: 0,
      hadap: 0, lihat: [0, 0], pandang: [0, 0], balik: -9, atap: [], alas: null, abaikan: null, rencana: null, goyah: 0, guncang: 1100, kejadian: [],
      dielus: false, terbentur: false, pusing: -1, ngambek: -1, hati: 0, ditinggal: false, sapa: false, gayaElus: null, kegiatan: null, kegiatanLalu: null,
      barang: 0, sisi: [], tempat: null, tahap: "keluar", tahapSampai: 0, intipan: 0, geseran: 0, dipergoki: -99, dinding: 1, puncak: 0, bola: null, tendang: -9,
      langit: 0, kursorZ: 9999,
    });
  }

  get dasar() { return this.alas ? this.alas[3] : 0; }
  get diUdara() { return this.z > this.dasar || !!this.vz; }
  get jangkauan() {
    if (!this.alas) return this.lantai;
    const a = max(this.alas[1], this.lantai[0]), b = min(this.alas[2], this.lantai[1]);
    return a < b ? [a, b] : [this.x, this.x];
  }
  get suasana() { return this.hati > .35 ? "senang" : this.hati < -.35 ? "sebal" : "biasa"; }
  get pose() { return this.poseDari(this.keadaan); }
  poseDari(k) { return k in TURUN ? k : "berdiri"; }

  perbaruiAtap(atap) {
    this.atap = atap;
    if (!this.alas) return;
    const h = this.alas[0];
    this.alas = atap.find((a) => a[0] === h && a[1] - 6 <= this.x && this.x <= a[2] + 6) ?? null;
    if (!this.alas) this.terpeleset();
    else if (!this.vz && !["intip", "gantung"].includes(this.keadaan)) this.z = this.alas[3];
  }

  ikut(dx, dz, dt) {
    if (!this.alas) return;
    const [h, a, b, z] = this.alas;
    this.alas = [h, a + dx, b + dx, z + dz];
    this.x = jepit(this.x + dx, ...this.lantai);
    this.z += dz;
    this.tujuan += dx;
    this.tarik = jepit(this.tarik - dx * .08, -5, 5);
    this.goyah += (hypot(dx, dz) / max(dt, .001) - this.goyah) * (1 - exp(-dt * 14));
    if (this.goyah > this.guncang * this.skala) this.terpeleset(jepit((dx / max(dt, .001)) * .3, -700, 700));
  }

  terpeleset(vx = 0) {
    Object.assign(this, { alas: null, vz: 0, vx, goyah: 0, rencana: null });
    this.ekspresi("kaget");
    this.ganti("jatuh");
    this.kejadian.push("jatuh");
  }

  loncatKe(x, z) {
    const g = GRAVITASI * this.skala, puncak = max(z, this.z) + 60 * this.skala;
    this.vz = sqrt(2 * g * (puncak - this.z));
    this.vx = (jepit(x, ...this.lantai) - this.x) / (this.vz / g + sqrt((2 * (puncak - z)) / g));
    this.arah = this.vx > 0 ? 1 : -1;
    this.z += .1;
    this.alas = this.rencana = this.tempat = null;
    this.ganti("loncat");
  }

  turun() {
    this.abaikan = this.alas && this.alas[0];
    this.loncatKe(this.x + this.acak.choice([-1, 1]) * 130 * this.skala, 0);
  }

  naik([h, a, b]) {
    const pinggir = min(50 * this.skala, (b - a) / 2);
    this.pergiKe(jepit(this.x, a + pinggir, b - pinggir) + this.acak.uniform(-60, 60) * this.skala, true);
    this.rencana = h;
  }

  bersembunyi(tempat) {
    const [jenis, , arah, garis] = tempat;
    this.tempat = tempat;
    this.rencana = null;
    if (jenis === "samping" && abs(this.x - garis) > 170 * this.skala) {
      this.tujuan = jepit(garis + arah * 165 * this.skala, ...this.jangkauan);
      return this.ganti("lari");
    }
    this.mulaiSembunyi();
  }

  mulaiSembunyi() {
    const [jenis, , arah, garis] = this.tempat;
    this.geseran = jenis === "atas" ? 0 : ((this.x - garis) * arah) / this.skala;
    this.intipan = this.acak.randint(2, 4);
    this.tahap = "sembunyi";
    this.tahapSampai = this.t + this.acak.uniform(1.6, 3.5);
    this.ganti("intip");
  }

  tempatSembunyi() {
    const [a, b] = this.lantai;
    if (this.alas) return [["atas", this.alas[0], 0, this.alas[3]]];
    const tepi = 160 * this.skala, sisi = this.sisi.map((q) => ["samping", ...q]);
    return [["atas", null, 0, 0], ["samping", null, 1, a - tepi], ["samping", null, -1, b + tepi], ...sisi, ...sisi];
  }

  ketahuan() {
    this.x = jepit(this.x, ...this.lantai);
    this.tempat = null;
    this.z = this.dasar;
    this.ganti("diam");
    this.ekspresi("kaget", true);
  }

  intip(dt) {
    let [jenis, h, arah, garis] = this.tempat;
    const s = this.skala, t = this.t;
    if (jenis === "atas") garis = this.dasar;
    else if (h !== null) {
      const q = this.sisi.find((q) => q[0] === h && q[1] === arah);
      if (!q || abs(q[2] - garis) > 40) return this.ketahuan();
      garis = q[2];
    }
    this.tempat = [jenis, h, arah, garis];
    const letak = jenis === "atas" ? LINTANG : BUJUR;
    const kepala = this.z + (240 - (jenis === "samping" ? 40 : 0)) * s;
    const dekat = hypot(this.kursor - this.x, this.kursorZ - kepala) < 260 * s;
    if (this.tahap !== "keluar" && (this.mauTidur || this.tetap || (this.hati > .35 && dekat && this.tahap === "intip"))) {
      this.tahap = "keluar";
      this.sapa = this.hati > .35;
    } else if (this.tahap === "intip" && dekat && !this.sibuk) {
      this.intipan -= 1;
      if (this.t - this.dipergoki > 25) {
        this.dipergoki = this.t;
        this.kejadian.push("intip");
      }
      this.tahap = "sembunyi";
      this.tahapSampai = t + this.acak.uniform(1.5, 4);
    } else if (this.tahap === "sembunyi" && (this.sibuk || (t > this.tahapSampai && !dekat))) {
      if (jenis === "atas" && this.geseran < letak.sembunyi + 8) {
        const [a, b] = this.jangkauan;
        this.x = jepit(this.x + this.acak.uniform(-260, 260) * s, min(a + 60 * s, (a + b) / 2), max(b - 60 * s, (a + b) / 2));
      }
      this.tahap = this.intipan > 0 || this.sibuk ? "intip" : "keluar";
      this.tahapSampai = t + this.acak.uniform(4, 9);
    } else if (this.tahap === "sembunyi" && t > this.tahapSampai + 12) this.tahap = "keluar";
    else if (this.tahap === "intip" && t > this.tahapSampai && !this.sibuk) {
      this.intipan -= 1;
      if (this.intipan > 0) {
        this.tahap = "sembunyi";
        this.tahapSampai = t + this.acak.uniform(1, 3);
      } else {
        this.tahap = "keluar";
        this.tahapSampai = t;
      }
    }
    const cepat = this.tahap === "sembunyi" && dekat ? 13 : 5;
    this.geseran += (letak[this.tahap] - this.geseran) * (1 - exp(-dt * cepat));
    if (jenis === "atas") this.z = garis + this.geseran * s;
    else {
      this.x = garis + arah * this.geseran * s;
      this.z = 0;
    }
    if (this.tahap === "keluar" && abs(letak.keluar - this.geseran) < 4) {
      this.x = jepit(this.x, ...this.lantai);
      this.z = jenis === "atas" ? garis : 0;
      this.tempat = null;
      this.ganti("diam");
      if (this.sapa) {
        this.sapa = false;
        this.ekspresi("senyum", true);
      }
    }
  }

  panjat(arah) {
    const [a, b] = this.lantai;
    this.dinding = arah || (this.x > (a + b) / 2 ? 1 : -1);
    this.puncak = this.langit * this.acak.uniform(.25, .55);
    this.pergiKe(this.dinding > 0 ? b : a, true);
    this.rencana = "dinding";
  }

  rasakan(besar) { this.hati = jepit(this.hati + besar, -1, 1); }

  kejadianBaru() {
    const baru = this.kejadian;
    this.kejadian = [];
    this.rasakan(-.12 * baru.filter((k) => k !== "intip").length);
    return baru;
  }

  mulaiDielus() {
    const pilihan = { sebal: ["tolak", "tolak", "tersipu"], biasa: ["tersipu", "goyang", "buang_muka"], senang: ["tersipu", "goyang", "manja", "lompat"] }[this.suasana];
    const lain = pilihan.filter((p) => p !== this.gayaElus);
    this.gayaElus = this.acak.choice(lain.length ? lain : pilihan);
    this.rasakan(.22);
    if (this.gayaElus === "tolak") this.hentak = this.balik = this.t;
    else if (this.gayaElus === "buang_muka") this.balik = this.t;
    else if (this.gayaElus === "lompat") this.lompat(420);
    return this.gayaElus;
  }

  goda() {
    this.ngambek = this.t + NGAMBEK;
    this.hentak = this.t;
    this.rasakan(-.3);
    if (this.tetap || this.diUdara || ["diseret", "intip", "panjat", "gantung"].includes(this.keadaan)) return;
    const r = this.acak.random();
    if (r < .3) this.bersembunyi(this.acak.choice(this.tempatSembunyi()));
    else if (r < .85 || this.hati < -.35) this.kabur();
  }

  kabur() {
    const [a, b] = this.jangkauan;
    if (this.alas && b - a < 700 * this.skala) return this.turun();
    this.pergiKe((this.kursor < this.x && b - this.x > 160 * this.skala) || this.x - a < 160 * this.skala ? b : a, true);
  }

  ekspresi(nama, lakukan = false) {
    this.nama = RAUT.includes(nama) ? nama : "netral";
    if (!lakukan) return;
    if (this.nama === "kesal") this.hentak = this.t;
    else if (["senyum", "tertawa", "kaget"].includes(this.nama)) this.lompat();
    else if (this.nama === "malu") this.balik = this.t;
  }

  lompat(laju = 600) {
    if (["diam", "duduk"].includes(this.keadaan) && !this.diUdara) {
      this.vz = laju * this.skala;
      this.pegas[1] -= 4;
    }
  }

  pergiKe(x, lari = false) {
    this.tujuan = jepit(x, ...this.jangkauan);
    this.rencana = this.tempat = null;
    this.ganti(lari ? "lari" : "jalan");
  }

  jatuhkan(z, vx = 0) {
    Object.assign(this, { z: max(z, 1), vz: 0, vx, alas: null, tempat: null, terbentur: abs(vx) > 1300 });
    this.ganti("jatuh");
  }

  seret(x, z) {
    Object.assign(this, { x: jepit(x, ...this.lantai), z: max(0, z), alas: null, vz: 0, tempat: null });
    if (this.keadaan !== "diseret") this.ganti("diseret");
  }

  ganti(keadaan) {
    if (this.poseDari(keadaan) !== this.poseDari(this.keadaan)) this.pegas[1] += 3.2;
    this.keadaan = keadaan;
    this.sejak = this.t;
    if (keadaan in LAMA) this.sampai = this.t + this.acak.uniform(...LAMA[keadaan]) * (this.ditinggal ? 2 : 1);
    const lama = this.kegiatan;
    this.kegiatan = null;
    if (keadaan in KEGIATAN) {
      this.kegiatan = this.acak.choice(KEGIATAN[keadaan].filter((k) => k !== this.kegiatanLalu));
      this.kegiatanLalu = this.kegiatan;
      if (this.kegiatan) this.sampai = this.t + this.acak.uniform(...LAMA_KEGIATAN);
    }
    if (this.kegiatan !== lama) this.barang = 0;
  }

  pilih() {
    const duduk = this.alas ? "tepi" : "duduk", acak = this.acak;
    if (this.keadaan in LANGKAH) {
      if (this.ditinggal) return this.ganti(acak.choice([duduk, "rebah", "meja"]));
      if (this.sapa) {
        this.sapa = false;
        this.ganti("diam");
        return this.ekspresi("senyum", true);
      }
      return this.ganti(acak.bobot(["diam", duduk, "rebah"], [5, 3, 1]));
    }
    if (this.tetap) return this.ganti(acak.bobot(["diam", duduk, "rebah"], [2, 5, 2]));
    if (this.ditinggal && !this.alas) {
      const [a, b] = this.lantai, pojok = this.x < (a + b) / 2 ? a : b;
      return abs(this.x - pojok) > 20 * this.skala ? this.pergiKe(pojok) : this.ganti(acak.choice([duduk, "rebah", "meja"]));
    }
    if (["rebah", "meja"].includes(this.keadaan) || (this.keadaan === "diam" && acak.random() < (this.alas ? .55 : .2))) return this.ganti(duduk);
    const [a, b] = this.jangkauan;
    const lain = this.atap.filter((q) => !this.alas || q[0] !== this.alas[0]);
    if (lain.length && acak.random() < .4) return this.naik(acak.choice(lain));
    const ulah = acak.random();
    if (ulah < (this.hati < -.35 ? .3 : .16)) return this.bersembunyi(acak.choice(this.tempatSembunyi()));
    if (ulah > .88 && (this.alas || this.langit)) return this.alas ? this.ganti("gantung") : this.panjat();
    if (this.alas && (b - a < 300 * this.skala || acak.random() < .25)) return this.turun();
    this.sapa = acak.random() < { senang: .5, biasa: .2, sebal: 0 }[this.suasana];
    let x = this.sapa ? this.kursor + acak.choice([-1, 1]) * 230 * this.skala : acak.uniform(a, b);
    this.sapa = this.sapa && this.hati > .35;
    if (abs(x - this.x) < (b - a) * .08) x = this.x + ((a + b) / 2 - this.x < 0 ? -1 : 1) * (b - a) * .2;
    this.pergiKe(x, acak.random() < .3);
  }

  kejar() {
    const b = this.bola, s = this.skala, k = this.keadaan;
    if (!["diam", "duduk", "tepi", "rebah", "meja", "jalan", "lari"].includes(k) || this.diUdara) return k === "loncat";
    if (this.alas) {
      this.turun();
      return true;
    }
    const jauh = b.x - this.x;
    if (b.dipegang) {
      if (k !== "diam") this.ganti("diam");
      else if (this.t - this.sejak > .9 && this.acak.random() < .02) this.lompat(420);
    } else if (abs(jauh) < (this.lantai[0] < b.x && b.x < this.lantai[1] ? 75 : 140) * s && b.z < 150 * s) {
      if (this.t - this.tendang > .7) {
        if (k !== "diam") this.ganti("diam");
        this.tendang = this.t;
        this.arah = this.kursor > this.x ? 1 : -1;
        b.tendang(this.arah, this.acak.uniform(.8, 1.35));
        this.lompat(330);
      }
    } else if (this.t - this.tendang > .45) {
      this.tujuan = jepit(b.x, ...this.jangkauan);
      if (abs(this.tujuan - this.x) < 30 * s) {
        if (k !== "diam") this.ganti("diam");
      } else if (k !== "lari" || (this.tujuan - this.x) * this.arah < 0) this.ganti("lari");
    }
    this.sampai = this.t + 1.5;
    return true;
  }

  putuskan() {
    const k = this.keadaan, s = this.skala, berjalan = k in LANGKAH;
    if (["diseret", "jatuh", "loncat", "intip"].includes(k)) return;
    if (k === "panjat") {
      if (this.z >= this.puncak) this.ganti("gelantung");
      return;
    }
    if (k === "gantung" || k === "gelantung") {
      if ((this.t - this.sejak > 9 && !this.sibuk) || this.mauTidur || this.tetap || (k === "gantung" && !this.alas)) {
        if (k === "gantung" && this.alas && this.acak.random() < .6) {
          this.ganti("tepi");
          this.z = this.dasar;
        } else {
          this.abaikan = this.alas && this.alas[0];
          this.jatuhkan(this.z);
        }
      }
      return;
    }
    if (this.pusing > this.t) {
      if (k !== "duduk" && k !== "tepi") this.ganti(this.alas ? "tepi" : "duduk");
    } else if (this.ngambek > this.t && berjalan && !this.tetap) {
      if ((this.tujuan - this.x) * this.arah <= 0 && this.t - this.sejak > .05) this.ganti("diam");
    } else if ((this.ngambek > this.t || (this.hati < -.35 && !this.sibuk)) && k === "diam" && !this.tetap && !this.mauTidur && this.t - this.sejak > .4 && abs(this.kursor - this.x) < 190 * s) this.kabur();
    else if (this.bola && !this.tetap && !this.dielus && this.kejar()) return;
    else if (this.dielus && (berjalan || k === "rebah" || k === "meja")) this.ganti("diam");
    else if (this.dielus) this.sampai = max(this.sampai, this.t + 1.5);
    else if (this.mauTidur) {
      if (k !== "rebah" && k !== "meja") this.ganti(this.acak.choice(["rebah", "meja"]));
    } else if (this.sibuk) {
      if (berjalan) this.ganti("diam");
      else if (k === "rebah" || k === "meja") this.ganti(this.alas ? "tepi" : "duduk");
      if (this.keadaan === "diam" && this.t - this.sejak < .05) this.arah = this.kursor > this.x ? 1 : -1;
      this.sampai = max(this.sampai, this.t + 1.5);
    } else if (berjalan) {
      if (this.tetap || ((this.tujuan - this.x) * this.arah <= 0 && this.t - this.sejak > .05)) {
        const atap = this.atap.find((q) => q[0] === this.rencana);
        if (this.tempat && !this.tetap) this.mulaiSembunyi();
        else if (this.rencana === "dinding" && !this.tetap) {
          this.rencana = null;
          this.ganti("panjat");
        } else if (atap && !this.tetap) {
          const pinggir = min(50 * s, (atap[2] - atap[1]) / 2);
          this.loncatKe(jepit(this.x, atap[1] + pinggir, atap[2] - pinggir), atap[3]);
        } else {
          this.rencana = null;
          this.pilih();
        }
      }
    } else if (this.t > this.sampai && !this.diUdara) this.pilih();
  }

  mendarat(k) {
    this.pegas[1] += 3 + 9 * min(1, -this.vz / (2700 * this.skala));
    Object.assign(this, { z: this.dasar, vz: 0, vx: 0, abaikan: null });
    if (k === "jatuh" || k === "loncat") this.ganti("diam");
    if (this.terbentur) {
      this.pusing = this.t + PUSING;
      this.kejadian.push("pusing");
    }
    this.terbentur = false;
  }

  langkah(dt) {
    dt = jepit(dt, 0, .05);
    const t = (this.t += dt), s = this.skala;
    this.hati *= exp(-dt / PUDAR);
    this.putuskan();
    if (this.keadaan === "intip") this.intip(dt);
    let k = this.keadaan;
    this.barang += (1 - this.barang) * (1 - exp(-dt * 9));
    const tepi = this.lantai[this.dinding > 0 ? 1 : 0] + this.dinding * 160 * s;
    if (k === "panjat" || k === "gelantung") {
      this.x += (tepi - this.dinding * 80 * s - this.x) * (1 - exp(-dt * 7));
      if (k === "panjat") {
        this.fase += dt * 8;
        this.z += (150 + 110 * sin(this.fase * 2)) * s * dt;
      }
    } else if (k === "gantung") this.z += (this.dasar - GENGGAM * s - this.z) * (1 - exp(-dt * 8));

    if (k in LANGKAH) {
      this.tujuan = jepit(this.tujuan, ...this.jangkauan);
      if (t - this.sejak <= dt * 1.5) this.arah = this.tujuan > this.x ? 1 : -1;
      const sisa = abs(this.tujuan - this.x);
      this.laju += (LAJU[k] - this.laju) * (1 - exp(-dt * 9));
      this.x += this.arah * min(sisa, this.laju * s * dt);
      this.fase += (((dt * 2 * PI) / LANGKAH[k][2]) * this.laju) / LAJU[k];
    } else this.laju = 0;
    if (k === "jatuh" || k === "loncat") {
      this.x += this.vx * dt;
      if (!(this.lantai[0] < this.x && this.x < this.lantai[1])) {
        this.terbentur = this.terbentur || (k === "jatuh" && abs(this.vx) > 500);
        this.vx *= -.5;
      }
      this.x = jepit(this.x, ...this.lantai);
    }
    if (!["diseret", "intip", "panjat", "gelantung", "gantung"].includes(k) && this.diUdara) {
      const tadi = this.z;
      this.vz -= GRAVITASI * s * dt;
      this.z += this.vz * dt;
      if (this.vz < 0) {
        const kena = this.atap.filter((q) => q[1] <= this.x && this.x <= q[2] && this.z <= q[3] && q[3] <= tadi + .5 && q[0] !== this.abaikan);
        if (kena.length || this.z <= this.dasar) {
          if (kena.length) this.alas = kena.reduce((a, b) => (b[3] > a[3] ? b : a));
          this.mendarat(k);
        }
      }
    }
    k = this.keadaan;
    const p = this.pegas;
    p[1] += (-p[0] * 420 - p[1] * 24) * dt;
    p[0] = jepit(p[0] + p[1] * dt, -.18, .3);

    // menoleh
    const dekat = jepit((this.kursor - this.x) / (700 * s), -1, 1);
    let tuju;
    if (k in LANGKAH) tuju = this.arah;
    else if (k === "diseret" || k === "jatuh") tuju = .35 * sin(t * 3);
    else if (k === "loncat") tuju = .7 * this.arah;
    else if (k === "panjat") tuju = .9 * this.dinding;
    else if (this.dielus && (this.gayaElus === "tolak" || this.gayaElus === "buang_muka")) tuju = dekat > 0 ? -.95 : .95;
    else if (this.pusing > t || this.dielus) tuju = 0;
    else if (t - this.balik < 2.2 || this.ngambek > t) tuju = dekat > 0 ? -.95 : .95;
    else tuju = this.mauTidur ? 0 : dekat * .45;
    this.hadap += (tuju - this.hadap) * (1 - exp(-dt * 11));
    let lihat = this.mauTidur || k in LANGKAH ? [0, 0] : [dekat * 3.5, jepit(this.pandang[1], -1, 1) * 3], minum = 0;
    if (this.kegiatan && !this.sibuk && !this.dielus) {
      const u = (t - this.sejak) % 9;
      if (this.kegiatan === "buku") lihat = [3.5 * sin(t * 1.7), 4];
      else if (this.kegiatan === "teh") minum = halus((u - 5) / .7) * (1 - halus((u - 7.2) / .7));
      else if (this.kegiatan === "boneka") lihat = [0, 4];
    }
    for (const i of [0, 1]) this.lihat[i] += (lihat[i] - this.lihat[i]) * (1 - exp(-dt * 9));

    // kaki dan tangan, dalam derajat
    const jalan = k in LANGKAH ? this.laju / LAJU[k] : 0, napas = sin(t * (k === "rebah" ? 1.3 : 2.1)), f = this.fase;
    let turun = 0, condong = 0, oleng = 0, kaki = [[0, 0], [0, 0]], lengan = [14 + 2 * napas, 14 + 2 * napas], angguk = .8 * sin(t * .9);
    if (k in LANGKAH) {
      const [a, b] = LANGKAH[k], ayun = (k === "jalan" ? 24 : 58) * jalan * sin(f);
      kaki = [f, f + PI].map((q) => [a * jalan * sin(q), b * jalan * max(0, cos(q)) ** 1.4]);
      lengan = [-ayun, ayun];
      condong = (k === "jalan" ? 2 : 9) * jalan;
      angguk = 1.6 * sin(f * 2);
      oleng = (k === "jalan" ? 4.5 : 2.5) * jalan * sin(f);
    } else if (k === "diseret" || k === "jatuh") {
      kaki = [0, 2.6].map((q) => [16 * sin(t * 11 + q), 24 + 20 * sin(t * 11 + q + 1)]);
      lengan = [95 + 14 * sin(t * 13), 95 - 14 * sin(t * 13)];
    } else if (k === "loncat") [kaki, lengan] = this.vz > 0 ? [[[20, 10], [-24, 40]], [150, 150]] : [[[34, 50], [20, 40]], [110, 110]];
    else if (k === "panjat") {
      kaki = [0, PI].map((q) => [26 + 22 * sin(f + q), 46 + 26 * sin(f + q + .8)]);
      lengan = [128 + 26 * sin(f), 128 - 26 * sin(f)];
      condong = 13;
    } else if (k === "gantung" || k === "gelantung") {
      kaki = [0, 1.9].map((q) => [20 * sin(t * 3.4 + q), 16 + 14 * sin(t * 3.4 + q - .8)]);
      lengan = k === "gantung" ? [118, 118] : this.dinding < 0 ? [118, 24] : [24, 118];
    } else if (k === "intip") {
      if (this.tempat[0] === "samping") oleng = 22 * this.tempat[2] * (1 - halus((this.geseran - BUJUR.intip) / 90)) * halus((this.geseran - BUJUR.sembunyi) / 60);
      lengan = [40, 40];
    } else if (k === "tepi") {
      kaki = [0, 2.4].map((q) => [30 + 16 * sin(t * 2.6 + q), 14 + 16 * sin(t * 2.6 + q - .7)]);
      lengan = [44 + 2 * napas, 44 + 2 * napas];
    } else if (t - this.tendang < .45) {
      const u = sin((PI * (t - this.tendang)) / .45), ayun = [62 * u, 14 * u];
      kaki = this.arah < 0 ? [ayun, [0, 0]] : [[0, 0], ayun];
      lengan = [60 * u + 14, 60 * u + 14];
    } else if (t - this.hentak < 1.1) {
      const h = sin((t - this.hentak) * 22);
      kaki = [h, -h].map((q) => [24 * max(0, q), 50 * max(0, q)]);
      lengan = [34 + 6 * h, 34 - 6 * h];
    } else if (this.diUdara) [kaki, lengan] = [[[14, 34], [-10, 20]], [70, 70]];
    else if (this.nama === "kesal") lengan = [30, 30];
    else if ((this.nama === "tertawa" || this.nama === "senyum") && this.sibuk) lengan = [26 + 12 * sin(t * 9), 26 + 12 * sin(t * 9)];
    kaki = kaki.map((q) => q.map(rad));
    if (this.pusing > t && k !== "diseret") {
      oleng = 7 * sin(t * 4.2);
      angguk = 9 * sin(t * 4.2 - .7);
    } else if (this.dielus) {
      if (this.gayaElus === "manja") angguk = 11 * jepit((this.kursor - this.x) / (60 * s), -1, 1) + 2 * sin(t * 3);
      else if (this.gayaElus === "goyang") {
        oleng = 5 * sin(t * 4.4);
        angguk = 4 * sin(t * 4.4 + .8);
      } else if (this.gayaElus !== "tolak") angguk = 5 * sin(t * 5) + 3;
    } else if (this.kegiatan === "musik" && !this.mauTidur) {
      angguk = 5.5 * sin(t * 5.2);
      oleng = 2.5 * sin(t * 2.6);
    }
    if (this.pose === "berdiri" && !["diseret", "jatuh", "loncat", "panjat", "gantung", "gelantung"].includes(k)) {
      turun = PAHA + 23 - max(...kaki.flatMap(([a, b]) => TELAPAK.map(([x, y]) => PAHA * cos(a) + y * cos(a - b) - (k in LANGKAH ? x * sin(a - b) : 0))));
      if (k === "lari") turun -= 12 * abs(sin(f + .6)) * jalan;
    }

    if (t > this.kedip[1]) this.kedip = [t, t + (this.acak.random() > .85 ? .3 : this.acak.uniform(1.8, 5))];
    const u = t - this.kedip[0], kedip = halus(u / .06) * (1 - halus((u - .11) / .1));
    this.pejam += ((this.mauTidur ? 1 : 0) - this.pejam) * (1 - exp(-dt * 4));
    let rambut = 4 * sin(t * 1.4) - this.hadap * (!(k in LANGKAH) ? 0 : k === "jalan" ? 8 : 34) * jalan;
    if (k in LANGKAH) rambut += (k === "jalan" ? 5 : 9) * sin(f * 2 - .9);
    else if (k === "diseret" || k === "jatuh") rambut += 9 * sin(t * 7) - this.tarik * 5;
    let raut = this.pusing > t && k !== "diseret" ? "pusing" : this.dielus && k !== "diseret" ? (this.gayaElus === "tolak" ? "kesal" : "elus") : this.ngambek > t ? "kesal" : this.nama;
    if (raut === "netral" && !this.sibuk) {
      if (this.hati < -.35) raut = "kesal";
      else if (this.hati > .35 || this.bola || this.kegiatan === "musik" || this.kegiatan === "boneka") raut = "senyum";
    }
    let klip = null, genggam = [];
    if (k === "intip") {
      const [jenis, , arah, garis] = this.tempat;
      const pegang = this.tahap === "keluar" ? 0 : halus((this.geseran - (jenis === "atas" ? LINTANG : BUJUR).sembunyi * .55) / 50);
      klip = jenis === "atas" ? [0, garis - this.z] : [arah, garis - this.x];
      if (pegang > .1) genggam = jenis === "atas" ? [-96, 96].map((x) => [x * s, garis - this.z, 0, pegang]) : [[garis - this.x, 118 * s, (arah * PI) / 2, pegang]];
    } else if (k === "gantung" && t - this.sejak > .2) genggam = [-92, 92].map((x) => [x * s, this.dasar - this.z, 0, 1]);
    else if (k === "panjat") genggam = [0, PI].map((q) => [tepi - this.x - this.dinding * 4 * s, (150 + 42 * sin(f + q)) * s, (-this.dinding * PI) / 2, 1]);
    else if (k === "gelantung") genggam = [[tepi - this.x - this.dinding * 4 * s, GENGGAM * .72 * s, (-this.dinding * PI) / 2, 1]];
    return {
      pose: this.pose, raut, bintang: raut === "pusing" ? t * 3 : null, hadap: this.hadap, lihat: this.lihat, kaki, lengan: lengan.map(rad), samping: k in LANGKAH, turun,
      condong: rad(condong * this.hadap + oleng), versi: Math.floor(t * (this.mauTidur ? 3 : 6)) % 3, angguk: rad(angguk + 4 * this.pejam + (k === "meja" ? 14 : 0)), napas,
      gepeng: p[0] + this.mulut * .02,
      putar: k === "diseret" || k === "jatuh" || (this.alas && this.goyah > 1) ? rad(jepit(this.tarik * 3.2, -32, 32)) : k === "gantung" || k === "gelantung" ? rad(5 * sin(t * 1.9)) : 0,
      mulut: this.mulut, pejam: max(kedip, this.pejam), tidur: this.pejam > .6, rambut, kegiatan: this.kegiatan, barang: this.barang, minum, waktu: t - this.sejak, klip, genggam,
    };
  }
}

// --- bola -------------------------------------------------------------------
export const RAIH = 105;
export class Bola {
  constructor(x, z, skala = 1) { Object.assign(this, { x, z, skala, vx: 0, vz: 0, putar: 0, dipegang: false, sepi: 0 }); }
  get jari() { return 36 * this.skala; }
  pegang(x, z) { Object.assign(this, { x, z: max(0, z), vx: 0, vz: 0, dipegang: true, sepi: 0 }); }
  lempar(vx, vz) {
    const s = 3200 * this.skala;
    Object.assign(this, { vx: jepit(vx, -s, s), vz: jepit(vz, -s, s), dipegang: false, sepi: 0 });
  }
  tendang(arah, kuat = 1) {
    this.vx = arah * 620 * kuat * this.skala;
    this.vz = 1050 * kuat * this.skala;
  }
  langkah(dt, kiri, kanan, langit = 0) {
    if (this.dipegang) return;
    this.sepi += dt;
    const s = this.skala, r = this.jari;
    if (this.z > 0 || this.vz) {
      this.vz -= 2600 * s * dt;
      this.z += this.vz * dt;
      if (this.z <= 0) {
        this.z = 0;
        this.vz = this.vz < -160 * s ? -this.vz * .68 : 0;
        this.vx *= .9;
      }
      if (langit && this.z > langit - 2 * r && this.vz > 0) {
        this.z = langit - 2 * r;
        this.vz *= -.68;
      }
    } else {
      this.vx *= exp(-dt * 1.1);
      if (abs(this.vx) < 12 * s) this.vx = 0;
    }
    this.x += this.vx * dt;
    if (this.x < kiri + r || this.x > kanan - r) {
      this.x = jepit(this.x, kiri + r, kanan - r);
      this.vx *= -.68;
    }
    this.putar += (this.vx * dt) / r;
  }
}

// --- gambar -----------------------------------------------------------------
const kali = ([a, b, c, d, e, f], [p, q, r, s, t, u]) => [a * p + c * q, b * p + d * q, a * r + c * s, b * r + d * s, a * t + c * u + e, b * t + d * u + f];
const taruh = (x, y, putar = 0, sx = 1, sy = 1) => {
  const c = cos(putar), s = sin(putar);
  return [c * sx, s * sx, -s * sy, c * sy, x, y];
};
const TITIK = `#version 300 es
in vec2 a; out vec2 uv, diWajah;
uniform vec4 potong; uniform vec2 pegang, lembar, layar; uniform float satuan;
uniform mat3x2 m; uniform vec3 lentur; uniform vec4 toleh; uniform vec2 tekuk; uniform vec3 muka;
void main(){
  uv = (potong.xy + a*potong.zw) / lembar;
  vec2 q = pegang + a*potong.zw/satuan;
  diWajah = muka.z > 0. ? (q*vec2(1., muka.z) + muka.xy + vec2(0., 82.))/vec2(96., 82.) : vec2(0.);
  float x = q.x;
  q.x += toleh.x * (1. - smoothstep(toleh.y, toleh.z, abs(x))) * smoothstep(toleh.w, toleh.w + 60., q.y);
  float w = smoothstep(lentur.y, lentur.z, q.y);
  q.x += lentur.x * w; q.y -= abs(lentur.x) * w * .22;
  float s = tekuk.x * smoothstep(-8., 8., q.y - tekuk.y), c = cos(s); s = sin(s);
  q = vec2(q.x*c - (q.y - tekuk.y)*s, tekuk.y + q.x*s + (q.y - tekuk.y)*c);
  gl_Position = vec4((m * vec3(q, 1.))/layar*2. - 1., 0., 1.);
}`;
const WARNA = `#version 300 es
precision highp float;
in vec2 uv, diWajah; out vec4 h; uniform sampler2D g;
void main(){
  vec2 w = pow(abs(diWajah), vec2(2.5));
  h = texture(g, uv) * (1. - smoothstep(.95, 1.03, w.x + w.y));
}`;

class Kanvas {
  constructor(kanvas, lembar, data) {
    const gl = (this.gl = kanvas.getContext("webgl2", { alpha: true, antialias: true, premultipliedAlpha: true }));
    if (!gl) throw new Error("WebGL2 tidak tersedia");
    this.kanvas = kanvas;
    this.data = data;
    const p = gl.createProgram();
    for (const [jenis, kode] of [[gl.VERTEX_SHADER, TITIK], [gl.FRAGMENT_SHADER, WARNA]]) {
      const s = gl.createShader(jenis);
      gl.shaderSource(s, kode);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(s));
      gl.attachShader(p, s);
    }
    gl.linkProgram(p);
    gl.useProgram(p);
    this.u = Object.fromEntries(["potong", "pegang", "lembar", "layar", "satuan", "m", "lentur", "toleh", "tekuk", "muka"].map((n) => [n, gl.getUniformLocation(p, n)]));
    const jala = [];
    for (let i = 0; i < 12; i++) for (let j = 0; j < 16; j++) for (const [u, w] of [[0, 0], [1, 0], [0, 1], [1, 0], [1, 1], [0, 1]]) jala.push((i + u) / 12, (j + w) / 16);
    this.banyak = jala.length / 2;
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(jala), gl.STATIC_DRAW);
    const a = gl.getAttribLocation(p, "a");
    gl.enableVertexAttribArray(a);
    gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, lembar);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAX_LEVEL, 2);
    gl.generateMipmap(gl.TEXTURE_2D);
    for (const [n, v] of [["MIN_FILTER", "LINEAR_MIPMAP_LINEAR"], ["MAG_FILTER", "LINEAR"], ["WRAP_S", "CLAMP_TO_EDGE"], ["WRAP_T", "CLAMP_TO_EDGE"]]) gl.texParameteri(gl.TEXTURE_2D, gl[`TEXTURE_${n}`], gl[v]);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.uniform2f(this.u.lembar, lembar.naturalWidth ?? lembar.width, lembar.naturalHeight ?? lembar.height);
    gl.uniform1f(this.u.satuan, data.satuan);
  }

  ukur(lebar, tinggi, badan, pijak, rapat) {
    Object.assign(this.kanvas, { width: Math.round(lebar * rapat), height: Math.round(tinggi * rapat) });
    this.skala = (badan / TINGGI) * rapat;
    this.rapat = rapat;
    this.pijak = pijak * rapat;
    this.gl.viewport(0, 0, this.kanvas.width, this.kanvas.height);
    this.gl.uniform2f(this.u.layar, this.kanvas.width, this.kanvas.height);
  }

  bagian(nama, m, { lentur = [0, 0, 1], toleh = [0, 0, 1, 0], tekuk = [0, 0], muka = [0, 0, 0] } = {}) {
    const gl = this.gl, u = this.u, [x, y, l, t, px, py] = this.data.bagian[nama];
    gl.uniform4f(u.potong, x, y + this.versi * this.data.tinggi_versi, l, t);
    gl.uniform2f(u.pegang, px, py);
    gl.uniformMatrix3x2fv(u.m, false, m);
    gl.uniform3f(u.lentur, ...lentur);
    gl.uniform4f(u.toleh, ...toleh);
    gl.uniform2f(u.tekuk, ...tekuk);
    gl.uniform3f(u.muka, ...muka);
    gl.drawArrays(gl.TRIANGLES, 0, this.banyak);
  }

  gambar(d) {
    const gl = this.gl, B = (n, m, o) => this.bagian(n, m, o), { width: L, height: T } = this.kanvas;
    gl.disable(gl.SCISSOR_TEST);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    this.versi = d.versi;
    const s = this.skala, g = d.gepeng, h = d.hadap, pose = d.pose, rendah = TURUN[pose], n = d.napas;
    let dunia = kali([s * (1 + g * .6), 0, 0, -s * (1 - g), L / 2, this.pijak], taruh(0, -330, d.putar));
    dunia = kali(dunia, taruh(-200, 330 - LANTAI + d.turun));
    if (d.klip) {
      const [arah, jarak] = d.klip, x = jepit(Math.round(L / 2 + jarak * this.rapat), 0, L), y = jepit(Math.round(this.pijak + jarak * this.rapat), 0, T);
      gl.enable(gl.SCISSOR_TEST);
      if (!arah) gl.scissor(0, y, L, T - y);
      else if (arah > 0) gl.scissor(x, 0, L - x, T);
      else gl.scissor(0, 0, x, T);
    }
    const pinggang = kali(dunia, taruh(200, 372 + rendah, d.condong, 1 - .08 * abs(h), 1 + .012 * n));
    const batang = kali(pinggang, taruh(-200, -372));
    const leher = kali(kali(dunia, taruh(200, 372 + rendah, d.condong)), taruh(0, -72 - .9 * n - d.mulut * 2, d.angguk - d.condong * .5 + h * .02));
    const depan = h * 14;
    if (pose === "rebah") B("rambut_rebah", kali(dunia, taruh(200, LANTAI, 0, 1, 1 + .015 * n)));
    else B("belakang", kali(leher, taruh(-h * 7, 3, 0, 1, pose === "meja" ? .6 : 1)), { lentur: [d.rambut, -90, 85] });
    const samping = d.samping, angin = h >= 0 ? 1 : -1, [aDekat, aJauh] = d.lengan, kakiUrut = [[1, d.kaki[1]], [-1, d.kaki[0]]];
    if (pose === "berdiri") {
      const jarak = samping ? [8, 9] : [14, 14];
      if (samping) B("lengan_jauh", kali(batang, taruh(200 + 25 * angin, 307, -aJauh * angin, angin)));
      for (const [sisi, [a, b]] of kakiUrut) {
        const x = 200 + sisi * (sisi < 0 ? jarak[0] : jarak[1]) * (samping ? angin : 1);
        B(samping && sisi > 0 ? "kaki_jauh" : "kaki", kali(dunia, kali(taruh(x, 372, 0, samping ? angin : sisi), taruh(0, 0, -a))), { tekuk: [b, PAHA] });
      }
    } else if (pose === "tepi") for (const [sisi, [a, b]] of kakiUrut) B("kaki", kali(dunia, kali(taruh(200 + sisi * 20, 404, 0, sisi), taruh(0, 0, -a))), { tekuk: [b, PAHA] });
    if (pose === "meja") {
      B("badan", kali(dunia, taruh(200, 382, 0, 1, 1 + .012 * n)));
      B("meja", kali(dunia, taruh(200, LANTAI)));
      B("lengan_meja", kali(dunia, taruh(200, LANTAI)));
    } else if (pose !== "rebah") B("badan", pinggang, { toleh: [depan * .6, 14, 46, -200] });
    if (pose === "berdiri" && samping) B("lengan", kali(batang, taruh(200 - 26 * angin, 307, -aDekat * angin, angin)));
    else if (pose === "berdiri" || (pose === "tepi" && d.kegiatan !== "buku" && d.kegiatan !== "teh"))
      for (const [sisi, a] of [[-1, aDekat], [1, aJauh]]) B("lengan", kali(batang, taruh(200 + sisi * 30, 307, -a * sisi, -sisi)));
    else if (pose === "duduk") B("kaki_duduk", kali(dunia, taruh(200, LANTAI)));
    const kerja = d.kegiatan, ada = d.barang, w = d.waktu;
    if (kerja === "boneka" || (pose === "duduk" && !kerja)) {
      const naik = max(0, sin(w * 1.3)) ** 3;
      B("kucing", kali(pinggang, taruh(0, -13 * naik, rad(7 * sin(w * 7) * naik))));
    } else if (kerja === "buku") {
      B("buku", kali(pinggang, taruh(0, 0, 0, ada, ada)));
      const balik = ((w % 7) - 5.6) / .9;
      if (balik > 0 && balik < 1) B("halaman", kali(pinggang, taruh(0, -46, 0, cos(balik * PI), 1)));
    } else if (kerja === "musik" && pose === "duduk") B("pangku", pinggang);
    B("wajah", leher);
    const [lx, ly] = d.lihat, dx = depan + lx, { raut, pejam } = d;
    let nama, y, sy;
    if (pejam > .55 && !["tertawa", "elus", "pusing"].includes(raut)) [nama, y, sy] = ["muka_tutup", -60 + ly, 1];
    else [nama, y, sy] = [`muka_${raut}`, -60 + ly + 5 * pejam, raut === "elus" || raut === "pusing" ? 1 : 1 - .5 * pejam];
    B(nama, kali(leher, taruh(dx, y, 0, 1, sy)), { muka: [dx, y, sy] });
    if (d.mulut > .08) B("mulut_buka", kali(leher, taruh(dx * 1.15, -32 + ly, 0, .7 + .3 * d.mulut, .35 + .75 * d.mulut)));
    else B(d.tidur ? "mulut_tidur" : `mulut_${raut}`, kali(leher, taruh(dx * 1.15, -32 + ly)));
    B("poni", leher, { lentur: [d.rambut * .3, -80, 45], toleh: [depan * .6, 60, 84, -180] });
    if (kerja === "teh") {
      B("cangkir", kali(pinggang, taruh(0, -34 * d.minum, 0, ada, ada)));
      if (d.minum < .1) B("uap", kali(pinggang, taruh(3 * sin(w * 2), -66 - 5 * sin(w * 1.3), 0, ada, ada)));
    } else if (kerja === "musik") {
      B("kuping", kali(leher, taruh(0, 0, 0, 2 - ada, 2 - ada)));
      for (const i of [0, 1]) {
        const u = (w * .45 + i * .5) % 1, besar = ada * sin(PI * u) ** .5 * 1.25;
        B("nada", kali(leher, taruh((1 - 2 * i) * (128 + 10 * sin(w * 3 + i)), -110 - 90 * u, .2 * sin(w * 3 + i), besar, besar)));
      }
    }
    if (pose === "meja") B("cangkir_meja", kali(dunia, taruh(200, LANTAI)));
    if (d.bintang !== null)
      for (let i = 0; i < 3; i++) {
        const u = d.bintang + i * 2.094, b = .8 + .25 * sin(u);
        if (sin(u) > -.35) B("bintang", kali(leher, taruh(118 * cos(u), -196 + 24 * sin(u), u, b, b)));
      }
    if (pose === "rebah") B("lengan_rebah", kali(dunia, taruh(200, LANTAI)));
    gl.disable(gl.SCISSOR_TEST);
    for (const [x, y, a, besar] of d.genggam) B("genggam", kali([s, 0, 0, -s, L / 2 + x * this.rapat, this.pijak + y * this.rapat], taruh(0, 0, a, besar, besar)));
  }
}

// --- hidup di halaman ---------------------------------------------------------
const GAYA = `.tsumii-web{position:fixed;inset:0;z-index:7;overflow:hidden;pointer-events:none}
.tsumii-web>*{position:absolute;left:0;top:0;will-change:transform}
.tsumii-web .badan,.tsumii-web .bola{pointer-events:auto;touch-action:none;cursor:grab;-webkit-user-select:none;user-select:none;-webkit-tap-highlight-color:transparent}
.tsumii-web .badan:active,.tsumii-web .bola:active{cursor:grabbing}
.tsumii-web .balon{max-width:min(260px,calc(100vw - 24px));padding:8px 14px 9px;border:2.5px solid #3b1626;border-radius:16px;background:#fffaf5;color:#3b1626;font:600 15px/1.35 system-ui,sans-serif;text-align:center;text-wrap:balance;opacity:0;transition:opacity .15s}
.tsumii-web .balon small{display:block;margin-top:2px;font-weight:400;font-size:12px;color:#6b4a5c}
.tsumii-web .balon.tampak{opacity:1}`;

/** Elusan: kursor bolak-balik di atas kepala. Aturannya sama dengan saga/sentuh.py. */
class Sentuhan {
  constructor() { Object.assign(this, { balikan: [], klikLalu: [], ujung: null, arah: 0, terakhir: -9, dielus: false }); }
  kursor(t, diKepala, x) {
    if (this.dielus && t - this.terakhir > .8) this.dielus = false;
    if (!diKepala) {
      this.ujung = null;
      this.arah = 0;
      this.balikan = [];
      return false;
    }
    if (this.ujung === null) this.ujung = x;
    else if (abs(x - this.ujung) >= 10) {
      const arah = x > this.ujung ? 1 : -1;
      if (this.arah && arah !== this.arah) this.balikan.push(t);
      this.arah = arah;
      this.ujung = x;
      if (this.dielus) this.terakhir = t;
    } else if (this.arah && (x - this.ujung) * this.arah > 0) this.ujung = x;
    this.balikan = this.balikan.filter((q) => t - q <= 1.6);
    return this.balikan.length >= 3 && !this.dielus && this.mulai(t);
  }
  mulai(t, lama = 0) {
    this.dielus = true;
    this.terakhir = t + lama;
    return true;
  }
  klik(t) {
    this.klikLalu = [...this.klikLalu.filter((q) => t - q <= 2.5), t];
    if (this.klikLalu.length < 4) return false;
    this.klikLalu = [];
    return true;
  }
}

const muatGambar = async (src) => {
  const im = new Image();
  im.src = src;
  await im.decode();
  return im;
};

/** Lepaskan Tsumii di halaman. pijakan() mengembalikan elemen yang bisa dia naiki. */
export async function pasangChibi({ dasar = "", bahasa = "id", pijakan = () => [], atas = 0, tenang = false, saatPulang = () => {} } = {}) {
  const [lembar, data, kata] = await Promise.all([muatGambar(`${dasar}chibi.webp`), fetch(`${dasar}chibi.json`).then((r) => r.json()), fetch(`${dasar}suara/suara.json`).then((r) => r.json())]);
  const akar = document.createElement("div");
  akar.className = "tsumii-web";
  akar.setAttribute("aria-hidden", "true");
  akar.innerHTML = `<style>${GAYA}</style><canvas></canvas><div class="badan"></div><div class="balon"><span></span><small lang="ja"></small></div>`;
  const [, kanvas, badanEl, balon] = akar.children, [balonTeks, balonAsli] = balon.children;
  const K = new Kanvas(kanvas, lembar, data);
  document.body.append(akar);

  const g = new GerakChibi(), sentuhan = new Sentuhan();
  g.guncang = Infinity;                 // menggulir halaman tidak menjatuhkannya; keluar layar baru jatuh
  g.tetap = tenang;
  let W, H, badan, lebar, tinggi, pijak, hidup = true, lalu = performance.now(), cek = 0, kotakAlas = null, seret = null, kursor = null, gerakTerakhir = lalu, putaran = 0;
  let bicara = null, seruanPada = -9, kalimatLalu = null, bola = null, bolaEl = null, bolaVersi = -1, jejak = [], bunyi = false, audio = null;
  const detik = () => performance.now() / 1000;

  function ukur() {
    W = document.documentElement.clientWidth;
    H = window.innerHeight;
    badan = Math.round(jepit(H * .19, 112, 160));
    lebar = Math.round(badan * 1.9);
    tinggi = Math.round(badan * 1.75);
    pijak = Math.round(badan * .2);
    const rapat = min(2, window.devicePixelRatio || 1);
    K.ukur(lebar, tinggi, badan, pijak, rapat);
    kanvas.style.cssText = `width:${lebar}px;height:${tinggi}px`;
    badanEl.style.cssText = `width:${Math.round(badan * .72)}px;height:${Math.round(badan * .98)}px`;
    g.skala = badan / TINGGI;
    g.lantai = [badan * .42, W - badan * .42];
    g.langit = H;
    if (!["intip", "panjat", "gelantung"].includes(g.keadaan)) g.x = jepit(g.x, ...g.lantai);
    else if (g.keadaan !== "intip") g.jatuhkan(g.z);
    if (bola) bola.skala = g.skala;
  }

  // Elemen halaman sebagai "jendela": tepi atasnya bisa dipijak, sisinya bisa dipakai bersembunyi.
  function kotak(el) {
    const r = el.getBoundingClientRect();
    return r.width ? [r.left, r.top, r.right, r.bottom] : null;
  }
  function lihatHalaman(t, dt) {
    if (g.alas) {
      const el = g.alas[0], k = kotak(el), lama = kotakAlas?.[0] === el ? kotakAlas[1] : k;
      kotakAlas = [el, k];
      if (!k) g.terpeleset();
      else {
        g.ikut(k[0] - lama[0], lama[1] - k[1], dt);
        if (g.alas[3] < 4 || g.alas[3] > H - badan * .35) g.terpeleset();       // terbawa sampai keluar layar
      }
    }
    if (t - cek < (g.alas || g.tempat || g.diUdara ? .12 : .5)) return;
    cek = t;
    const atap = [], sisi = [];
    for (const el of pijakan()) {
      const k = kotak(el);
      if (!k) continue;
      const [l, a, r, b] = k, z = H - a;
      if (r - l > badan * 1.2 && ((z > badan * .8 && z < H - badan * 1.02 - atas) || g.alas?.[0] === el)) atap.push([el, max(l, 0), min(r, W), z]);
      if (z > badan * .9 && b > H - 6) {
        if (l > badan * 1.1) sisi.push([el, -1, l]);
        if (r < W - badan * 1.1) sisi.push([el, 1, r]);
      }
    }
    g.sisi = sisi;
    g.perbaruiAtap(atap);
  }

  function seru(apa, paksa = false) {
    const t = detik(), pilihan = kata.kalimat.filter((q) => q.apa === apa);
    if (!pilihan.length || (!paksa && (bicara || t - seruanPada < 3))) return;
    const lain = pilihan.filter((q) => q !== kalimatLalu), q = acakBiasa.choice(lain.length ? lain : pilihan);
    diam();
    seruanPada = t;
    kalimatLalu = q;
    bicara = { sampai: t + 1.1 + q[bahasa].length * .055, keras: null };
    g.sibuk = true;
    balonTeks.textContent = q[bahasa];
    balonAsli.textContent = q.ja;
    balon.classList.add("tampak");
    g.ekspresi(q.raut, true);
    if (bunyi && audio) putar(q, bicara);
  }
  async function putar(q, ini) {
    try {
      q.isi ??= fetch(`${dasar}suara/${q.berkas}`).then((r) => r.arrayBuffer()).then((b) => audio.decodeAudioData(b));
      const isi = await q.isi;
      if (bicara !== ini) return;
      const sumber = audio.createBufferSource(), analisis = audio.createAnalyser();
      analisis.fftSize = 512;
      sumber.buffer = isi;
      sumber.connect(analisis).connect(audio.destination);
      sumber.start();
      const n = new Float32Array(512);
      ini.keras = () => {
        analisis.getFloatTimeDomainData(n);
        return sqrt(n.reduce((a, v) => a + v * v, 0) / n.length);
      };
      ini.sumber = sumber;
      ini.sampai = detik() + isi.duration + .5;
    } catch { /* tanpa suara, teksnya tetap terbaca */ }
  }
  function diam() {
    bicara?.sumber?.stop();
    bicara = null;
    g.sibuk = false;
    g.ekspresi("netral");
    balon.classList.remove("tampak");
  }

  // sentuhan
  const kepala = () => (TINGGI - TURUN[g.pose]) * g.skala;
  const diKepala = (x, y) => abs(x - g.x) < badan * .34 && H - y - g.z < kepala() && H - y - g.z > kepala() - badan * .5;
  function elus(lama = 0) {
    const t = detik();
    if (lama) sentuhan.mulai(t, lama);
    g.dielus = true;
    const tolak = g.mulaiDielus() === "tolak";
    g.ekspresi(tolak ? "kesal" : "malu");
    seru(tolak ? "tolak" : "elus");
  }
  function selesaiSeret(e) {
    const [a, b] = [jejak[0], jejak.at(-1)];
    const laju = b && b[0] - a[0] > .02 && detik() - b[0] < .1 ? [(b[1] - a[1]) / (b[0] - a[0]), (a[2] - b[2]) / (b[0] - a[0])] : [0, 0];
    jejak = [];
    return laju;
  }
  const catat = (e) => (jejak = [...jejak.filter((q) => detik() - q[0] < .1), [detik(), e.clientX, e.clientY]]);
  badanEl.addEventListener("pointerdown", (e) => {
    if (e.button) return;
    badanEl.setPointerCapture(e.pointerId);
    seret = { x: e.clientX, y: e.clientY, gx: g.x, gz: g.z, sudah: false, lalu: e.clientX };
    jejak = [];
    catat(e);
  });
  badanEl.addEventListener("pointermove", (e) => {
    if (!seret) return;
    if (!seret.sudah && hypot(e.clientX - seret.x, e.clientY - seret.y) < 6) return;
    if (!seret.sudah) g.ekspresi("kaget");
    seret.sudah = true;
    g.seret(seret.gx + e.clientX - seret.x, min(seret.gz + seret.y - e.clientY, H - badan * .9));
    g.tarik = jepit(g.tarik + (e.clientX - seret.lalu) * .12, -8, 8);
    seret.lalu = e.clientX;
    catat(e);
  });
  const lepas = (e) => {
    if (!seret) return;
    const { sudah } = seret;
    seret = null;
    if (sudah) {
      const [vx] = selesaiSeret(e);
      g.jatuhkan(g.z, jepit(vx, -1800, 1800));
      g.ekspresi("kesal");
    } else if (e.type === "pointerup" && sentuhan.klik(detik())) {
      g.goda();
      seru("goda", true);
    } else if (e.type === "pointerup") {
      if (diKepala(e.clientX, e.clientY)) elus(2.2);
      else seru("panggil");
    }
  };
  for (const n of ["pointerup", "pointercancel"]) badanEl.addEventListener(n, lepas);
  const gerakKursor = (e) => {
    gerakTerakhir = performance.now();
    kursor = [e.clientX, e.clientY, e.pointerType];
  };
  const usik = () => (gerakTerakhir = performance.now());
  window.addEventListener("pointermove", gerakKursor, { passive: true });
  window.addEventListener("scroll", usik, { passive: true });
  window.addEventListener("resize", ukur);
  kanvas.addEventListener("webglcontextlost", () => pulang());

  // bola
  function simpanBola() {
    bolaEl?.remove();
    bola = bolaEl = g.bola = null;
  }
  function lemparBola() {
    if (bola) return simpanBola();
    bola = g.bola = new Bola(jepit(g.x + badan * .8 * (g.x < W / 2 ? 1 : -1), 40, W - 40), H * .5, g.skala);
    const sisi = Math.ceil(bola.jari * 2) + 4, rapat = min(2, window.devicePixelRatio || 1);
    bolaEl = Object.assign(document.createElement("canvas"), { className: "bola", width: sisi * rapat, height: sisi * rapat });
    bolaEl.style.cssText = `width:${sisi}px;height:${sisi}px`;
    akar.append(bolaEl);
    bolaVersi = -1;
    const genggam = (e) => {
      if (e.type === "pointerdown") {
        bolaEl.setPointerCapture(e.pointerId);
        jejak = [];
      } else if (!bola?.dipegang) return;
      catat(e);
      bola.pegang(jepit(e.clientX, 20, W - 20), H - e.clientY - bola.jari);
    };
    bolaEl.addEventListener("pointerdown", genggam);
    bolaEl.addEventListener("pointermove", genggam);
    for (const n of ["pointerup", "pointercancel"]) bolaEl.addEventListener(n, (e) => bola?.dipegang && bola.lempar(...selesaiSeret(e)));
    seru("bola", true);
  }
  function gambarBola(dt) {
    bola.langkah(dt, g.lantai[0] - RAIH * bola.skala, g.lantai[1] + RAIH * bola.skala, H);
    const r = bola.jari, sisi = parseFloat(bolaEl.style.width);
    if (K.versi !== bolaVersi) {
      bolaVersi = K.versi;
      const c = bolaEl.getContext("2d"), [x, y, l, t] = data.bagian.bola;
      c.clearRect(0, 0, bolaEl.width, bolaEl.height);
      c.drawImage(lembar, x, y + bolaVersi * data.tinggi_versi, l, t, 0, 0, bolaEl.width, bolaEl.height);
    }
    bolaEl.style.transform = `translate(${bola.x - sisi / 2}px,${H - bola.z - r - sisi / 2}px) rotate(${bola.putar}rad)`;
    if (bola.sepi > 40) {
      simpanBola();
      seru("bola_selesai", true);
    }
  }

  function detak(kini) {
    if (!hidup) return;
    requestAnimationFrame(detak);
    const tenangSaja = !seret && !bola && !g.diUdara && ["diam", "duduk", "tepi", "rebah", "meja"].includes(g.keadaan) && !g.alas;
    if (tenangSaja && ++putaran % 2) return;            // duduk diam cukup separuh gambar per detik
    const dt = min((kini - lalu) / 1000, .05), t = kini / 1000;
    lalu = kini;
    if (kursor) {
      [g.kursor, g.kursorZ] = [kursor[0], H - kursor[1]];
      g.pandang = [jepit((kursor[0] - g.x) / (W * .3), -1, 1), jepit((kursor[1] - (H - g.z - badan * .6)) / (H * .4), -1, 1)];
      const mulai = sentuhan.kursor(t, kursor[2] === "mouse" && !seret && diKepala(kursor[0], kursor[1]), kursor[0]);
      if (mulai) elus();
    } else g.kursor = g.x;
    if (sentuhan.dielus && t > sentuhan.terakhir + .8) sentuhan.dielus = false;
    if (g.dielus && !sentuhan.dielus && !bicara) g.ekspresi("netral");
    g.dielus = sentuhan.dielus;
    g.mauTidur = kini - gerakTerakhir > 60000 && !bicara && !bola;
    g.ditinggal = kini - gerakTerakhir > 30000;
    if (!seret) g.tarik *= exp(-dt * 6);
    lihatHalaman(t, dt);
    for (const apa of g.kejadianBaru()) seru(apa);
    let tuju = 0;
    if (bicara) {
      if (t > bicara.sampai) diam();
      else tuju = bicara.keras ? jepit((bicara.keras() - .012) * 5.5, 0, 1) : t < bicara.sampai - .9 ? abs(sin(t * 11)) * (.45 + .4 * sin(t * 3.1)) : 0;
    }
    g.mulut += (tuju - g.mulut) * (tuju > g.mulut ? .6 : .35);
    K.gambar(g.langkah(dt));
    const rapat = K.rapat, bulat = (v) => Math.round(v * rapat) / rapat;
    kanvas.style.transform = `translate(${bulat(g.x - lebar / 2)}px,${bulat(H - g.z - tinggi + pijak)}px)`;
    badanEl.style.transform = `translate(${g.x - badan * .36}px,${H - g.z - badan * .98}px)`;
    if (bicara) {
      const l = balon.offsetWidth, b = balon.offsetHeight, puncak = H - g.z - kepala() - 10 - b;
      balon.style.transform = `translate(${jepit(g.x - l / 2, 8, W - l - 8)}px,${max(8, puncak)}px)`;
    }
    if (bola) gambarBola(dt);
  }

  function pulang() {
    if (!hidup) return;
    hidup = false;
    diam();
    akar.remove();
    audio?.close();
    window.removeEventListener("pointermove", gerakKursor);
    window.removeEventListener("scroll", usik);
    window.removeEventListener("resize", ukur);
    K.gl.getExtension("WEBGL_lose_context")?.loseContext();
    saatPulang();
  }

  ukur();
  g.x = W * .5;
  if (tenang) g.z = 0;
  else g.jatuhkan(H + badan * .2);
  setTimeout(() => hidup && seru("sapa", true), tenang ? 300 : 1500);
  requestAnimationFrame((t) => ((lalu = t), detak(t)));
  return {
    gerak: g,
    elus: () => elus(2.2),
    sembunyi: () => !g.diUdara && g.bersembunyi(acakBiasa.choice(g.tempatSembunyi())),
    lemparBola,
    adaBola: () => !!bola,
    suara(nyala) {
      bunyi = nyala;
      if (nyala) {
        audio ??= new AudioContext();
        audio.resume();
        seru("panggil", true);
      } else bicara?.sumber?.stop();
    },
    pulang,
  };
}
