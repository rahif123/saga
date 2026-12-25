// Saga digerakkan dari SATU ilustrasi (saga.webp): tiap titik layar dihitung
// mundur ke titik asalnya di gambar, lalu gambarnya dilenturkan di GPU.
// Koordinat memakai piksel ilustrasi asli; potongan webp mulai dari x = 300.

const EKSPRESI = {
  // kelopak & bawah: 0 terbuka..1 tertutup | alis: + turun | tekuk: + pangkal alis naik (cemas)
  // senyum: + sudut bibir naik | buka: mulut saat diam | miring: derajat
  netral:   { kelopak: 0,   bawah: 0,   alis: -8,  tekuk: 12, senyum: 3,   buka: .1,  rona: -.35, miring: -4, lirik: 0 },
  kesal:    { kelopak: .06, bawah: .06, alis: 9,   tekuk: -5, senyum: -9,  buka: .1,  rona: .1,   miring: 0,  lirik: 0, dekor: "kesal" },
  malu:     { kelopak: .16, bawah: .1,  alis: -4,  tekuk: 20, senyum: -4,  buka: .16, rona: 1,    miring: 3,  lirik: 1, dekor: "malu" },
  senyum:   { kelopak: .08, bawah: .26, alis: -14, tekuk: 14, senyum: 14,  buka: .1,  rona: .35,  miring: -2, lirik: 0 },
  kaget:    { kelopak: -.1, bawah: 0,   alis: -24, tekuk: 12, senyum: 0,   buka: .95, rona: 0,    miring: -5, lirik: 0, dekor: "kaget" },
  khawatir: { kelopak: .08, bawah: .04, alis: -8,  tekuk: 26, senyum: -10, buka: .12, rona: -.1,  miring: 2,  lirik: 0 },
  ngantuk:  { kelopak: .5,  bawah: .08, alis: -6,  tekuk: 14, senyum: -2,  buka: .1,  rona: -.2,  miring: 4,  lirik: 0, dekor: "ngantuk" },
};
const ANGKA = ["kelopak", "bawah", "alis", "tekuk", "senyum", "buka", "rona", "miring", "lirik"];

const LEBAR = 960, TINGGI = 776, KIRI = 270, ATAS = -24;   // bidang gambar, dengan ruang gerak

const TITIK = `attribute vec2 a; varying vec2 v; void main(){ v = a*.5+.5; gl_Position = vec4(a,0.,1.); }`;
const WARNA = `
precision highp float;
varying vec2 v;
uniform sampler2D gambar;
uniform vec4 kepala;            // geser x, geser y, putar (radian), ayun rambut
uniform vec4 matanya;           // kelopak, bawah, lirik x, lirik y
uniform vec4 alisMulut;         // alis, tekuk, senyum, buka
uniform vec2 lain;              // rona, napas

const float M = ${(15.8 * Math.PI / 180).toFixed(5)};      // kemiringan muka di ilustrasi
const vec2 P = vec2(722., 372.);

mat2 putar(float a){ float c = cos(a), s = sin(a); return mat2(c, s, -s, c); }
float bukit(vec2 d, vec2 s){ d /= s; return exp(-dot(d,d)); }
// Peta empat ruas: titik keluaran o1..o4 berasal dari s1..s4.
float ruas(float x, vec4 o, vec4 s){
  if (x <= o.x || x >= o.w) return x;
  if (x < o.y) return mix(s.x, s.y, (x-o.x)/(o.y-o.x));
  if (x < o.z) return mix(s.y, s.z, (x-o.y)/max(o.z-o.y,.01));
  return mix(s.z, s.w, (x-o.z)/(o.w-o.z));
}

float tirai = 0.;               // bagian kelopak yang baru terlihat saat mata menutup
// Satu mata. Garis bulu mata mengikuti parabola t; tinggi bukaan menyempit di kedua sudut.
vec2 mata(vec2 q, vec2 ujung, vec3 t, float tinggi){
  float s = (q.x-ujung.x)/(ujung.y-ujung.x);
  if (s <= 0. || s >= 1.) return q;
  float e = 4.*s*(1.-s), du = q.x-t.x;
  float atas = t.y + t.z*du*du + (t.x < 600. ? .19*du : 0.);
  float buka = tinggi*pow(e,.4), dasar = atas+buka;
  float tutup = clamp(matanya.x,-.12,1.);
  float dasarBaru = dasar - buka*matanya.y*(1.-max(tutup,0.));
  float atasBaru = mix(atas, dasarBaru, tutup);
  float tebal = 52., kulit = atas-tebal-44.;
  if (q.y > kulit && q.y < atasBaru-tebal) {        // kulit kelopak tertarik turun
    tirai = max(tirai, smoothstep(atas-tebal-30., atas-tebal+25., q.y)*smoothstep(.02,.3,e));
    return vec2(q.x, mix(kulit, atas-tebal, (q.y-kulit)/(atasBaru-tebal-kulit)));
  }
  if (q.y >= atasBaru-tebal && q.y < atasBaru)      // bulu mata ikut turun utuh
    return vec2(q.x, q.y-atasBaru+atas);
  if (q.y >= atasBaru && q.y < dasarBaru) {         // bola mata: hanya melirik
    float tepi = smoothstep(0.,.5,e)*smoothstep(0.,12.,q.y-atasBaru+8.);
    return q - vec2(matanya.z*tepi, matanya.w*tepi*smoothstep(0.,30.,dasarBaru-q.y));
  }
  float bawah = dasar+60.;
  if (q.y >= dasarBaru && q.y < bawah)
    return vec2(q.x, mix(dasar, bawah, (q.y-dasarBaru)/(bawah-dasarBaru)));
  return q;
}

void main(){
  vec2 p = vec2(${KIRI}., ${ATAS}.) + vec2(v.x, 1.-v.y)*vec2(${LEBAR}., ${TINGGI}.);

  // badan bernapas; kepala berputar di leher, melemah perlahan ke arah bahu
  float kep = 1.-smoothstep(455.,700.,p.y);
  p.y += lain.y*smoothstep(430.,640.,p.y);
  vec2 leher = vec2(800.,590.);
  vec2 diam = leher + putar(-kepala.z)*(p-leher) - kepala.xy;
  p = mix(p, diam, kep);
  p -= kepala.xy*.55*bukit(p-vec2(735.,400.), vec2(170.,150.));       // muka lebih dekat ke mata kita
  float ay = bukit(p-vec2(490.,480.), vec2(75.,140.)) + bukit(p-vec2(1000.,480.), vec2(85.,140.))
           + 1.7*bukit(p-vec2(700.,5.), vec2(90.,42.));
  p.x -= kepala.w*ay;

  // bingkai muka: diputar tegak, 4 satuan = 1 piksel
  vec2 d = p-P;
  vec2 q = (P + putar(M)*d - vec2(560.,270.))*4.;
  vec2 asal = q;

  // alis
  float ki = bukit(q-vec2(365.,170.), vec2(130.,62.)), ka = bukit(q-vec2(880.,172.), vec2(200.,62.));
  q.y -= ki*(alisMulut.x - alisMulut.y*clamp((q.x-365.)/110.,-1.,1.));
  q.y -= ka*(alisMulut.x + alisMulut.y*clamp((q.x-880.)/170.,-1.,1.));

  q = mata(q, vec2(236.,494.), vec3(362.,341.,.0011), 172.);
  q = mata(q, vec2(788.,1106.), vec3(948.,337.,.0017), 168.);

  // mulut: gambar aslinya terbuka, jadi "tertutup" berarti dipipihkan
  float du = q.x-630., k = alisMulut.w, gelap = 0.;
  float w = 1.-smoothstep(72.,135.,abs(du));
  if (w > 0. && q.y > 690. && q.y < 940.) {
    float lk = alisMulut.z*(min(du*du/4600.,1.6)-.35);
    float y = q.y + lk*bukit(vec2(0.,q.y-790.), vec2(1.,75.));
    float a = 766.+24.*(1.-min(k,1.)), b = a+68.*k;
    float s = ruas(y, vec4(690.,a,b,940.), vec4(690.,766.,834.,940.));
    q.y = mix(q.y, s, w);
    float lebarMulut = 1.-smoothstep(52.,68.,abs(du));
    gelap = (1.-smoothstep(.14,.4,k))*lebarMulut*(1.-smoothstep(b-a, b-a+7., abs(y-(a+b)*.5)*2.));
  }

  p += transpose2(putar(M))*((q-asal)/4.);

  vec2 uv = vec2((p.x-300.)/900., p.y/752.);
  if (uv.x < 0. || uv.x > 1. || uv.y < 0. || uv.y > 1.) { gl_FragColor = vec4(0.); return; }
  vec4 c = texture2D(gambar, uv);
  vec3 w3 = c.rgb/max(c.a,.001);
  w3 = mix(w3, vec3(.42,.17,.2), gelap*.8);

  w3 = mix(w3, vec3(.965,.80,.765), tirai*.82);

  // rona hanya di kulit, tidak di rambut
  float kulit = smoothstep(.72,.86,w3.r)*smoothstep(.03,.1,w3.r-w3.b);
  float pipi = bukit(asal-vec2(370.,595.), vec2(135.,75.)) + bukit(asal-vec2(905.,600.), vec2(165.,80.));
  if (lain.x > 0.) w3 = mix(w3, w3*vec3(1.,.74,.74), min(pipi*lain.x,1.)*kulit*.85);
  else w3 = mix(w3, vec3(.984,.862,.83), min(-pipi*lain.x,1.)*kulit*.9);
  gl_FragColor = vec4(w3*c.a, c.a);
}`.replace("void main(){", "mat2 transpose2(mat2 m){ return mat2(m[0][0], m[1][0], m[0][1], m[1][1]); }\nvoid main(){");

const jepit = (v, a, b) => Math.min(b, Math.max(a, v));

export class Karakter {
  constructor(wadah) {
    this.kanvas = document.createElement("canvas");
    this.kanvas.width = LEBAR;
    this.kanvas.height = TINGGI;
    this.kanvas.setAttribute("role", "img");
    this.kanvas.setAttribute("aria-label", "Saga, gadis anime berambut hitam keunguan dan bermata emas");
    wadah.replaceChildren(this.kanvas);
    this.wadah = wadah;
    this.kini = { ...EKSPRESI.netral };
    this.tuju = EKSPRESI.netral;
    this.mulut = 0;
    this.pandang = { x: 0, y: 0 };
    this.kepala = { x: 0, y: 0 };
    this.rambut = { x: 0, v: 0 };
    this.kedip = { mulai: -1, berikut: 1.5 };
    this.lirikan = { x: 0, y: 0, berikut: 2 };
    this.tenang = matchMedia("(prefers-reduced-motion: reduce)").matches;
    this.lalu = 0;
    this.siap = this.muat();
  }

  async muat() {
    const gambar = new Image();
    gambar.src = new URL("saga.webp", import.meta.url);
    await gambar.decode();
    const bangun = () => this.bangun(gambar);
    // Kartu grafis bisa di-reset Windows (laptop tidur, ganti GPU); bangun ulang saat kembali.
    this.kanvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); this.gl = null; });
    this.kanvas.addEventListener("webglcontextrestored", bangun);
    bangun();
  }

  bangun(gambar) {
    const gl = this.kanvas.getContext("webgl", { premultipliedAlpha: true, antialias: false });
    if (!gl) {      // tanpa WebGL: ilustrasi diam lebih baik daripada kosong
      gambar.alt = "Saga";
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
    this.u = Object.fromEntries(["kepala", "matanya", "alisMulut", "lain"].map((n) => [n, gl.getUniformLocation(prog, n)]));
    this.gl = gl;
    this.gambar(this.lalu, 0);
  }

  ekspresi(nama) {
    this.tuju = EKSPRESI[nama] ?? EKSPRESI.netral;
    this.wadah.dataset.dekor = this.tuju.dekor ?? "";
  }
  lihat(x, y) { this.pandang = { x: jepit(x, -1, 1), y: jepit(y, -1, 1) }; }

  langkah(ms) {
    const t = ms / 1000, dt = jepit(t - this.lalu, 0, .05);
    this.lalu = t;
    this.gambar(t, dt);
  }

  gambar(t, dt) {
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

    let tutup = 0;
    if (t > this.kedip.berikut) { this.kedip.mulai = t; this.kedip.berikut = t + (Math.random() < .15 ? .32 : 2 + Math.random() * 4); }
    const u = (t - this.kedip.mulai) / .2;
    if (this.kedip.mulai >= 0 && u < 1) tutup = Math.min(1, Math.sin(u * Math.PI) * 1.25);

    const gl = this.gl;
    if (!gl) return;
    const ayun = (r.x + Math.sin(t * 1.3) * 2.2) * gerak, napas = Math.sin(t * 1.9) * 2.2 * gerak;
    gl.uniform4f(this.u.kepala, h.x, h.y - this.mulut * 2 * gerak - napas * .5, rot * Math.PI / 180, ayun);
    gl.uniform4f(this.u.matanya, k.kelopak + (1 - k.kelopak) * tutup, k.bawah, px * 17, py * 9);
    gl.uniform4f(this.u.alisMulut, k.alis, k.tekuk, k.senyum, Math.max(k.buka, .1 + this.mulut * 1.25));
    gl.uniform2f(this.u.lain, k.rona, napas);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
}
