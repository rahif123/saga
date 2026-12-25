// Saga: karakter orisinal, digambar seluruhnya dengan SVG dan digerakkan kode.
// Namanya dari biji saga, biji merah kecil yang jadi hiasan rambutnya.

const EKSPRESI = {
  //          kelopak atas, bawah, alis dalam, alis luar, lengkung mulut, lebar, rona, miring kepala
  netral:   { atas: .12, bawah: .00, dalam: 2,   luar: 0,  lengkung: 2,   lebar: 13, rona: .25, miring: 0 },
  kesal:    { atas: .30, bawah: .12, dalam: 13,  luar: -5, lengkung: -7,  lebar: 14, rona: .35, miring: -4 },
  malu:     { atas: .26, bawah: .14, dalam: -5,  luar: 4,  lengkung: -3,  lebar: 9,  rona: 1,   miring: 7, lirik: 1 },
  senyum:   { atas: .16, bawah: .26, dalam: -2,  luar: 0,  lengkung: 9,   lebar: 17, rona: .55, miring: 4 },
  kaget:    { atas: -.06, bawah: 0,  dalam: -12, luar: -9, lengkung: 0,   lebar: 8,  rona: .3,  miring: 0, buka: .45 },
  khawatir: { atas: .14, bawah: .04, dalam: -11, luar: 7,  lengkung: -5,  lebar: 11, rona: .3,  miring: 5 },
  ngantuk:  { atas: .55, bawah: .05, dalam: -3,  luar: 5,  lengkung: -1,  lebar: 9,  rona: .2,  miring: 8 },
};

// Satu helai rambut runcing: pangkal (x0,y0) selebar w, meruncing ke (x1,y1), melengkung sejauh b.
const helai = (x0, y0, x1, y1, w, b = 0) => {
  const mx = (x0 + x1) / 2 + b, my = (y0 + y1) / 2;
  return `M${x0 - w / 2} ${y0} Q${mx - w * .52} ${my} ${x1} ${y1} Q${mx + w * .52} ${my} ${x0 + w / 2} ${y0}`;
};
const helaian = (daftar, isi, garis = "#0d2c31") => daftar
  .map((h) => `<path d="${helai(...h)}" fill="${isi}" stroke="${garis}" stroke-width="2.4" stroke-linejoin="round"/>`).join("");

const mata = (sisi, x) => `
  <g data-mata="${sisi}">
    <clipPath id="klip-${sisi}"><path data-bentuk="${sisi}"/></clipPath>
    <path data-putih="${sisi}" fill="#fffdfb"/>
    <g clip-path="url(#klip-${sisi})">
      <g data-iris="${sisi}">
        <ellipse cx="${x}" cy="296" rx="26" ry="36" fill="#4a1a10"/>
        <ellipse cx="${x}" cy="297" rx="22.5" ry="32" fill="url(#iris)"/>
        <path d="M${x - 19} 309 Q${x} 338 ${x + 19} 309 Q${x + 12} 326 ${x} 327 Q${x - 12} 326 ${x - 19} 309Z" fill="#ffe9a3" opacity=".9"/>
        <ellipse cx="${x}" cy="296" rx="9" ry="14" fill="#2c0d0a"/>
        <path d="M${x - 14} 318 l4 -7 M${x - 5} 322 l1.5 -7 M${x + 5} 322 l-1.5 -7 M${x + 14} 318 l-4 -7" stroke="#b4541a" stroke-width="2" stroke-linecap="round"/>
        <ellipse cx="${x - 9}" cy="279" rx="8" ry="10.5" fill="#fff" transform="rotate(18 ${x - 9} 279)"/>
        <circle cx="${x + 11}" cy="310" r="4.5" fill="#fff"/><circle cx="${x + 13}" cy="286" r="2" fill="#fff" opacity=".8"/>
      </g>
      <rect x="${x - 44}" y="222" width="88" height="44" fill="#5b3350" opacity=".3" data-bayang="${sisi}"/>
    </g>
    <path data-bulu="${sisi}" fill="#1c1420"/>
    <path data-lentik="${sisi}" fill="none" stroke="#1c1420" stroke-width="3.2" stroke-linecap="round"/>
    <path data-bawah="${sisi}" fill="none" stroke="#5a2a2c" stroke-width="2.4" stroke-linecap="round"/>
    <path data-lipat="${sisi}" fill="none" stroke="#b0685c" stroke-width="2" stroke-linecap="round"/>
  </g>`;

export const GAMBAR = `
<svg viewBox="0 0 600 720" role="img" aria-label="Saga, gadis anime berambut hijau tua dengan jepit biji saga merah">
  <defs>
    <linearGradient id="rambut" gradientUnits="userSpaceOnUse" x1="0" y1="90" x2="0" y2="440"><stop offset="0" stop-color="#2c7a72"/><stop offset=".45" stop-color="#1f5d5b"/><stop offset="1" stop-color="#14444a"/></linearGradient>
    <linearGradient id="iris" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7a2a12"/><stop offset=".45" stop-color="#d9741c"/><stop offset="1" stop-color="#ffc64a"/></linearGradient>
    <radialGradient id="rona"><stop offset="0" stop-color="#ff5b57" stop-opacity=".6"/><stop offset="1" stop-color="#ff5b57" stop-opacity="0"/></radialGradient>
    <clipPath id="klip-muka"><path d="M190 236 C186 296 196 330 226 360 C252 385 284 404 300 406 C316 404 348 385 374 360 C404 330 414 296 410 236 C408 140 192 140 190 236Z"/></clipPath>
    <clipPath id="klip-badan"><path d="M268 440 C232 456 180 462 156 494 C132 530 122 640 116 740 L484 740 C478 640 468 530 444 494 C420 462 368 456 332 440Z"/></clipPath>
  </defs>

  <g data-lapis="belakang">
    <path fill="#0f353c" stroke="#0a242a" stroke-width="3" stroke-linejoin="round" d="M170 230 C158 70 442 70 430 230 C444 300 452 360 440 436 Q428 420 420 412 Q416 440 398 458 Q394 438 384 426 Q372 450 350 462 L250 462 Q228 450 216 426 Q206 438 202 458 Q184 440 180 412 Q172 420 160 436 C148 360 156 300 170 230Z"/>
    <path fill="#a8323a" opacity=".9" d="M202 458 Q206 438 216 426 Q228 450 250 462 L254 420 L204 404Z M398 458 Q394 438 384 426 Q372 450 350 462 L346 420 L396 404Z"/>
  </g>

  <g data-lapis="badan">
    <path fill="#f3bfa4" stroke="#6d3436" stroke-width="2.6" d="M274 380 L274 440 Q262 456 244 462 L300 512 L356 462 Q338 456 326 440 L326 380Z"/>
    <path fill="#d98a7c" d="M275 384 L325 384 L325 418 Q302 436 275 408Z"/>
    <path fill="#e9ae3e" stroke="#5e3314" stroke-width="3" stroke-linejoin="round" d="M268 440 C232 456 180 462 156 494 C132 530 122 640 116 740 L484 740 C478 640 468 530 444 494 C420 462 368 456 332 440 L300 520Z"/>
    <g clip-path="url(#klip-badan)">
      <path fill="#c37f22" d="M156 494 C178 540 180 600 168 740 L110 740 L120 520Z M444 494 C428 536 424 600 434 740 L490 740 L480 520Z M226 466 Q236 560 230 740 L262 740 L262 470Z"/>
      <path fill="none" stroke="#f8d27c" stroke-width="5" stroke-linecap="round" opacity=".8" d="M186 480 Q208 468 232 464 M414 480 Q392 468 368 464"/>
    </g>
    <path fill="#fff8ec" stroke="#5e3314" stroke-width="2.6" stroke-linejoin="round" d="M258 448 L300 508 L342 448 Q354 560 350 740 L250 740 Q246 560 258 448Z"/>
    <path fill="#dccbd0" d="M262 470 L300 516 L338 470 L340 500 L304 540 L304 740 L292 740 L294 540 L260 500Z" opacity=".75"/>
    <path fill="#1d5552" stroke="#0a2a2c" stroke-width="2.6" stroke-linejoin="round" d="M270 428 L300 486 L270 526 L236 452Z M330 428 L300 486 L330 526 L364 452Z"/>
    <path fill="none" stroke="#fff8ec" stroke-width="2" opacity=".85" d="M246 456 L272 514 L291 488 M354 456 L328 514 L309 488"/>
    <path fill="none" stroke="#c12f33" stroke-width="5" stroke-linecap="round" d="M298 490 Q286 520 282 556 M302 490 Q316 518 314 546"/>
    <path fill="#d8393c" stroke="#6b1219" stroke-width="2" d="M300 482 q-22 -14 -26 2 q4 14 26 4 q22 10 26 -4 q-4 -16 -26 -2Z"/>
    <circle cx="282" cy="560" r="7" fill="#d8393c" stroke="#6b1219" stroke-width="2"/><circle cx="314" cy="550" r="7" fill="#d8393c" stroke="#6b1219" stroke-width="2"/>

    <!-- headphone melingkar di leher -->
    <path fill="none" stroke="#5a4038" stroke-width="17" stroke-linecap="round" d="M226 432 Q230 466 262 474 M374 432 Q370 466 338 474"/>
    <path fill="none" stroke="#fdf4e3" stroke-width="12" stroke-linecap="round" d="M226 432 Q230 466 262 474 M374 432 Q370 466 338 474"/>
    <g stroke="#5a4038" stroke-width="2.6"><rect x="238" y="462" width="34" height="50" rx="15" fill="#fdf4e3" transform="rotate(-24 255 487)"/><rect x="328" y="462" width="34" height="50" rx="15" fill="#fdf4e3" transform="rotate(24 345 487)"/>
    <rect x="246" y="470" width="17" height="33" rx="8" fill="#d8393c" transform="rotate(-24 255 487)"/><rect x="337" y="470" width="17" height="33" rx="8" fill="#d8393c" transform="rotate(24 345 487)"/></g>

    <g data-lapis="tangan" stroke-linejoin="round" stroke-linecap="round">
      <path fill="#d2912c" stroke="#5e3314" stroke-width="3" d="M150 612 C206 586 322 608 424 644 Q452 660 440 688 Q428 706 398 700 L166 694 C122 688 116 632 150 612Z"/>
      <path fill="#fbd6bf" stroke="#6d3436" stroke-width="2.6" d="M218 622 Q188 612 162 620 Q146 626 151 636 Q140 641 147 651 Q141 659 152 665 Q151 675 166 676 Q184 682 204 678Z"/><path fill="none" stroke="#6d3436" stroke-width="2" d="M151 636 Q166 632 180 635 M147 651 Q164 647 180 650 M152 665 Q166 661 180 664"/>
      <path fill="#e9ae3e" stroke="#5e3314" stroke-width="3" d="M450 612 C394 586 294 606 208 628 Q184 642 190 672 Q198 694 226 694 L434 702 C478 692 484 632 450 612Z"/>
      <path fill="#c37f22" d="M434 700 L226 692 Q202 690 193 674 Q260 684 330 678 Q410 676 466 660 Q458 696 434 700Z"/>
      <path fill="#1d5552" stroke="#0a2a2c" stroke-width="2.4" d="M208 628 Q184 642 190 672 Q198 694 226 694 L232 693 Q208 684 208 660 Q208 640 224 624Z"/>
      <path fill="none" stroke="#5e3314" stroke-width="2.6" d="M414 624 Q384 640 356 638 M438 660 Q406 652 382 660 M400 640 Q392 650 378 650"/>
      <path fill="none" stroke="#f8d27c" stroke-width="4" opacity=".8" d="M300 612 Q350 604 396 610"/>
    </g>
  </g>

  <g data-lapis="kepala">
    <path fill="#f3bfa4" stroke="#6d3436" stroke-width="2.6" d="M194 276 Q174 266 178 298 Q184 330 206 328Z M406 276 Q426 266 422 298 Q416 330 394 328Z"/>
    <path fill="#fddcc6" stroke="#6d3436" stroke-width="2.8" d="M190 236 C186 296 196 330 226 360 C252 385 284 404 300 406 C316 404 348 385 374 360 C404 330 414 296 410 236 C408 140 192 140 190 236Z"/>
    <g clip-path="url(#klip-muka)">
      <path fill="#eeb09c" d="M186 150 L414 150 L414 268 Q398 262 392 300 Q384 262 372 252 Q356 262 344 280 Q334 254 318 244 Q306 262 292 282 Q284 256 264 246 Q250 262 232 276 Q222 262 214 300 Q206 262 186 268Z"/>
      <path fill="#eeb09c" opacity=".75" d="M410 290 Q396 344 352 376 Q326 394 300 408 L420 408Z"/>
    </g>
    <g data-lapis="wajah">
      <ellipse data-rona cx="226" cy="344" rx="32" ry="17" fill="url(#rona)"/>
      <ellipse data-rona cx="374" cy="344" rx="32" ry="17" fill="url(#rona)"/>
      <g data-garis stroke="#e0403f" stroke-width="2.6" stroke-linecap="round"><path d="M212 350l6-12M222 352l6-12M232 352l6-12M362 352l6-12M372 352l6-12M382 350l6-12"/></g>
      ${mata("ki", 246)}${mata("ka", 354)}
      <path data-alis="ki" fill="#173f41"/><path data-alis="ka" fill="#173f41"/>
      <path d="M299 339 l3 5 l-4 1" fill="none" stroke="#a8584c" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
      <clipPath id="klip-mulut"><path data-mulut-klip/></clipPath>
      <path data-mulut fill="#8a1f2b" stroke="#5e1d22" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"/>
      <g clip-path="url(#klip-mulut)"><ellipse data-lidah cx="300" cy="386" rx="12" ry="8" fill="#f07f80"/><path data-taring fill="#fff" d="M308 360 l8 0 l-4 8Z"/></g>
    </g>
  </g>

  <g data-lapis="samping-ki">
    ${helaian([[203, 196, 166, 456, 44, -34], [212, 206, 202, 440, 32, -18]], "url(#rambut)")}
    <path d="M178 290 Q170 350 172 404" fill="none" stroke="#58b3a4" stroke-width="4" stroke-linecap="round" opacity=".55"/>
  </g>
  <g data-lapis="samping-ka" stroke-linejoin="round">
    ${helaian([[397, 196, 436, 452, 44, 34]], "url(#rambut)")}
    <g transform="translate(15 0)"><g fill="url(#rambut)" stroke="#0d2c31" stroke-width="2.4">
      <path d="M392 236 Q414 262 402 292 Q382 288 382 262Z"/>
      <path d="M404 284 Q414 306 396 324 Q380 312 388 290Z"/><path d="M386 312 Q382 334 398 350 Q414 338 406 318Z"/>
      <path d="M404 342 Q412 362 396 378 Q380 366 388 346Z"/><path d="M388 368 Q384 388 398 402 Q412 392 406 372Z"/>
      <path d="M392 412 L406 412 Q418 436 396 460 Q384 434 392 412Z"/>
    </g>
    <path d="M396 298 l4 12 M394 330 l3 10 M396 356 l3 10" stroke="#58b3a4" stroke-width="3" stroke-linecap="round" opacity=".6"/>
    <path fill="#d8393c" stroke="#6b1219" stroke-width="2" d="M388 399 L410 399 L409 415 L389 415Z M389 407 L374 400 L377 416Z M409 407 L424 400 L421 416Z"/></g>
  </g>

  <g data-lapis="depan">
    <path fill="url(#rambut)" stroke="#0a242a" stroke-width="3" d="M180 250 C160 66 440 66 420 250 Q410 236 402 206 Q300 150 198 206 Q190 236 182 250Z"/>
    ${helaian([
      [201, 196, 190, 318, 32, -10], [399, 196, 410, 314, 32, 10],
      [228, 180, 208, 268, 44, -8], [372, 180, 392, 266, 44, 8],
      [342, 166, 356, 256, 46, 10], [260, 166, 246, 256, 46, -10],
      [314, 158, 322, 262, 40, 8], [288, 158, 284, 280, 44, 8],
    ], "url(#rambut)")}
    <path fill="url(#rambut)" d="M184 220 C172 74 428 74 416 220 Q388 186 368 184 Q340 172 302 170 Q262 172 232 184 Q212 186 184 220Z"/>
    <path fill="none" stroke="#0d2c31" stroke-width="2.2" stroke-linecap="round" d="M290 120 Q258 140 246 178 M296 121 Q284 146 280 176 M306 121 Q322 144 326 174 M314 120 Q344 138 356 178 M276 122 Q228 142 212 190 M330 122 Q374 142 390 192"/>
    <path fill="#8fe0cb" opacity=".8" d="M206 190 Q216 170 230 160 L228 178 L238 156 Q250 148 264 145 L260 164 L272 143 Q288 139 302 140 L304 158 L314 140 Q334 142 346 148 L346 164 L354 152 Q376 164 392 188 Q374 174 358 168 L352 182 L344 164 Q328 158 316 157 L308 176 L300 156 Q284 157 274 160 L262 180 L258 164 Q242 170 236 176 L226 194 L224 180 Q214 184 206 190Z"/>
  </g>
  <g data-lapis="ahoge"><path fill="#2c7a72" stroke="#0a242a" stroke-width="2.6" stroke-linejoin="round" d="M290 116 C276 74 306 48 348 62 C322 64 308 82 308 116Z"/></g>
  <g data-lapis="hiasan">
    <path fill="none" stroke="#6b1219" stroke-width="5" stroke-linecap="round" d="M352 214 L392 196"/><path fill="none" stroke="#f4c95d" stroke-width="2.6" stroke-linecap="round" d="M352 214 L392 196"/>
    <g stroke="#6b1219" stroke-width="2.2" fill="#e13a3c"><ellipse cx="362" cy="197" rx="11" ry="10"/><ellipse cx="381" cy="209" rx="11" ry="10"/><ellipse cx="361" cy="219" rx="11" ry="10"/></g>
    <g fill="#fff"><ellipse cx="358" cy="193" rx="3.5" ry="2.5"/><ellipse cx="377" cy="205" rx="3.5" ry="2.5"/><ellipse cx="357" cy="215" rx="3.5" ry="2.5"/></g>
  </g>
</svg>`;

const jepit = (v, a, b) => Math.min(b, Math.max(a, v));

export class Karakter {
  constructor(wadah) {
    wadah.innerHTML = GAMBAR;
    this.akar = wadah.querySelector("svg");
    this.el = {};
    for (const n of this.akar.querySelectorAll("[data-lapis]")) this.el[n.dataset.lapis] = n;
    this.kini = { buka: 0, lirik: 0, ...EKSPRESI.netral };
    this.tuju = EKSPRESI.netral;
    this.mulut = 0;
    this.pandang = { x: 0, y: 0 };
    this.kepala = { x: 0, y: 0, vx: 0 };
    this.rambut = { x: 0, v: 0 };
    this.kedip = { mulai: -1, berikut: 1.5 };
    this.lirikan = { x: 0, y: 0, berikut: 2 };
    this.tenang = matchMedia("(prefers-reduced-motion: reduce)").matches;
    this.lalu = 0;
    this.gambar(0, 0);
  }
  $(s) { return this.akar.querySelector(s); }
  ekspresi(nama) { this.tuju = EKSPRESI[nama] ?? EKSPRESI.netral; }
  lihat(x, y) { this.pandang = { x: jepit(x, -1, 1), y: jepit(y, -1, 1) }; }

  langkah(ms) {
    const t = ms / 1000, dt = jepit(t - this.lalu, 0, .05);
    this.lalu = t;
    this.gambar(t, dt);
  }

  gambar(t, dt) {
    const k = this.kini, lembut = 1 - Math.exp(-dt * 10);
    for (const n of ["atas", "bawah", "dalam", "luar", "lengkung", "lebar", "rona", "miring", "buka", "lirik"])
      k[n] += ((this.tuju[n] ?? 0) - k[n]) * lembut;

    // Mata bergerak lebih dulu, kepala menyusul, rambut paling akhir.
    if (t > this.lirikan.berikut) {
      this.lirikan = { x: (Math.random() - .5) * .5, y: (Math.random() - .5) * .3, berikut: t + 1 + Math.random() * 3 };
    }
    const px = jepit(this.pandang.x + this.lirikan.x + k.lirik, -1, 1), py = jepit(this.pandang.y + this.lirikan.y + k.lirik * .4, -1, 1);
    const h = this.kepala, lama = h.x;
    h.x += (this.pandang.x * 9 - k.lirik * 7 - h.x) * (1 - Math.exp(-dt * 4));
    h.y += (this.pandang.y * 6 - h.y) * (1 - Math.exp(-dt * 4));
    const r = this.rambut;
    r.v += (-(r.x) * 60 - r.v * 7 - (h.x - lama) * 90) * dt;
    r.x = jepit(r.x + r.v * dt, -9, 9);

    const gerak = this.tenang ? 0 : 1;
    const napas = Math.sin(t * 1.9) * 2.4 * gerak, ayun = Math.sin(t * .8) * 1.1 * gerak;
    const angguk = this.mulut * 3 * gerak, rot = k.miring + ayun, hy = h.y + napas * .7 + angguk;
    const T = (n, x, y, s = "") => this.el[n].setAttribute("transform", `translate(${x.toFixed(2)} ${y.toFixed(2)}) ${s}`);
    const putar = (a, x, y) => `rotate(${a.toFixed(2)} ${x} ${y})`;
    const leher = putar(rot, 300, 420);
    T("belakang", h.x * .4, hy, `${leher} ${putar(r.x * .3, 300, 200)}`);
    T("badan", 0, napas);
    T("tangan", 0, -napas * .4);
    T("kepala", h.x, hy, leher);
    T("wajah", h.x * .5, h.y * .5);
    T("depan", h.x * 1.25, hy + h.y * .15, `${leher} ${putar(r.x * .12, 300, 150)}`);
    T("samping-ki", h.x * 1.1, hy, `${leher} ${putar(r.x * .8, 195, 226)}`);
    T("samping-ka", h.x * 1.1, hy, `${leher} ${putar(r.x, 400, 230)}`);
    T("ahoge", h.x * 1.2, hy, `${leher} ${putar(r.x * 2.2 + Math.sin(t * 2.3) * 3 * gerak, 304, 138)}`);
    T("hiasan", h.x * 1.1, hy, leher);

    let tutup = 0;
    if (t > this.kedip.berikut) { this.kedip.mulai = t; this.kedip.berikut = t + (Math.random() < .15 ? .3 : 2 + Math.random() * 4); }
    const u = (t - this.kedip.mulai) / .17;
    if (this.kedip.mulai >= 0 && u < 1) tutup = Math.sin(u * Math.PI);
    this.mata("ki", 252, -1, tutup, px, py);
    this.mata("ka", 348, 1, tutup, px, py);

    for (const e of this.akar.querySelectorAll("[data-rona]")) e.setAttribute("opacity", k.rona.toFixed(2));
    this.$("[data-garis]").setAttribute("opacity", jepit((k.rona - .6) * 2.5, 0, 1).toFixed(2));
    this.gambarMulut(jepit(Math.max(this.mulut, k.buka), 0, 1));
  }

  mata(s, x, arah, tutup, px, py) {
    const k = this.kini, isi = (n, d) => this.$(`[data-${n}="${s}"]`).setAttribute("d", d);
    const dasar = 330 - k.bawah * 26, puncak = 257 + jepit(k.atas, -.12, 1) * 58;
    const atas = puncak + (dasar - puncak - 2) * tutup, buka = 1 - tutup;
    // Sudut luar sedikit lebih tinggi: tatapan tajam khas orang gengsian.
    const dlm = x - arah * 30, lr = x + arah * 34;
    const yd = Math.max(atas + 16, dasar - 26) * buka + (dasar - 2) * tutup, yl = yd - 9 * buka;
    const a = atas * 1.32 - (yd + yl) * .16, b = dasar * 1.3 - (yd + yl) * .15;
    const bentuk = `M${dlm} ${yd} C${dlm + arah * 5} ${a} ${lr - arah * 16} ${a - 2} ${lr} ${yl} C${lr - arah * 5} ${b} ${dlm + arah * 14} ${b} ${dlm} ${yd}Z`;
    isi("bentuk", bentuk); isi("putih", bentuk);
    isi("bulu", `M${dlm - arah * 2} ${yd + 3} C${dlm + arah * 3} ${a - 9} ${lr - arah * 16} ${a - 13} ${lr + arah * 11} ${yl - 9} L${lr + arah * 5} ${yl - 3} L${lr + arah * 11} ${yl + 1} L${lr + arah} ${yl + 5} C${lr - arah * 17} ${a + 5} ${dlm + arah * 7} ${a + 5} ${dlm - arah * 2} ${yd + 3}Z`);
    isi("lentik", `M${lr - arah * 5} ${yl - 13 * buka - 2} l${arah * 9} -7 M${lr - arah * 13} ${yl - 22 * buka - 2} l${arah * 6} -8`);
    isi("bawah", `M${lr - arah * 3} ${yl + 13 * buka} Q${x + arah * 14} ${dasar + 2} ${x - arah * 8} ${dasar + 1}`);
    isi("lipat", `M${dlm + arah * 9} ${atas - 8} Q${x + arah * 4} ${atas - 17} ${lr - arah * 5} ${atas - 3}`);
    this.$(`[data-iris="${s}"]`).setAttribute("transform", `translate(${(px * 8).toFixed(2)} ${(py * 5).toFixed(2)})`);
    this.$(`[data-bayang="${s}"]`).setAttribute("y", (atas - 30).toFixed(1));
    const yi = 243 + k.dalam, yo = 238 + k.luar, xi = x - arah * 24, xo = x + arah * 33, yt = (yi + yo) / 2 - 10;
    isi("alis", `M${xi} ${yi - 3} Q${x + arah * 8} ${yt - 2} ${xo} ${yo} Q${x + arah * 6} ${yt + 5} ${xi} ${yi + 4}Z`);
  }

  gambarMulut(b) {
    const k = this.kini, w = k.lebar * .95 + b * 3, y = 370, c = k.lengkung * (1 - b * .5);
    // Tertutup: segaris. Terbuka: bibir atas dan bawah berpisah.
    const atas = y + c * .9 - b * 4, bawah = y + c + b * 26;
    const d = `M${300 - w} ${y - c * .5} Q300 ${atas} ${300 + w} ${y - c * .5} Q${300 + w * .75} ${bawah} 300 ${bawah} Q${300 - w * .75} ${bawah} ${300 - w} ${y - c * .5}Z`;
    const garis = `M${300 - w} ${y - c * .5} Q300 ${y + c * 1.4} ${300 + w} ${y - c * .5}`;
    const terbuka = b > .06, m = this.$("[data-mulut]");
    m.setAttribute("d", terbuka ? d : garis);
    m.setAttribute("fill", terbuka ? "#8a1f2b" : "none");
    this.$("[data-mulut-klip]").setAttribute("d", terbuka ? d : "M0 0");
    this.$("[data-lidah]").setAttribute("cy", bawah);
    this.$("[data-taring]").setAttribute("transform", `translate(${w - 18} ${atas - 359})`);
  }
}
