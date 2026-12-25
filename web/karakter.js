// Tsumii digerakkan dari SATU ilustrasi (saga.webp): tiap titik layar dihitung
// mundur ke titik asalnya di gambar, lalu gambarnya dilenturkan di GPU.
// Koordinat memakai piksel ilustrasi asli; potongan webp mulai dari x = 300.

let EKSPRESI;    // ekspresi.json, dipakai juga oleh saga/pojok.py
const ANGKA = ["kelopak", "bawah", "alis", "tekuk", "senyum", "buka", "rona", "miring", "lirik"];

const LEBAR = 960, TINGGI = 776, KIRI = 270, ATAS = -24;   // bidang gambar, dengan ruang gerak

const TITIK = `attribute vec2 a; varying vec2 v; void main(){ v = a*.5+.5; gl_Position = vec4(a,0.,1.); }`;
let WARNA;       // karakter.glsl

const jepit = (v, a, b) => Math.min(b, Math.max(a, v));

export class Karakter {
  constructor(wadah) {
    this.kanvas = document.createElement("canvas");
    this.kanvas.width = LEBAR;
    this.kanvas.height = TINGGI;
    this.kanvas.setAttribute("role", "img");
    this.kanvas.setAttribute("aria-label", "Tsumii, gadis anime berambut hitam keunguan dan bermata emas");
    wadah.replaceChildren(this.kanvas);
    this.wadah = wadah;
    this.mulut = 0;
    this.pandang = { x: 0, y: 0 };
    this.kepala = { x: 0, y: 0 };
    this.rambut = { x: 0, v: 0 };
    this.kedip = { mulai: -9, berikut: 1.5, lama: 1 };
    this.lirikan = { x: 0, y: 0, berikut: 2 };
    this.tenang = matchMedia("(prefers-reduced-motion: reduce)").matches;
    this.lalu = 0;
    this.siap = this.muat();
  }

  async muat() {
    const ambil = (nama) => fetch(new URL(nama, import.meta.url));
    const gambar = new Image();
    gambar.src = new URL("saga.webp", import.meta.url);
    [WARNA, EKSPRESI] = await Promise.all([ambil("karakter.glsl").then((r) => r.text()),
      ambil("ekspresi.json").then((r) => r.json()), gambar.decode()]);
    this.kini = { ...EKSPRESI.netral };
    this.ekspresi(this.nama);
    const bangun = () => this.bangun(gambar);
    // Kartu grafis bisa di-reset Windows (laptop tidur, ganti GPU); bangun ulang saat kembali.
    this.kanvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); this.gl = null; });
    this.kanvas.addEventListener("webglcontextrestored", bangun);
    bangun();
  }

  bangun(gambar) {
    const gl = this.kanvas.getContext("webgl", { premultipliedAlpha: true, antialias: false });
    if (!gl) {      // tanpa WebGL: ilustrasi diam lebih baik daripada kosong
      gambar.alt = "Tsumii";
      this.wadah.replaceChildren(gambar);
      return;
    }
    const prog = gl.createProgram();
    for (const [jenis, kode] of [[gl.VERTEX_SHADER, TITIK], [gl.FRAGMENT_SHADER, WARNA]]) {
      const s = gl.createShader(jenis);
      gl.shaderSource(s, kode);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      gl.attachShader(prog, s);
    }
    gl.linkProgram(prog);
    gl.useProgram(prog);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const a = gl.getAttribLocation(prog, "a");
    gl.enableVertexAttribArray(a);
    gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, gambar);
    for (const [k, n] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR],
      [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, n);
    this.u = Object.fromEntries(["kepala", "matanya", "alisMulut", "lain", "badan", "bidang"].map((n) => [n, gl.getUniformLocation(prog, n)]));
    gl.uniform4f(this.u.bidang, KIRI, ATAS, LEBAR, TINGGI);
    this.gl = gl;
    this.gambar(this.lalu, 0);
  }

  ekspresi(nama) {
    this.nama = nama;
    if (!EKSPRESI) return;          // masih dimuat; muat() memanggil ini lagi
    const baru = EKSPRESI[nama] ?? EKSPRESI.netral;
    if (baru !== this.tuju) this.kedip.berikut = this.lalu;      // orang berkedip saat raut mukanya berganti
    this.tuju = baru;
    this.wadah.dataset.dekor = this.tuju.dekor ?? "";
  }
  lihat(x, y) { this.pandang = { x: jepit(x, -1, 1), y: jepit(y, -1, 1) }; }

  langkah(ms) {
    const t = ms / 1000, dt = jepit(t - this.lalu, 0, .05);
    this.lalu = t;
    this.gambar(t, dt);
  }

  gambar(t, dt) {
    if (!this.tuju) return;
    const k = this.kini, lembut = 1 - Math.exp(-dt * 10);
    for (const n of ANGKA) k[n] += (this.tuju[n] - k[n]) * lembut;

    // Mata bergerak lebih dulu, kepala menyusul, rambut paling akhir.
    if (t > this.lirikan.berikut)
      this.lirikan = { x: (Math.random() - .5) * .5, y: (Math.random() - .5) * .3, berikut: t + 1 + Math.random() * 3 };
    const px = jepit(this.pandang.x + this.lirikan.x + k.lirik, -1, 1), py = jepit(this.pandang.y + this.lirikan.y + k.lirik * .4, -1, 1);
    const h = this.kepala, lama = h.x, r = this.rambut, susul = 1 - Math.exp(-dt * 4);
    h.x += (this.pandang.x * 9 - k.lirik * 6 - h.x) * susul;
    h.y += (this.pandang.y * 6 - h.y) * susul;
    const gerak = this.tenang ? 0 : 1;
    const rot = k.miring + (Math.sin(t * .8) * .9 + this.pandang.x * 1.2) * gerak;
    r.v += (-r.x * 60 - r.v * 6 - (h.x - lama) * 160 - (rot - (this.rotLama ?? rot)) * 220) * dt;
    r.x = jepit(r.x + r.v * dt, -14, 14);
    this.rotLama = rot;

    // Kedip: menutup cepat, tertahan sebentar, membuka lebih pelan. Kadang dua kali, kadang lama.
    if (t > this.kedip.berikut) {
      const acak = Math.random(), sayu = this.tuju.kelopak > .3 || this.tuju.lirik > .5;
      this.kedip = { mulai: t, lama: acak < (sayu ? .5 : .12) ? 2.6 : 1, berikut: t + (acak > .82 ? .34 : 1.8 + Math.random() * 3.2) };
    }
    const u = t - this.kedip.mulai, tahan = .045 * this.kedip.lama ** 2;
    const halus = (x) => { x = jepit(x, 0, 1); return x * x * (3 - 2 * x); };
    const tutup = halus(u / .075) * (1 - halus((u - .075 - tahan) / (.15 * this.kedip.lama)));

    const gl = this.gl;
    if (!gl) return;
    const ayun = (r.x + Math.sin(t * 1.3) * 2.2) * gerak, napas = Math.sin(t * 1.9) * 2.2 * gerak;
    gl.uniform4f(this.u.kepala, h.x, h.y - this.mulut * 2 * gerak - napas * .5, rot * Math.PI / 180, ayun);
    gl.uniform4f(this.u.matanya, k.kelopak + (1 - k.kelopak) * tutup, k.bawah + (1 - k.bawah) * .1 * tutup, px * 17, py * 9);
    gl.uniform4f(this.u.alisMulut, k.alis + tutup * 5, k.tekuk, k.senyum, Math.max(k.buka, .1 + this.mulut * 1.25));
    gl.uniform2f(this.u.lain, k.rona, napas);
    gl.uniform3f(this.u.badan, Math.sin(t * .55) * 5 * gerak, 0, Math.sin(t * .55 + .4) * .012 * gerak);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
}
