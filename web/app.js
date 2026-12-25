import { Karakter } from "./karakter.js";
import { ADEGAN, JAWAB_DEMO } from "./demo.js";

const $ = (id) => document.getElementById(id);
const DEMO = !(["127.0.0.1", "localhost"].includes(location.hostname) && location.port !== "")
  || new URLSearchParams(location.search).has("demo");

// Dibuka dari badan di pojok layar: halaman ini hanya untuk mik dan pengaturan, tidak bersuara.
const PANEL = new URLSearchParams(location.search).has("panel");

const saga = new Karakter($("saga"));
let keadaan = "diam";            // diam | dengar | mikir | bicara
let konteks, analis, sumber, pip, ws, memantau = true, denyutSuara = 0, sudahBangun = false;

// --- gerak ---------------------------------------------------------------
const gelombang = new Uint8Array(512);
function bingkai(ms) {
  let tuju = 0;
  if (sumber && analis) {
    analis.getByteTimeDomainData(gelombang);
    let j = 0;
    for (const v of gelombang) j += ((v - 128) / 128) ** 2;
    tuju = Math.min(1, Math.max(0, Math.sqrt(j / gelombang.length) - .012) * 5.5);
  } else if (denyutSuara) {
    // Suara browser tidak bisa diukur, jadi mulutnya memakai irama suku kata.
    tuju = Math.max(0, Math.sin((ms - denyutSuara) / 52)) * (.35 + .3 * Math.sin(ms / 190));
  }
  saga.mulut += (tuju - saga.mulut) * (tuju > saga.mulut ? .55 : .3);
  saga.langkah(ms);
  // Tab yang tertutup jendela lain dihentikan browser; jendela mini punya detaknya sendiri.
  (pip ?? window).requestAnimationFrame(bingkai);
}
requestAnimationFrame(bingkai);

function ikutiMouse(w) {
  w.addEventListener("pointermove", (e) => {
    const k = $k("saga").getBoundingClientRect();
    saga.lihat((e.clientX - k.x - k.width / 2) / (k.width / 2), (e.clientY - k.y - k.height * .4) / (k.height / 2));
  });
  w.document.documentElement.addEventListener("pointerleave", () => saga.lihat(0, 0));
}
const $k = (id) => pip?.document.getElementById(id) ?? $(id);

function aturWaktu() {
  const j = new Date().getHours();
  $k("jendela").dataset.waktu = j < 5 || j >= 18 ? "malam" : j < 9 ? "pagi" : j < 16 ? "siang" : "sore";
}
aturWaktu();
setInterval(aturWaktu, 60_000);
ikutiMouse(window);

// --- bicara --------------------------------------------------------------
function tulis(teks, kelas = "", asli = "") {
  $k("asli").hidden = !asli;
  $k("asli").textContent = asli || "";
  const u = $k("ucapan");
  u.className = kelas;
  u.textContent = teks || "…";
}

function aturKeadaan(k) {
  keadaan = k;
  $("mik").textContent = k === "dengar" ? "Mendengarkan…" : k === "bicara" ? "Potong" : k === "mikir" ? "Berpikir…" : "Bicara";
  $("mik").setAttribute("aria-pressed", k === "dengar");
  $("mik").disabled = k === "mikir" || (!Pengenal && k !== "bicara");
}

function selesaiBicara() {
  sumber = null;
  denyutSuara = 0;
  aturKeadaan("diam");
  setTimeout(() => { if (keadaan === "diam") saga.ekspresi("netral"); }, 2500);
  if ($("terus").checked) setTimeout(dengar, 350);   // jeda agar gema suaranya tidak ikut terdengar
}

// Satu ucapan terdiri dari beberapa kalimat yang datang bertahap dari server.
let ucapan = null;      // { id, antrean, akhir, jalan }
function ucap(d) {
  if (!sudahBangun) { tertunda = [d]; return; }
  if (!gumaman) berhentiBicara();
  pengenal?.abort();
  saga.ekspresi(d.ekspresi);
  if (!gumaman) tulis(d.kalimat ?? d.teks);
  aturKeadaan("bicara");
  ucapan = { id: d.id, antrean: [], akhir: false, jalan: false };
  tambah(d);
}
function lanjut(d) {
  if (!sudahBangun) tertunda.push(d);
  else if (ucapan && ucapan.id === d.id) {           // ucapan yang sudah dipotong diabaikan
    if (d.jenis === "selesai") {
      ucapan.akhir = true;
      if (!ucapan.jalan) putar(ucapan);
      return;
    }
    tambah(d);
  }
}
function tambah(d) {
  ucapan.antrean.push({ teks: d.kalimat ?? d.teks, asli: d.asli, ekspresi: d.ekspresi, audio: d.audio });
  ucapan.akhir = d.akhir ?? true;
  if (!ucapan.jalan) putar(ucapan);
}

async function putar(u) {
  u.jalan = true;
  await gumaman;            // jangan memotong "んー…" yang sedang diucapkan
  while (ucapan === u && u.antrean.length) {
    const k = u.antrean.shift();
    saga.ekspresi(k.ekspresi);
    tulis(k.teks, "", k.asli);
    subtitelLayar(k.teks);
    await putarSatu(k, u);
  }
  u.jalan = false;
  if (ucapan === u && u.akhir) { ucapan = null; subtitelLayar(""); selesaiBicara(); }
}

// Subtitle melayang hanya bila Tsumii sedang tertutup aplikasi lain; kalau terlihat, kotak dialognya cukup.
let subtitelNyala = localStorage.getItem("subtitel") !== "mati", subtitelTampil = false;
function subtitelLayar(teks) {
  const isi = subtitelNyala && !PANEL && !pip && !document.hasFocus() ? teks : "";
  if ((!isi && !subtitelTampil) || ws?.readyState !== 1) return;
  subtitelTampil = !!isi;
  ws.send(JSON.stringify({ jenis: "subtitel", teks: isi }));
}
function aturSubtitel() {
  $("subtitel").textContent = "Subtitle di layar: " + (subtitelNyala ? "nyala" : "mati");
  $("subtitel").setAttribute("aria-pressed", subtitelNyala);
}
$("subtitel").onclick = () => {
  subtitelNyala = !subtitelNyala;
  localStorage.setItem("subtitel", subtitelNyala ? "nyala" : "mati");
  aturSubtitel();
  if (!subtitelNyala) subtitelLayar("");
};
aturSubtitel();

// Gumaman singkat selagi berpikir: diputar seketika, jawabannya menyusul.
let gumaman = null;
function bergumam(d) {
  if (!sudahBangun || keadaan !== "mikir") return;
  tulis(d.kalimat, "", d.asli);
  subtitelLayar(d.kalimat);
  gumaman = (async () => {
    const s = konteks.createBufferSource();
    s.buffer = await konteks.decodeAudioData(Uint8Array.from(atob(d.audio), (c) => c.charCodeAt(0)).buffer);
    if (keadaan !== "mikir") return;
    s.connect(analis);
    sumber = s;
    await new Promise((ok) => { s.onended = ok; s.start(); });
    if (sumber === s) sumber = null;
  })().catch((e) => console.warn("Gumaman dilewati", e)).finally(() => { gumaman = null; });
}

async function putarSatu({ teks, asli, audio }, u) {
  if (audio) {
    try {
      const biner = Uint8Array.from(atob(audio), (c) => c.charCodeAt(0));
      const s = konteks.createBufferSource();
      s.buffer = await konteks.decodeAudioData(biner.buffer);
      if (ucapan !== u) return;
      s.connect(analis);
      sumber = s;
      await new Promise((ok) => { s.onended = ok; s.start(); });
      if (sumber === s) sumber = null;
      return;
    } catch (e) { console.warn("Audio gagal diputar, memakai suara browser", e); sumber = null; }
  }
  const suara = window.speechSynthesis?.getVoices().filter((v) => v.lang.startsWith(asli ? "ja" : "id"));
  await new Promise((ok) => {
    lepas = ok;
    if (suara?.length) {
      const s = new SpeechSynthesisUtterance(asli || teks);
      s.voice = suara.find((v) => /gadis|nanami|haruka|female|damayanti/i.test(v.name)) ?? suara[0];
      s.lang = asli ? "ja-JP" : "id-ID"; s.pitch = 1.25; s.rate = 1.08;
      s.onstart = () => { if (ucapan === u) denyutSuara = performance.now(); };
      s.onend = s.onerror = ok;
      speechSynthesis.speak(s);
    } else {
      // Tanpa suara Indonesia sama sekali: subtitel dan gerak mulut saja.
      denyutSuara = performance.now();
      bisu = setTimeout(ok, 900 + teks.length * 55);
    }
  });
  if (ucapan === u) denyutSuara = 0;
}
let lepas = null, bisu = 0, tertunda = [];

function berhentiBicara() {
  ucapan = null;
  subtitelLayar("");
  denyutSuara = 0;
  clearTimeout(bisu);
  sumber?.stop();
  sumber = null;
  window.speechSynthesis?.cancel();
  lepas?.();
  lepas = null;
}

function tanya(teks) {
  berhentiBicara();
  if (DEMO) return ucap(JAWAB_DEMO);
  if (ws?.readyState !== 1) return tulis("Tsumii sedang terputus. Pastikan jendela hitamnya masih terbuka.", "galat");
  ws.send(JSON.stringify({ jenis: "tanya", teks }));
}

// --- telinga -------------------------------------------------------------
const Pengenal = window.SpeechRecognition ?? window.webkitSpeechRecognition;
let pengenal;
function dengar() {
  if (!Pengenal || keadaan !== "diam") return;
  const p = pengenal = new Pengenal();
  let hasil = "", galat = "", hening = 0;
  const kabari = (nyala) => ws?.readyState === 1 && ws.send(JSON.stringify({ jenis: "dengar", nyala }));
  p.lang = "id-ID";
  p.interimResults = true;
  p.onresult = (e) => {
    if (!hasil) kabari(true);     // Tsumii jangan menyela orang yang sedang bicara
    hasil = [...e.results].map((r) => r[0].transcript).join(" ").trim();
    if (keadaan === "dengar") tulis("Kamu: " + hasil, "mikir");
    // Browser menunggu lama sebelum yakin kamu selesai; 0,6 detik hening sudah cukup.
    clearTimeout(hening);
    hening = setTimeout(() => p.abort(), 600);
  };
  p.onerror = (e) => { galat = e.error; };
  p.onend = () => {
    clearTimeout(hening);
    kabari(false);
    if (pengenal === p) pengenal = null;
    if (keadaan !== "dengar") return;
    aturKeadaan("diam");
    if (hasil) return tanya(hasil);
    if (galat && galat !== "no-speech" && galat !== "aborted") {
      $("terus").checked = false;
      tulis(galat === "not-allowed" ? "Mik belum diizinkan. Buka ikon di kiri alamat situs, lalu izinkan mikrofon."
        : "Mik tidak bisa dipakai saat ini. Kamu tetap bisa menulis di bawah.", "galat");
    } else if ($("terus").checked) setTimeout(dengar, 300);
  };
  aturKeadaan("dengar");
  p.start();
}

const potong = () => { berhentiBicara(); selesaiBicara(); };
$("mik").onclick = () => {
  if (keadaan === "bicara") { potong(); ws?.readyState === 1 && ws.send('{"jenis":"potong"}'); }
  else if (keadaan === "dengar") pengenal?.stop();
  else dengar();
};
$("terus").onchange = (e) => { if (e.target.checked) dengar(); else if (keadaan === "dengar") pengenal?.abort(); };
$("kirim").onsubmit = (e) => {
  e.preventDefault();
  const t = $("teks").value.trim();
  if (!t || keadaan === "mikir") return;
  if (keadaan === "dengar") { aturKeadaan("diam"); pengenal?.abort(); }
  $("teks").value = "";
  tanya(t);
};
if (!Pengenal) { $("terus").disabled = true; $("mik").title = "Browser ini tidak punya pengenal suara. Pakai Chrome atau Edge."; }
aturKeadaan("diam");

// --- mata: status dari server ---------------------------------------------
function tampilLayar(d) {
  memantau = d.memantau;
  $k("nama").textContent = d.nama;
  $("lampu").classList.toggle("nyala", memantau);
  $("pantau").textContent = memantau ? "Jeda pantauan" : "Lanjutkan pantauan";
  $("pantau").setAttribute("aria-pressed", memantau);
  const a = d.aktivitas;
  $("layar").textContent = !memantau ? "Pantauan dijeda. Tsumii tidak melihat apa pun."
    : !a ? "Tsumii belum melihat jendela lain."
    : `Tsumii melihat: ${a.program} · ${a.rahasia ? "judul disembunyikan" : a.judul || "tanpa judul"} · ${a.kategori} ${Math.floor(d.lama / 60)} mnt`;
}

function sambung() {
  ws = new WebSocket(`ws://${location.host}/ws`);
  ws.onmessage = (m) => {
    const d = JSON.parse(m.data);
    if (d.jenis === "layar") tampilLayar(d);
    else if (d.jenis === "mikir") {
      if (keadaan === "dengar") { aturKeadaan("mikir"); pengenal?.abort(); }
      aturKeadaan("mikir");
      tulis("…", "mikir");
    }
    else if (d.jenis === "diam") { if (keadaan === "bicara") potong(); }
    else if (d.jenis === "gumam") bergumam(d);
    else if (d.jenis === "tulis") { if (keadaan === "mikir" && !gumaman) { tulis(d.kalimat); saga.ekspresi(d.ekspresi); } }
    else if (d.jenis === "ucap") ucap(d);
    else if (d.jenis === "lanjut" || d.jenis === "selesai") lanjut(d);
    else if (d.jenis === "galat") { aturKeadaan("diam"); $("terus").checked = false; tulis(d.teks, "galat"); saga.ekspresi("khawatir"); }
  };
  ws.onclose = () => {
    $("layar").textContent = "Terputus. Mencoba menyambung lagi…";
    $("lampu").classList.remove("nyala");
    if (keadaan === "mikir") { aturKeadaan("diam"); tulis(""); }
    setTimeout(sambung, 2000);
  };
}
$("pantau").onclick = () => ws?.readyState === 1 && ws.send(JSON.stringify({ jenis: "pantau", nyala: !memantau }));

// --- jendela mini yang selalu di atas ---------------------------------------
if ("documentPictureInPicture" in window) {
  $("tempel").hidden = false;
  $("tempel").onclick = async () => {
    if (pip) return pip.close();
    const w = await documentPictureInPicture.requestWindow({ width: 360, height: 420 });
    const l = w.document.createElement("link");
    l.rel = "stylesheet"; l.href = new URL("gaya.css", location.href);
    w.document.head.append(l);
    w.document.title = "Tsumii · mini";
    w.document.body.className = "mini";
    w.document.body.append($("panggung"));
    pip = w;
    ikutiMouse(w);
    $("tempel").textContent = "Kembalikan ke sini";
    w.addEventListener("pagehide", () => {
      const p = w.document.getElementById("panggung");
      pip = null;
      $("rumah").append(p);
      $("tempel").textContent = "Tempel di layar";
      requestAnimationFrame(bingkai);
    });
  };
}

// --- mulai -----------------------------------------------------------------
if (DEMO) {
  $("demo").hidden = false;
  $("pantau").hidden = true;
  $("subtitel").hidden = true;
  $("layar").textContent = "Demo: layarmu tidak dipantau.";
  $("privasi").hidden = true;
  $("sapa").textContent = "Teman virtual yang tahu kamu sedang membuka apa, dan punya pendapat soal itu. Di demo ini kegiatannya pura-pura.";
  for (const a of ADEGAN) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = a.tombol;
    b.onclick = () => { $("layar").textContent = "Tsumii melihat (pura-pura): " + a.layar; ucap(a); };
    $("pilihan").append(b);
  }
} else sambung();

$("mulai").showModal();
$("mulai").addEventListener("cancel", (e) => e.preventDefault());
$("bangun").onclick = async () => {
  // Browser baru mengizinkan suara setelah ada klik.
  konteks = new AudioContext();
  analis = konteks.createAnalyser();
  analis.fftSize = 512;
  if (!PANEL) analis.connect(konteks.destination);
  await konteks.resume();
  sudahBangun = true;
  $("mulai").close();
  if (tertunda.length) { const [d, ...sisa] = tertunda; ucap(d); sisa.forEach(lanjut); }
  else if (DEMO) ucap({ ekspresi: "kesal", teks: "Lama sekali. Bukan berarti aku menunggu, ya." });
  else if (!PANEL) ws.readyState === 1 && ws.send(JSON.stringify({ jenis: "tanya", teks: "(baru saja membangunkanmu)" }));
};
window.__saga = { saga, ucap };   // pegangan untuk uji otomatis
