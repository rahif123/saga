# Tsumii

**Bagaimana rasanya punya teman di laptop yang tahu kamu sedang apa, dan punya pendapat soal itu?**

Tsumii adalah teman virtual tsundere untuk Windows. Dia melihat jendela yang sedang kamu buka, berbicara bahasa Jepang dengan subtitle Indonesia seperti di anime, dan sesekali menyeletuk sendiri: saat kamu kabur dari kodingan ke YouTube, kelamaan main game, atau masih kerja jam satu pagi.

![Tsumii menegur karena pindah ke YouTube](media/kesal.png)

Tsumii karakter orisinal. Seluruh geraknya (kedip, lirikan, alis, bibir, rambut, napas) berasal dari **satu ilustrasi** yang dilenturkan langsung di GPU lewat shader WebGL, tanpa Live2D.

## Cara kerja

```
jendela aktif ──> saringan privasi ──> aturan "patut dikomentari?" ──┐
 (tiap detik)      (judul dibuang)        (kode biasa, bukan AI)     ├─> Claude ─> suara ─> mulut & ekspresi
suara / tulisanmu ───────────────────────────────────────────────────┘
```

- **Kapan bicara ditentukan kode, apa yang dikatakan ditentukan Claude.** Kegiatan harus menetap 20 detik dan ada jeda minimal 4 menit antar celetukan. Jadi dia tidak cerewet dan jatah Claude tidak terbuang.
- **Otaknya tidak punya tangan.** Claude dijalankan tanpa alat apa pun, jadi judul jendela yang berisi perintah jahat tidak bisa menyentuh komputermu.
- **Jawaban dialirkan.** Begitu Claude selesai menulis kalimat pertama, teksnya tampil dan suaranya dibuat, sementara kalimat berikutnya masih ditulis. Di laptop pembuatnya kalimat pertama siap sekitar 1,2 detik; suara gratis Edge menambah 2,5 sampai 5 detik.
- **Geraknya bertahap.** Mata bergerak dulu, kepala menyusul, rambut paling akhir. Bukaan mulut mengikuti keras suara.

## Menjalankan

Butuh Windows, Python 3.12 ke atas, Chrome atau Edge, dan [Claude Code](https://claude.com/claude-code) yang sudah login.

Klik dua kali `jalankan.bat`; Tsumii terbuka di Edge (Firefox tidak mendukung mik dan jendela kecilnya). Tombol **Tempel di layar** memindahkan Tsumii ke jendela kecil yang selalu di atas.

Untuk mengatur nama panggilan, suara, jeda, atau daftar rahasia, salin `setelan.contoh.json` menjadi `setelan.json`.

Ingin melihat tampilannya saja? Buka `http://127.0.0.1:8765/?demo`. Dialog demo ditulis tangan dan layar tidak dipakai.

### Mengajak bicara lebih dulu

Tsumii menyambung obrolan yang berhenti dan membuka topik baru sendiri, sekitar tiap 2,5 menit. Kalau tidak dijawab, dia makin jarang memulai (sampai sekitar 20 menit sekali). Dia diam saat kamu di aplikasi chat atau rapat, membuka jendela rahasia, atau tidak menyentuh laptop. Atur lewat `jeda_inisiatif_detik`; nilai `0` mematikannya.

### Subtitle di layar

Saat jendela Tsumii tertutup aplikasi lain, terjemahannya melayang di bagian bawah layar. Kliknya tembus dan tidak merebut fokus. Kamu tetap bicara atau menulis dalam bahasa Indonesia. Kalau ingin Tsumii berbicara bahasa Indonesia, ubah `bahasa_suara` menjadi `"id"`.

### Suara

Dipakai berurutan; yang tidak tersedia dilewati.

1. **ElevenLabs**: isi `ELEVENLABS_API_KEY` di `.env` dan `suara_elevenlabs` di `setelan.json`.
2. **[AivisSpeech](https://github.com/Aivis-Project/AivisSpeech-Engine)**, berjalan di laptop tanpa jatah. Pasang mesinnya beserta suara [花音](https://hub.aivis-project.com/aivm-models/a670e6b8-0852-45b2-8704-1bc9862f2fe6). Tsumii menyalakannya saat jatah ElevenLabs menipis dan mematikannya saat ditutup. Suara dan letaknya diatur lewat `suara_aivis` dan `aivis_exe`.
3. **Microsoft Edge**, tanpa pemasangan.

Kalau AivisSpeech butuh lebih dari 5 detik per kalimat, ia mungkin memakai grafis bawaan. Pilih kinerja tinggi untuk `run.exe` di Setelan Windows > Tampilan > Grafis.

Kredit suara: AivisSpeech: 花音.

## Privasi

| Data | Ke mana |
|---|---|
| Nama program, judul jendela, lama kegiatan | Claude, hanya saat Tsumii bicara |
| Teks jawaban Tsumii | ElevenLabs atau layanan suara Microsoft Edge; tidak ke mana-mana saat memakai AivisSpeech |
| Suaramu, kalau mik dipakai | Layanan pengenal suara milik browser |

Isi layar dan ketikan tidak pernah dibaca, dan Tsumii tidak menyimpan catatan aktivitas. Judul dari aplikasi chat, email, dan pengelola sandi dibuang di laptop, begitu juga judul yang memuat kata seperti bank, login, atau InPrivate. Pantauan bisa dijeda kapan saja. Server hanya menerima sambungan dari laptop itu sendiri dan menolak situs lain.

Saringan ini berbasis daftar, jadi tidak sempurna. Tambahkan kata milikmu di `setelan.json`.

## Batasan

- Tsumii hanya tahu judul jendela, bukan isinya.
- Tidak bisa dipakai tanpa internet.
- `edge-tts` memakai layanan Microsoft secara tidak resmi. Kalau layanan itu berubah, Tsumii memakai suara browser.

## Uji

```
.venv\Scripts\python -m unittest uji.test_saga
```
