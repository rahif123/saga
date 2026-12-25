// Tsumii digerakkan dari SATU ilustrasi (saga.webp): tiap titik layar dihitung
// mundur ke titik asalnya di gambar, lalu gambarnya dilenturkan di GPU.
// Koordinat memakai piksel ilustrasi asli; potongan webp mulai dari x = 300.

const EKSPRESI = {
  // kelopak & bawah: 0 terbuka..1 tertutup | alis: + turun | tekuk: + pangkal alis naik (cemas)
  // senyum: + sudut bibir naik | buka: mulut saat diam | miring: derajat
  netral:   { kelopak: 0,   bawah: 0,   alis: -8,  tekuk: 12, senyum: 3,   buka: .1,  rona: -.35, miring: -4, lirik: 0 },
  kesal:    { kelopak: .06, bawah: .06, alis: 9,   tekuk: -5, senyum: -9,  buka: .1,  rona: .1,   miring: 0,  lirik: 0, dekor: "kesal" },
  malu:     { kelopak: .16, bawah: .1,  alis: -4,  tekuk: 20, senyum: -4,  buka: .16, rona: 1,    miring: 3,  lirik: 1, dekor: "malu" },
  senyum:   { kelopak: .08, bawah: .26, alis: -14, tekuk: 14, senyum: 14,  buka: .1,  rona: .35,  miring: -2, lirik: 0 },
  tertawa:  { kelopak: 1,   bawah: .66, alis: -18, tekuk: 14, senyum: 15,  buka: .3,  rona: .45,  miring: -3, lirik: 0 },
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

float tirai = 0.;               // kulit kelopak yang menutupi bola mata
float teduh = 0.;               // 0 di lipatan kelopak, 1 di tepi bulu mata
float garis = 0.;               // garis bulu mata saat terpejam

// Bentuk bukaan di titik x: garis atas mengikuti parabola t, tingginya menyempit di kedua sudut.
void bukaan(float x, vec2 ujung, vec3 t, float tinggi, out float e, out float atas, out float buka){
  float s = clamp((x-ujung.x)/(ujung.y-ujung.x), 0., 1.), du = x-t.x;
  e = 4.*s*(1.-s);
  atas = t.y + t.z*du*du + (t.x < 600. ? .19*du : 0.);
  buka = tinggi*pow(e,.4);
}
float ruasGaris(vec2 q, vec2 a, vec2 b, float tebal){
  vec2 d = b-a; float h = clamp(dot(q-a,d)/dot(d,d),0.,1.);
  return 1.-smoothstep(tebal*(1.-h)-1., tebal*(1.-h)+3., length(q-a-d*h));
}

vec2 mata(vec2 q, vec2 ujung, vec3 t, float tinggi){
  float tutup = clamp(matanya.x,-.12,1.), rapat = max(tutup,0.), m = smoothstep(.04,.3,tutup);
  // bulu lentik di sudut luar, hanya saat hampir terpejam
  float luar = t.x < 600. ? -1. : 1.;
  if (rapat > .5) for (int i = 0; i < 3; i++) {
    float x = mix(t.x, luar < 0. ? ujung.x : ujung.y, .52+.17*float(i)), e, at, bk;
    bukaan(x, ujung, t, tinggi, e, at, bk);
    vec2 a = vec2(x, mix(at, at+mix(bk, tinggi*(.4*e+.4), smoothstep(.45,1.,rapat))*(1.-matanya.y), tutup)-7.);
    garis = max(garis, ruasGaris(q, a, a+vec2(luar*(20.+7.*float(i)), 33.-6.*float(i)), 8.)*smoothstep(.6,.95,rapat));
  }
  if (q.x <= ujung.x || q.x >= ujung.y) return q;
  float e, atas, buka;
  bukaan(q.x, ujung, t, tinggi, e, atas, buka);
  // saat terpejam garisnya melandai di kedua sudut, tidak lagi mengikuti lengkung bola mata
  float landai = smoothstep(.45,1.,rapat), bukaBaru = mix(buka, tinggi*(.4*e+.4), landai);
  float dasar = atas+buka, dasarBaru = atas+bukaBaru*(1.-matanya.y), atasBaru = mix(atas, dasarBaru, tutup);
  float tebal = 52., pinggir = smoothstep(.01,.2,e);

  // Kelopak: kulit polos menutup dari garis mata lama sampai garis baru, lalu bulu mata di tepinya.
  float setebal = mix(40., mix(3.,21.,sqrt(e)), smoothstep(0.,.8,rapat));
  tirai = max(tirai, m*pinggir*smoothstep(atas-tebal-6., atas-tebal+16., q.y)*(1.-smoothstep(atasBaru-6., atasBaru, q.y)));
  tirai = max(tirai, max(smoothstep(.25,.5,matanya.y), landai)*smoothstep(0.,.1,e)*smoothstep(dasarBaru-2., dasarBaru+4., q.y)*(1.-smoothstep(dasar+4., dasar+46., q.y)));
  if (q.y < atasBaru) teduh = m*smoothstep(atas-tebal, atasBaru, q.y);
  garis = max(garis, m*smoothstep(0.,.05,e)*smoothstep(atasBaru-setebal-3., atasBaru-setebal+3., q.y)*(1.-smoothstep(atasBaru-1., atasBaru+4., q.y)));

  float kulit = atas-tebal-44.;
  if (m < 1.) {
    if (q.y > kulit && q.y < atasBaru-tebal)
      return vec2(q.x, mix(kulit, atas-tebal, (q.y-kulit)/(atasBaru-tebal-kulit)));
    if (q.y >= atasBaru-tebal && q.y < atasBaru) return vec2(q.x, q.y-atasBaru+atas);
  }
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

  w3 = mix(w3, mix(vec3(.957,.845,.81), vec3(.925,.735,.71), teduh*teduh*.75), tirai);

  // rona hanya di kulit, tidak di rambut
  float kulit = smoothstep(.72,.86,w3.r)*smoothstep(.03,.1,w3.r-w3.b);
  float pipi = bukit(asal-vec2(370.,595.), vec2(135.,75.)) + bukit(asal-vec2(905.,600.), vec2(165.,80.));
  if (lain.x > 0.) w3 = mix(w3, w3*vec3(1.,.74,.74), min(pipi*lain.x,1.)*kulit*.85);
  else w3 = mix(w3, vec3(.984,.862,.83), min(-pipi*lain.x,1.)*kulit*.9);
  w3 = mix(w3, vec3(.14,.075,.1), garis);
  gl_FragColor = vec4(w3*c.a, c.a);
}`.replace("void main(){", "mat2 transpose2(mat2 m){ return mat2(m[0][0], m[1][0], m[0][1], m[1][1]); }\nvoid main(){");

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
    this.kini = { ...EKSPRESI.netral };
    this.tuju = EKSPRESI.netral;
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
    this.u = Object.fromEntries(["kepala", "matanya", "alisMulut", "lain"].map((n) => [n, gl.getUniformLocation(prog, n)]));
    this.gl = gl;
    this.gambar(this.lalu, 0);
  }

  ekspresi(nama) {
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
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
}
