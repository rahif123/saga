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

const mata = (sisi, x) => `
  <g data-mata="${sisi}">
    <clipPath id="klip-${sisi}"><path data-bentuk="${sisi}"/></clipPath>
    <path data-putih="${sisi}" fill="#fffaf4"/>
    <g clip-path="url(#klip-${sisi})">
      <g data-iris="${sisi}">
        <ellipse cx="${x}" cy="284" rx="20" ry="27" fill="#7a3414"/>
        <ellipse cx="${x}" cy="290" rx="17" ry="20" fill="#d9822b"/>
        <ellipse cx="${x}" cy="298" rx="12" ry="11" fill="#f6c65b"/>
        <ellipse cx="${x}" cy="283" rx="7.5" ry="11" fill="#3a160b"/>
        <circle cx="${x - 7}" cy="271" r="6.5" fill="#fff"/>
        <circle cx="${x + 8}" cy="298" r="3" fill="#fff" opacity=".85"/>
      </g>
      <rect x="${x - 34}" y="238" width="68" height="28" fill="#8c5a4e" opacity=".22" data-bayang="${sisi}"/>
    </g>
    <path data-bulu="${sisi}" fill="#17302f"/>
    <path data-bawah="${sisi}" fill="none" stroke="#7d4438" stroke-width="2" stroke-linecap="round"/>
    <path data-lipat="${sisi}" fill="none" stroke="#c98873" stroke-width="2" stroke-linecap="round"/>
  </g>`;

export const GAMBAR = `
<svg viewBox="0 0 600 720" role="img" aria-label="Saga, gadis animasi berambut hijau tua dengan jepit biji saga merah">
  <defs>
    <linearGradient id="rambut" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2f6f69"/><stop offset="1" stop-color="#163f40"/></linearGradient>
    <linearGradient id="kulit" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f6cfae"/><stop offset="1" stop-color="#efbd97"/></linearGradient>
    <linearGradient id="jaket" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e3a63a"/><stop offset="1" stop-color="#c98421"/></linearGradient>
    <radialGradient id="rona"><stop offset="0" stop-color="#e8604c" stop-opacity=".65"/><stop offset="1" stop-color="#e8604c" stop-opacity="0"/></radialGradient>
  </defs>

  <g data-lapis="belakang">
    <path fill="#12383a" d="M176 226 C164 110 436 110 424 226 C434 300 442 366 424 420 Q408 446 384 430 L300 440 L216 430 Q192 446 176 420 C158 366 166 300 176 226Z"/>
    <path fill="#b8422f" d="M196 380 Q206 426 226 430 L240 404Z M404 380 Q394 426 374 430 L360 404Z"/>
  </g>

  <g data-lapis="badan">
    <path fill="#e3a57f" d="M268 360 L332 360 L336 444 Q300 474 264 444Z"/>
    <path fill="#c97f5d" opacity=".55" d="M268 372 Q300 412 332 372 L333 398 Q300 428 267 398Z"/>
    <path fill="url(#jaket)" d="M264 428 C214 446 150 456 122 500 C98 548 86 640 80 740 L520 740 C514 640 502 548 478 500 C450 456 386 446 336 428 Q300 470 264 428Z"/>
    <path fill="#fbf3e4" d="M262 430 Q300 474 338 430 L352 740 L248 740Z"/>
    <path fill="#214f4e" d="M258 424 L300 478 L276 524 L236 440Z M342 424 L300 478 L324 524 L364 440Z"/>
    <path fill="none" stroke="#b8422f" stroke-width="5" stroke-linecap="round" d="M294 486 Q286 516 290 548 M306 486 Q316 512 311 538"/>
    <circle cx="290" cy="553" r="7" fill="#c8372d"/><circle cx="311" cy="544" r="7" fill="#c8372d"/>
    <path fill="none" stroke="#a96a18" stroke-width="3" d="M248 520 L246 740 M352 520 L354 740 M150 530 Q160 590 154 640 M450 530 Q440 590 446 640"/>
    <g data-lapis="tangan">
      <path fill="#d59329" stroke="#a96a18" stroke-width="3" d="M132 598 C196 572 330 604 440 644 Q466 662 452 692 Q438 712 408 704 L150 690 C104 684 96 620 132 598Z"/>
      <path fill="url(#kulit)" stroke="#c98873" stroke-width="2" d="M172 622 Q144 606 138 586 Q140 574 152 584 Q148 562 162 566 Q170 556 178 572 Q190 566 194 584 L206 624Z"/>
      <path fill="#e3a63a" stroke="#a96a18" stroke-width="3" d="M468 598 C404 572 280 596 186 616 Q158 632 166 664 Q176 690 206 688 L452 704 C500 690 506 622 468 598Z"/>
      <path fill="none" stroke="#214f4e" stroke-width="11" d="M202 614 Q188 650 208 687"/>
      <path fill="none" stroke="#a96a18" stroke-width="3" stroke-linecap="round" d="M430 612 Q396 632 372 630 M448 668 Q410 662 390 670"/>
    </g>
  </g>

  <g data-lapis="kepala">
    <path fill="#efbd97" d="M199 262 Q178 254 184 288 Q190 316 210 312Z M401 262 Q422 254 416 288 Q410 316 390 312Z"/>
    <path fill="url(#kulit)" d="M201 236 C199 300 218 342 260 372 Q300 402 340 372 C382 342 401 300 399 236 C396 146 204 146 201 236Z"/>
    <path fill="#c97f5d" opacity=".3" d="M203 226 Q300 176 397 226 L394 256 Q356 232 344 258 Q320 224 296 256 Q270 226 252 258 Q230 234 207 262Z"/>
    <g data-lapis="wajah">
      <ellipse data-rona cx="234" cy="328" rx="30" ry="17" fill="url(#rona)"/>
      <ellipse data-rona cx="366" cy="328" rx="30" ry="17" fill="url(#rona)"/>
      <g data-garis stroke="#cf5442" stroke-width="2.5" stroke-linecap="round"><path d="M224 332l5-10M234 333l5-10M244 332l5-10M351 332l5-10M361 333l5-10M371 332l5-10"/></g>
      ${mata("ki", 252)}${mata("ka", 348)}
      <path data-alis="ki" fill="none" stroke="#1d4a49" stroke-width="6" stroke-linecap="round"/>
      <path data-alis="ka" fill="none" stroke="#1d4a49" stroke-width="6" stroke-linecap="round"/>
      <path d="M298 322 q4 4 0 6" fill="none" stroke="#c07a5c" stroke-width="2.5" stroke-linecap="round"/>
      <clipPath id="klip-mulut"><path data-mulut-klip/></clipPath>
      <path data-mulut fill="#7c2323" stroke="#7a3328" stroke-width="2.8" stroke-linejoin="round" stroke-linecap="round"/>
      <g clip-path="url(#klip-mulut)"><ellipse data-lidah cx="300" cy="366" rx="11" ry="7" fill="#e2786b"/><path data-taring fill="#fff" d="M308 340 l8 0 l-4 9Z"/></g>
    </g>
  </g>

  <g data-lapis="depan">
    <path fill="url(#rambut)" d="M190 250 C168 100 432 100 410 250 C410 262 404 272 398 280 C396 250 388 232 372 216 C376 240 374 252 368 266 C356 246 338 228 322 204 C322 230 316 246 304 262 C294 244 280 226 272 202 C268 232 256 250 238 266 C238 246 238 236 240 218 C218 234 206 254 203 282 C196 272 190 262 190 250Z"/>
    <path fill="none" stroke="#72b3a4" stroke-width="9" stroke-linecap="round" opacity=".55" d="M226 182 Q250 158 282 152 M302 150 Q344 152 370 178"/>
    <path fill="none" stroke="#123a3b" stroke-width="2.5" stroke-linecap="round" opacity=".6" d="M272 202 Q276 168 292 140 M322 204 Q322 170 312 140 M240 218 Q240 180 262 150 M372 216 Q366 180 344 150"/>
  </g>
  <g data-lapis="samping-ki"><path fill="url(#rambut)" d="M194 222 C168 262 168 340 178 398 Q186 424 204 414 Q218 400 212 360 C206 320 212 280 214 248Z"/></g>
  <g data-lapis="samping-ka">
    <path fill="url(#rambut)" d="M406 222 C424 244 426 270 416 292 Q430 312 414 332 Q428 352 412 370 Q422 390 406 404 Q394 392 398 372 Q384 354 396 334 Q382 314 392 294 Q382 262 388 242Z"/>
    <path fill="none" stroke="#123a3b" stroke-width="2.5" stroke-linecap="round" d="M392 294 Q408 300 416 292 M396 334 Q410 340 414 332 M398 372 Q408 377 412 370"/>
    <path fill="#c8372d" d="M394 402 L418 398 L416 412 L397 414Z"/><path fill="url(#rambut)" d="M398 413 L415 411 Q420 432 404 446 Q396 430 398 413Z"/>
  </g>
  <g data-lapis="ahoge"><path fill="#2f6f69" d="M296 136 C286 96 316 74 346 88 C324 92 312 108 314 138Z"/></g>
  <g data-lapis="hiasan">
    <path fill="none" stroke="#fbf3e4" stroke-width="13" stroke-linecap="round" d="M190 232 C180 92 420 92 410 232"/>
    <path fill="none" stroke="#d8c8ab" stroke-width="3" stroke-linecap="round" d="M198 226 C192 104 408 104 402 226"/>
    <rect x="166" y="222" width="36" height="74" rx="17" fill="#fbf3e4"/><rect x="172" y="234" width="13" height="50" rx="6" fill="#c8372d"/>
    <rect x="398" y="222" width="36" height="74" rx="17" fill="#fbf3e4"/><rect x="415" y="234" width="13" height="50" rx="6" fill="#c8372d"/>
    <g stroke="#7f1d18" stroke-width="1.5" fill="#c8372d"><ellipse cx="366" cy="186" rx="9" ry="8"/><ellipse cx="381" cy="199" rx="9" ry="8"/><ellipse cx="363" cy="204" rx="9" ry="8"/></g>
    <g fill="#fff" opacity=".8"><circle cx="363" cy="183" r="2"/><circle cx="378" cy="196" r="2"/><circle cx="360" cy="201" r="2"/></g>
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
    const leher = putar(rot, 300, 400);
    T("belakang", h.x * .4, hy, `${leher} ${putar(r.x * .3, 300, 200)}`);
    T("badan", 0, napas);
    T("tangan", 0, -napas * .4);
    T("kepala", h.x, hy, leher);
    T("wajah", h.x * .5, h.y * .5);
    T("depan", h.x * 1.25, hy + h.y * .15, `${leher} ${putar(r.x * .12, 300, 150)}`);
    T("samping-ki", h.x * 1.1, hy, `${leher} ${putar(r.x * .8, 200, 230)}`);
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
    const dasar = 309 - k.bawah * 22, puncak = 252 + jepit(k.atas, -.1, 1) * 50;
    const atas = puncak + (dasar - puncak - 1) * tutup;
    // Titik luar mata sedikit lebih tinggi: tatapan tajam khas orang gengsian.
    const dlm = x - arah * 25, lr = x + arah * 29, yd = Math.max(atas + 14, dasar - 22) * (1 - tutup) + dasar * tutup;
    const yl = yd - 5 * (1 - tutup), kA = 2 * atas - (yd + yl) / 2, kB = 2 * dasar - (yd + yl) / 2;
    const bentuk = `M${dlm} ${yd} C${dlm + arah * 6} ${(kA + atas) / 2} ${lr - arah * 12} ${(kA + atas) / 2} ${lr} ${yl} C${lr - arah * 6} ${(kB + dasar) / 2} ${dlm + arah * 10} ${(kB + dasar) / 2} ${dlm} ${yd}Z`;
    isi("bentuk", bentuk); isi("putih", bentuk);
    const a1 = (kA + atas) / 2;
    isi("bulu", `M${dlm - arah} ${yd + 1} C${dlm + arah * 5} ${a1 - 5} ${lr - arah * 13} ${a1 - 8} ${lr + arah * 7} ${yl - 7} L${lr + arah * 3} ${yl - 1} L${lr + arah * 8} ${yl + 2} L${lr - arah} ${yl + 3} C${lr - arah * 13} ${a1 + 3} ${dlm + arah * 7} ${a1 + 3} ${dlm - arah} ${yd + 1}Z`);
    isi("bawah", `M${lr - arah * 4} ${yl + 9 * (1 - tutup)} Q${x + arah * 10} ${dasar + 2} ${x - arah * 4} ${dasar + 1}`);
    isi("lipat", `M${dlm + arah * 7} ${atas - 5} Q${x + arah * 4} ${atas - 13} ${lr - arah * 2} ${atas - 1}`);
    this.$(`[data-iris="${s}"]`).setAttribute("transform", `translate(${(px * 7).toFixed(2)} ${(py * 5).toFixed(2)})`);
    this.$(`[data-bayang="${s}"]`).setAttribute("y", (atas - 20).toFixed(1));
    const yi = 236 + k.dalam, yo = 236 + k.luar;
    isi("alis", `M${x - arah * 22} ${yi} Q${x + arah * 6} ${(yi + yo) / 2 - 9} ${x + arah * 29} ${yo + 2}`);
  }

  gambarMulut(b) {
    const k = this.kini, w = k.lebar + b * 3, y = 349, c = k.lengkung * (1 - b * .5);
    // Tertutup: segaris. Terbuka: bibir atas dan bawah berpisah.
    const atas = y + c * .9 - b * 3, bawah = y + c + b * 27;
    const d = `M${300 - w} ${y - c * .5} Q300 ${atas} ${300 + w} ${y - c * .5} Q${300 + w * .7} ${bawah} 300 ${bawah} Q${300 - w * .7} ${bawah} ${300 - w} ${y - c * .5}Z`;
    const garis = `M${300 - w} ${y - c * .5} Q300 ${y + c * 1.4} ${300 + w} ${y - c * .5}`;
    const terbuka = b > .06, m = this.$("[data-mulut]");
    m.setAttribute("d", terbuka ? d : garis);
    m.setAttribute("fill", terbuka ? "#7c2323" : "none");
    this.$("[data-mulut-klip]").setAttribute("d", terbuka ? d : "M0 0");
    this.$("[data-lidah]").setAttribute("cy", bawah);
    this.$("[data-taring]").setAttribute("transform", `translate(${w - 18} ${atas - 341})`);
  }
}
