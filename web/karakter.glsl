// Dipakai bersama oleh karakter.js (WebGL) dan saga/pojok.py (OpenGL).
precision highp float;
varying vec2 v;
uniform sampler2D gambar;
uniform vec4 kepala;            // geser x, geser y, putar (radian), ayun rambut
uniform vec4 matanya;           // kelopak, bawah, lirik x, lirik y
uniform vec4 alisMulut;         // alis, tekuk, senyum, buka
uniform vec4 bidang;            // bagian ilustrasi yang tampak: kiri, atas, lebar, tinggi
uniform vec3 badan;             // seluruh badan: geser x, geser y, condong (radian)
uniform vec2 lain;              // rona, napas

const float M = 0.27576;      // kemiringan muka di ilustrasi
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

mat2 transpose2(mat2 m){ return mat2(m[0][0], m[1][0], m[0][1], m[1][1]); }
void main(){
  vec2 p = bidang.xy + vec2(v.x, 1.-v.y)*bidang.zw;

  // seluruh badan condong dan bergeser, berporos di pinggang
  vec2 pinggang = vec2(740., 900.);
  p = pinggang + putar(-badan.z)*(p-pinggang) - badan.xy;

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
}
