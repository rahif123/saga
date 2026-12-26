# Tsumii

**Bagaimana rasanya punya teman di laptop yang tahu kamu sedang apa, dan punya pendapat soal itu?**

Tsumii adalah teman virtual tsundere untuk Windows. Dia melihat jendela yang sedang kamu buka, berbicara bahasa Jepang dengan subtitle Indonesia seperti di anime, dan sesekali menyeletuk sendiri: saat kamu kabur dari kodingan ke YouTube, kelamaan main game, atau masih kerja jam satu pagi.

[![Tsumii menegur karena menonton video saat seharusnya ngoding](media/tsumii-sampul.jpg)](media/tsumii.mp4)

**[Tonton videonya (80 detik, bersuara)](media/tsumii.mp4).** Layar dan dialog di video ditulis untuk demo; badan, gerak, balon, dan mulutnya digambar kode yang sama dengan aplikasinya.

Tsumii karakter orisinal; ilustrasinya dibuat dengan ChatGPT. Seluruh geraknya (kedip, lirikan, alis, bibir, rambut, napas) berasal dari **satu ilustrasi** yang dilenturkan langsung di GPU lewat satu shader, tanpa Live2D. Shader yang sama dipakai badannya di pojok layar (OpenGL) dan halaman demonya (WebGL).

Versi chibinya tidak memakai ilustrasi itu. Dia digambar lewat kode di `alat/gambar_chibi.py` dengan kuas yang tebal-tipis dan sedikit goyang. Tiap bagian digambar tiga kali lalu diputar bergantian, jadi garisnya hidup seperti animasi gambar tangan. `saga/chibi.py` merangkai bagian-bagiannya: kaki dan tangan berputar di sendinya, rambut melentur, dan mukanya punya delapan raut.

## Cara kerja

```
jendela aktif ──> saringan privasi ──> aturan "patut dikomentari?" ──┐
 (tiap detik)      (judul dibuang)        (kode biasa, bukan AI)     ├─> Claude ─> suara ─> mulut & ekspresi
suara / tulisanmu ───────────────────────────────────────────────────┘
```

- **Kapan bicara ditentukan kode, apa yang dikatakan ditentukan Claude.** Kegiatan harus menetap 20 detik dan ada jeda minimal 2 menit antar celetukan. Jadi dia tidak cerewet dan jatah Claude tidak terbuang.
- **Otaknya tidak punya tangan.** Claude dijalankan tanpa alat apa pun, jadi judul jendela yang berisi perintah jahat tidak bisa menyentuh komputermu.
- **Jawaban dialirkan.** Begitu Claude selesai menulis kalimat pertama, teksnya tampil dan suaranya dibuat, sementara kalimat berikutnya masih ditulis. Di laptop pembuatnya kata pertama Claude keluar sekitar 0,8 detik; suaranya menambah 0,5 sampai 1 detik, atau 2,5 sampai 5 detik dengan suara gratis Edge.
- **Geraknya bertahap.** Mata bergerak dulu, kepala menyusul, rambut paling akhir. Bukaan mulut mengikuti keras suara.

## Menjalankan

Butuh Windows, Python 3.12 ke atas, Chrome atau Edge, dan [Claude Code](https://claude.com/claude-code) yang sudah login.

Klik dua kali `jalankan.bat`; Tsumii muncul di pojok layar tanpa jendela, seperti VTuber. Klik kanan lalu pilih **Jadi chibi** kalau kamu mau dia kecil dan berjalan-jalan di tepi bawah layar.

![Beberapa pose Tsumii di pojok layar](media/pojok.png)

![Tsumii versi chibi berjalan, berlari, duduk, tidur, dan diangkat](media/chibi.png)

| Lakukan | Hasilnya |
|---|---|
| Klik badannya | Menulis ke Tsumii, atau memotong ucapannya |
| Geser | Memindahkannya sepanjang tepi bawah layar |
| Klik kanan, lalu **Dengarkan aku**, atau `Ctrl+Alt+T` di mana pun | Mengobrol lewat suara |
| Bilang atau tulis "lihat layarku" | Dia melihat jendela yang sedang terbuka, lalu mengomentari atau membantu |
| "ingetin aku makan jam 7 malam" | Dia mengingatkan, dan mengomel sampai tiga kali kalau diabaikan |
| "aku mau tidur", "lanjut skripsi dulu" | Dia mengingatnya. Kalau kamu malah main game: "katanya mau tidur?" |
| Klik kanan, lalu **Menengok kalau dipanggil "Tsumii"** | Mik terus menyala, tapi dia hanya menanggapi kalau namanya kamu sebut. Klik lagi untuk mematikan miknya |
| "main suit yuk", "main bola", "tebak-tebakan", atau klik kanan, **Main bareng** | Main bersama; bolanya kamu lempar dengan mouse dan dia yang mengejar |
| "nyanyi dong", atau klik kanan, **Nyanyi dong** | Dia menyanyi. Klik dia sekali untuk menghentikannya |
| "temenin aku ngerjain laporan 25 menit" | Mode fokus: dia diam, kecuali kamu kabur ke hiburan |
| Klik kanan, lalu **Ingatan dan pengingat** | Melihat dan menghapus semua yang dia ingat |
| Klik kanan, lalu **Intip buku hariannya** | Membaca yang dia tulis tentang harimu. Dia akan protes |
| Klik kanan, lalu **Jadi chibi** atau **Jadi ukuran penuh** | Mengganti bentuk badannya |
| Klik kanan, lalu **Diam di tempat** | Menghentikan chibi yang keluyuran; selama sesi fokus dia duduk sendiri |
| Seret chibi, lalu lepaskan | Mengangkat dan menjatuhkannya; dia akan protes. Dilempar kencang, dia pusing |
| Usap kepalanya dengan kursor | Dia tersipu, membuang muka, atau menyandar; kalau masih sebal, dia menolak dulu |
| Dekati saat dia mengintip | Dia buru-buru sembunyi lagi, atau keluar menyambut kalau sedang senang |
| Klik berkali-kali | Dia ngambek: lari, bersembunyi, atau menghentak-hentakkan kaki |
| Bicara saat dia sedang bicara (mik menyala) | Dia berhenti dan mendengarkan |
| "rangkuman hari ini", atau tunggu jam 9 malam | Dia menceritakan berapa lama kamu ngoding, menonton, dan seterusnya |
| Klik kanan, lalu **Nyala saat laptop dinyalakan** | Dia bangun sendiri setiap kamu masuk Windows |
| Klik kanan | Jeda pantauan, ukuran, pindah sisi, tidurkan |

Bagian kosong di sekitarnya tembus klik. Dia menghilang saat ada game atau film layar penuh, dan tertidur kalau laptop tidak disentuh 3 menit.

**Mendengar tanpa jendela.** Ucapanmu diubah menjadi teks oleh Whisper yang berjalan di laptop, jadi rekaman suaramu tidak dikirim ke mana pun; hanya teksnya yang sampai ke Claude. Pertama kali dinyalakan, modelnya diunduh dulu.

| | Kata salah, kalimat santai | Kata salah, rekaman orang | Waktu |
|---|---|---|---|
| Prosesor: Whisper `small` (460 MB) | 35% | 37% | 0,4 detik |
| Kartu grafis NVIDIA: `large-v3-turbo` (1,6 GB) | 13% | 12% | 0,3 detik |

Diukur pada 40 kalimat santai bersuara buatan dan 24 rekaman orang dari [FLEURS](https://huggingface.co/datasets/google/fleurs), semuanya dibuat pelan, berderau, dan bergema seperti mik laptop. Untuk memakai kartu grafis, jalankan `.venv\Scripts\python -m pip install -r requirements-gpu.txt`; sisanya dipilih otomatis. Memori grafis hanya terpakai selama mik menyala. Tiga tebakan teratasnya diteruskan ke Claude, yang memilih maksud paling masuk akal dari bunyi, layar, dan isi obrolan.

Dia memiringkan kepala saat menangkap suaramu. Mik selalu mati saat Tsumii baru dinyalakan.

**Bisa disela tanpa mendengar dirinya sendiri.** Suara yang keluar dari speaker ikut direkam di memori, lalu dikurangkan dari suara mik dengan peredam gema WebRTC. Yang tersisa hanya suaramu. Supaya dia tidak berhenti gara-gara ketukan meja, sisanya harus cukup keras selama 0,3 detik dan dikenali sebagai ucapan. Dalam simulasi ruangan, dia berhenti sekitar 1,2 detik setelah disela, dan kata pertamamu bisa tidak tertangkap kalau dia sedang bicara keras. Atur lewat `bisa_disela`.

**Jendela jadi tempat bermain.** Tsumii kecil bisa melompat ke tepi atas jendela yang tidak dimaksimalkan, berjalan di atasnya, dan duduk dengan kaki menjuntai. Geser jendelanya pelan, dia ikut; sentak atau tutup, dia jatuh. Yang dibaca hanya letak dan urutan jendela.

![Tsumii mengintip dari balik taskbar dan jendela, bergelantungan, membaca, minum teh, mendengarkan musik, dan tertidur di meja](media/ulah.png)

**Punya kesibukan sendiri.** Kalau tidak diajak bicara, dia membaca, minum teh, mendengarkan musik, bermain dengan boneka kucingnya, atau memanjat tepi layar. Dia juga bersembunyi di balik taskbar, tepi layar, atau jendela, lalu mengintip. Bagian yang tertutup memang tidak digambar, jadi tetap tembus klik. Ditinggal lebih dari semenit, dia mencari pojok yang nyaman, dan bisa tertidur di meja kecilnya.

**Ingat diperlakukan bagaimana.** Elusan membuatnya senang; colekan dan lemparan membuatnya sebal. Suasana hati itu mengubah kelakuannya (menghampiri atau menghindari kursormu) dan nada bicaranya, bertahan walau dimatikan, dan mereda dalam kira-kira setengah jam.

**Rangkuman harian dihitung kode.** Program menjumlahkan lama tiap jenis kegiatan; Claude hanya merangkai kalimatnya, jadi angkanya tidak dikarang. Waktunya diatur lewat `jam_rangkuman`; nilai `0` mematikannya.

**Melihat hanya saat diminta.** Sehari-hari Tsumii cuma tahu nama program dan judul jendela. Kalau kamu menyuruhnya melihat layar, satu potret jendela terdepan dikirim ke Claude; jendela lain tidak ikut, gambarnya tidak disimpan ke disk, dan aplikasi yang dirahasiakan ditolak.

**Dipanggil tanpa menguping.** Dalam mode panggil, ucapan diubah menjadi teks di laptop, lalu dibuang di proses itu juga kalau namanya tidak disebut di awal atau di akhir kalimat. Teks yang dibuang tidak ditampilkan, tidak disimpan, dan tidak dikirim ke Claude. Sesudah dipanggil, dia mendengarkan tanpa perlu disebut lagi sampai 25 detik sejak ucapannya selesai; selama itu, ucapan siapa pun di dekat mik ikut diterima. Selagi sepi, memori kartu grafisnya dilepas (963 menjadi 99 MB) dan dimuat lagi dalam 0,2 detik begitu ada yang bicara. Pada 122 rekaman suara buatan, tidak ada panggilan yang luput dan tidak ada kalimat lain yang salah picu; aturannya disusun dari rekaman yang sama, jadi di ruangan sungguhan bisa lebih buruk.

**Peka terhadap laptopnya.** Baterai menipis, charger dicabut, internet putus, unduhan selesai, dan USB dicolok dibaca dari Windows oleh kode biasa, lalu ditanggapi dengan rekaman suara tanpa memanggil Claude. Dari folder unduhan hanya dilihat ada tidaknya berkas yang selesai; namanya tidak disimpan dan tidak dikirim. Matikan dengan `"peka_laptop": false`.

**Buku harian dari sudut pandangnya.** Tiap malam proses Claude tersendiri menulis beberapa kalimat dari hitungan kegiatan dan potongan obrolan hari itu, yang sebelumnya memang sudah dikirim ke Claude saat mengobrol. Hasilnya di `.diari.json`, paling banyak 90 halaman, dan sesekali diungkitnya. Hitungan begadang dan "berapa hari yang lalu" dihitung kode.

**Keakraban yang tumbuh pelan.** Hubungannya melewati empat tahap: masih canggung, mulai akrab, sudah terbiasa, dan sangat akrab. `saga/akrab.py` menghitungnya dari hari yang sungguh kalian lewati bersama (mengobrol, bermain, mengelus, berterima kasih). Tiap hari ada jatahnya, jadi tidak bisa dikebut; tahap terakhir butuh setidaknya 15 hari. Tahapnya tidak turun kalau dia diusili atau lama ditinggal.

| Yang berubah | Canggung | Sangat akrab |
|---|---|---|
| Cara bicara | Sopan, pakai です・ます | Spontan, meledek, pedulinya diucapkan terang-terangan |
| Seruan rekaman | "I-iya. Ada perlu apa?" | "Pas banget, aku udah ngerasa bakal dipanggil." |
| Gerak | Membuang muka, lebih sering bersembunyi, tidak mendekat | Menghampiri kursor, manja saat dielus, lebih lincah |
| Bahan obrolan | Belum menggoda | Mengungkit lelucon kalian dan memakai panggilan khusus |

Lelucon dan panggilannya diusulkan Claude lewat `@lelucon` dan `@panggilan`, lalu diperiksa kode seperti ingatan yang lain. Julukan karangannya baru boleh sejak tahap ketiga; "panggil aku Bos" selalu dituruti. Semuanya di `.akrab.json`, terlihat dan bisa dihapus lewat klik kanan, **Ingatan dan pengingat**.

**Suit yang jujur.** Tangannya diacak program sebelum tombol pilihanmu muncul, dan pemenangnya dihitung program. Claude tidak ikut campur, jadi dia tidak bisa curang.

**Ingatan yang tidak bisa dititipi orang lain.** Claude tidak menulis ke ingatan secara langsung. Dia mengusulkan lewat baris seperti `@pengingat 19:00 | makan malam`, lalu kode biasa yang memeriksa dan menyimpannya di `.ingatan.json`. Usulan hanya diterima dari ucapanmu; jawaban atas potret layar atau judul jendela tidak bisa mengubah ingatan, dan kata sandi ditolak. Kalau dia mengaku akan mengingatkan tanpa benar-benar mencatat, programnya memberi tahu kamu. Pengingat tetap berbunyi walau Claude sedang tidak bisa dihubungi, asalkan laptopnya menyala.

Lebih suka tampilan halaman biasa? Ubah `tampilan` menjadi `"jendela"`.

Untuk mengatur nama panggilan, suara, jeda, atau daftar rahasia, salin `setelan.contoh.json` menjadi `setelan.json`.

Ingin melihat tampilannya saja? Buka `http://127.0.0.1:8765/?demo`. Dialog demo ditulis tangan dan layar tidak dipakai.

### Mengajak bicara lebih dulu

Tsumii tidak menunggu ditanggapi. Kira-kira tiap 2,5 menit dia melakukan sesuatu sendiri: bercerita, menggumamkan pikirannya, bertanya, atau menyanyi. Kalau empat kali tidak dijawab, jaraknya menjadi sekitar 5 menit. Dia diam saat kamu di aplikasi chat atau rapat, membuka jendela rahasia, atau tidak menyentuh laptop. Atur lewat `jeda_inisiatif_detik`; nilai `0` mematikannya.

**Menagih janji.** "Aku mau tidur" dicatat Claude sebagai `@niat tidur | pergi`, lalu `saga/niat.py` yang menentukan kapan itu dilanggar: malah membuka hiburan, balik lagi setelah pergi sebentar, atau 10 menit kemudian masih di depan laptop. Tagihannya paling banyak tiga kali, dan tetap teringat walau laptopnya sempat dimatikan. Dalam uji, 21 dari 21 ucapan (termasuk yang mengecoh, seperti "aku nggak mau tidur") ditangani dengan benar.

**Menyanyi.** Tiga lagu akustik di `web/lagu` orisinal: lirik, melodi, dan petikan gitarnya ditulis untuk proyek ini di [`alat/buat_lagu.py`](alat/buat_lagu.py). VOICEVOX menyanyikan melodinya, lalu [Seed-VC](https://github.com/Plachtaa/seed-vc) mengganti penyanyinya menjadi suara Kanon dengan nada dan tempo yang sama. Kalau kamu mengisi folder `lagu-pribadi`, yang diputar hanya isi folder itu (90 detik pertama, atur lewat `detik_lagu`); folder itu tidak ikut ke Git. Lirik berjalannya bisa ditambahkan lewat berkas `.json` bernama sama. Selagi mik menyala dia menyanyi lebih pelan, tetapi musik yang terus berbunyi tetap bisa menenggelamkan suaramu saat menyela.

### Subtitle

Terjemahannya tampil di balon di atas kepala Tsumii. Pada tampilan `"jendela"`, saat halamannya tertutup aplikasi lain, terjemahannya melayang di bagian bawah layar. Kliknya tembus dan tidak merebut fokus. Kamu tetap bicara atau menulis dalam bahasa Indonesia. Kalau ingin Tsumii berbicara bahasa Indonesia, ubah `bahasa_suara` menjadi `"id"`.

### Suara

Dipakai berurutan; yang tidak tersedia dilewati.

1. **ElevenLabs**: isi `ELEVENLABS_API_KEY` di `.env` dan `suara_elevenlabs` di `setelan.json`.
2. **[AivisSpeech](https://github.com/Aivis-Project/AivisSpeech-Engine)**, berjalan di laptop tanpa jatah. Pasang mesinnya beserta suara [花音](https://hub.aivis-project.com/aivm-models/a670e6b8-0852-45b2-8704-1bc9862f2fe6). Tsumii menyalakannya saat jatah ElevenLabs menipis dan mematikannya saat ditutup. Kalau mesinnya mati mendadak, dia menyalakannya lagi dan menunggu, supaya suaranya tidak berganti orang di tengah obrolan. Mesinnya butuh sekitar 30 detik untuk menyala; sapaan pertamanya memakai rekaman. Suara dan letaknya diatur lewat `suara_aivis` dan `aivis_exe`.
3. **Microsoft Edge**, tanpa pemasangan.

Kalau AivisSpeech butuh lebih dari 5 detik per kalimat, ia mungkin memakai grafis bawaan. Pilih kinerja tinggi untuk `run.exe` di Setelan Windows > Tampilan > Grafis.

Kredit suara: AivisSpeech: 花音. Lagu: VOICEVOX:四国めたん, VOICEVOX:波音リツ.

## Privasi

| Data | Ke mana |
|---|---|
| Nama program, judul jendela, lama kegiatan | Claude, hanya saat Tsumii bicara |
| Teks jawaban Tsumii | ElevenLabs atau layanan suara Microsoft Edge; tidak ke mana-mana saat memakai AivisSpeech |
| Suaramu, kalau mik dipakai | Tetap di laptop; hanya teksnya yang ke Claude. Tampilan `"jendela"` memakai pengenal suara milik browser |
| Suara dari speaker, selama mik menyala | Tetap di memori laptop, hanya untuk membuang gema |
| Lama tiap jenis kegiatan | Claude, saat dirangkum |

Ketikan tidak pernah dibaca, dan isi layar hanya dilihat kalau kamu memintanya. Untuk rangkuman harian, Tsumii menyimpan jenis kegiatan dan lamanya di `.harian.json` selama 14 hari, tanpa nama program atau judul jendela; hapus lewat klik kanan, **Ingatan dan pengingat**. Buku hariannya juga bisa dihapus di sana. Judul dari aplikasi chat, email, dan pengelola sandi dibuang di laptop, begitu juga judul yang memuat kata seperti bank, login, atau InPrivate. Pantauan bisa dijeda kapan saja. Server hanya menerima sambungan dari laptop itu sendiri dan menolak situs lain.

Saringan ini berbasis daftar, jadi tidak sempurna. Tambahkan kata milikmu di `setelan.json`.

## Batasan

- Tsumii hanya tahu judul jendela, bukan isinya, kecuali kamu memintanya melihat.
- Dia tidak bisa naik ke jendela yang dimaksimalkan, karena di atasnya tidak ada tempat.
- Tidak bisa dipakai tanpa internet.
- `edge-tts` memakai layanan Microsoft secara tidak resmi. Kalau layanan itu berubah, Tsumii memakai suara browser.

## Uji

```
.venv\Scripts\python -m unittest uji.test_saga
```

## Chibi untuk halaman web

`web/chibi.js` adalah gerak chibi yang sama, ditulis ulang untuk browser. Tidak perlu server maupun Claude: kalimatnya sudah direkam di `web/suara` (dibuat `alat/suara_web.py`, suara AivisSpeech 花音).

```js
import { pasangChibi } from "./chibi.js";
const tsumii = await pasangChibi({ dasar: "/tsumii/", bahasa: "id", pijakan: () => document.querySelectorAll(".kotak") });
```

`pijakan` berisi elemen yang boleh dia naiki. Salin `chibi.js`, `chibi.webp`, `chibi.json`, dan folder `suara` ke folder `dasar`. Kalau gerak di `saga/chibi.py` diubah, ubah juga `web/chibi.js`; uji `KembarUji` membandingkan keduanya memakai Node.

