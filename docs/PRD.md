# PRD: MotoTrack, Sistem Manajemen Antrean Bengkel

**Versi dokumen:** 2.1
**Status aplikasi:** Implementasi inti selesai dan dapat dijalankan
**Proyek:** UAS Pemrograman Dasar 2026
**Teknologi:** Python 3.10+, tkinter, CustomTkinter, Pillow, JSON, CSV, dan file teks

## 1. Ringkasan Produk

MotoTrack adalah aplikasi desktop manajemen antrean untuk Bengkel Ko Ricky. Aplikasi membantu admin mencatat kendaraan, memilih satu atau beberapa layanan, membuat nomor antrean otomatis, membagi pelanggan ke dua service bay, memperbarui status servis, membuat struk tiket, dan menampilkan antrean secara real-time pada layar publik.

Pelanggan tidak perlu menunggu identifikasi manual di loket; pelanggan dapat melihat nomor yang sedang dikerjakan pada layar publik dan menerima pembaruan status melalui tautan WhatsApp. Admin mengirim pesan secara manual melalui akun WhatsApp yang terbuka di perangkat.

## 2. Masalah dan Tujuan

### Masalah

- Pelanggan tidak memiliki informasi jelas mengenai urutan antrean dan perkiraan mulai dilayani.
- Pencatatan manual pada buku atau catatan tidak terlindungi jika aplikasi ditutup atau terjadi gangguan.
- Admin sulit menghitung beban kerja setiap service bay dan ETA antrean berikutnya.
- Status kendaraan perlu dikomunikasikan kepada pelanggan satu per satu.
- Riwayat layanan sulit direkap dalam format yang siap diproses.

### Tujuan

- Menyediakan pendaftaran kendaraan dengan validasi input dan nomor antrean unik.
- Mendukung beberapa jenis layanan dalam satu tiket.
- Mengelola antrean FIFO pada service bay aktif.
- Menampilkan countdown pekerjaan dan perkiraan waktu menunggu.
- Menyimpan semua status, waktu kerja, konfigurasi bay, dan nomor urut secara permanen.
- Menghasilkan tiket TXT, struk dengan biaya, log aktivitas, dan rekap CSV.
- Memberi tautan WhatsApp yang sudah berisi pesan sesuai status pelanggan.

## 3. Pengguna

### Admin bengkel

- Mendaftarkan kendaraan dan memilih layanan.
- Melihat tabel pelanggan yang terdaftar, sedang dikerjakan, atau selesai.
- Memanggil pelanggan ke bay yang tersedia.
- Menandai layanan selesai atau dibatalkan.
- Menandai kendaraan yang sudah diambil.
- Mengaktifkan atau menonaktifkan service bay.
- Membuka pesan WhatsApp untuk pelanggan.
- Mengekspor rekap CSV dan menghapus seluruh data aplikasi.

### Pelanggan

- Mengambil nomor antrean pada tiket.
- Melihat kendaraan yang sedang dilayani dan lima antrean berikutnya.
- Melihat ETA atau status Segera pada layar publik.
- Menjalankan WhatsApp melalui tautan yang dibuka admin.

## 4. Konfigurasi dan Fitur Saat Ini

### 4.1 Layanan bawaan

| Layanan | Prefix | Durasi | Harga |
|---|---|---:|---:|
| Ganti Oli | GO | 20 menit | Rp70.000 |
| Servis Rutin | SR | 30 menit | Rp50.000 |
| Penggantian Ban | PB | 30 menit | Rp90.000 |
| Tune Up | TU | 45 menit | Rp110.000 |
| Servis Berat | SB | 120 menit | Rp230.000 |

Urutan nomor dihitung secara terpisah untuk setiap prefix. Misalnya, beberapa tiket Ganti Oli memakai GO001, GO002, dan seterusnya. Pelanggan dapat memilih lebih dari satu layanan; durasi dan biaya tiket merupakan jumlah seluruh layanan yang dipilih.

### 4.2 Service bay

- Aplikasi menyediakan dua bay bawaan: Bay 1 dan Bay 2.
- Setiap bay dapat diaktifkan atau dinonaktifkan.
- Bay aktif dapat memanggil satu pelanggan pada satu waktu.
- Tiket yang terdaftar dipanggil FIFO berdasarkan `created_at`.
- Bay yang sedang sibuk tidak dapat dipanggil kembali sebelum layanan ditandai selesai.
- Jumlah bay aktif memengaruhi pembagian ETA antrean berikutnya.
- Saat bay dinonaktifkan, layar publik menampilkan `TUTUP`.

### 4.3 Status tiket

Alur normal:

```text
Terdaftar -> Dikerjakan -> Selesai -> Diambil
                    |
                    +-> Dibatalkan
```

- **Terdaftar:** tiket baru berhasil dibuat dan masih menunggu.
- **Dikerjakan:** pelanggan dipanggil ke salah satu bay.
- **Selesai:** pekerjaan pada bay selesai dan bay menjadi tersedia.
- **Diambil:** pelanggan telah mengambil kendaraan.
- **Dibatalkan:** tiket dibatalkan. Hanya tiket berstatus Terdaftar yang dapat dibatalkan.

Tabel admin menyembunyikan tiket berstatus Diambil atau Dibatalkan, tetapi data tiket tetap disimpan untuk rekap, log, dan pemulihan saat aplikasi dibuka kembali.

### 4.4 Pendaftaran dan validasi

Form pendaftaran mewajibkan:

- Nama pelanggan
- Plat nomor
- No HP WhatsApp
- Minimal satu layanan

Pilihan kendaraan tersedia dalam mode hanya-baca: Motor atau Mobil. Plat nomor disimpan dalam huruf kapital.

Nomor HP dinormalisasi ke format Indonesia untuk WhatsApp:

- `0812-3456-7890` menjadi `6281234567890`
- `81234567890` menjadi `6281234567890`
- `6281234567890` tetap `6281234567890`

Format yang tidak menghasilkan pola `628` diikuti 8 sampai 11 digit ditolak.

### 4.5 Tampilan dan tema

- Jendela admin, form pendaftaran, dan dialog tiket menggunakan tema CustomTkinter bersama dari `assets/theme.py`.
- Tema memakai mode terang, warna oranye sebagai aksen utama, kartu putih dengan sudut membulat, serta tipografi Segoe UI.
- Layar publik tetap menggunakan palet gelap berkontras tinggi agar mudah dibaca dari jarak jauh.
- Bay yang dinonaktifkan ditampilkan sebagai `TUTUP` dengan warna merah khusus.
- Ikon MotoTrack diterapkan pada jendela utama dan seluruh pop-up.

### 4.6 Estimasi waktu

- ETA tiket yang sedang dikerjakan dihitung dari durasi gabungan layanan dikurangi waktu yang telah berjalan.
- ETA tiket menunggu dihitung dari beban bay aktif, waktu bay diperkirakan kosong, dan durasi gabungan layanan.
- Tiket yang sudah menunggu pada atau melewati waktu mulai dipanggil menampilkan `Segera`.
- Jika tidak ada bay aktif, antrean menunggu tidak diberikan ETA.
- Admin memperbarui tabel tiap 60 detik, sedangkan layar publik memperbarui perhitungan antrean tiap 2 detik dan meng-update countdown tiap 1 detik.

## 5. Fitur yang Diimplementasikan

1. Form pendaftaran kendaraan melalui dialog CustomTkinter.
2. Pemilihan banyak layanan dalam satu tiket.
3. Nomor antrean unik per prefix layanan.
4. Antrean FIFO lintas dua bay.
5. Perubahan status Terdaftar, Dikerjakan, Selesai, Diambil, dan Dibatalkan.
6. Pengaktifan dan penonaktifan bay.
7. Hitung ETA dan countdown dinamis.
8. Dua tampilan GUI: jendela admin dan layar publik dengan tema terintegrasi.
9. Pemulihan status pelanggan dan bay setelah aplikasi ditutup.
10. Penyimpanan atomik `state.json` melalui file sementara dan `os.replace`.
11. Log aktivitas dengan timestamp.
12. Tiket TXT per nomor antrean di folder berdasarkan tanggal.
13. Pratinjau tiket pada dialog; tombol Print saat ini menampilkan konfirmasi lokasi file, bukan memanggil printer perangkat.
14. Struk selesai dengan biaya gabungan layanan.
15. Konfirmasi WhatsApp setelah layanan selesai.
16. Tautan WhatsApp dengan pesan sesuai status pelanggan.
17. Ekspor rekap CSV harian.
18. Tombol Clear Data untuk menghapus state dan log.
19. Ikon aplikasi pada jendela utama dan pop-up.

## 6. Alur Penggunaan

### A. Pendaftaran pelanggan

1. Admin memilih **Daftarkan Kendaraan**.
2. Admin mengisi nama, HP, kendaraan, plat, dan satu atau beberapa layanan.
3. Sistem memvalidasi input dan menghitung total durasi serta harga.
4. Sistem membuat nomor antrean dari prefix layanan pertama.
5. Sistem menyimpan tiket, mencetak/menulis tiket ke folder tanggal, dan menampilkan pratinjau.
6. Tiket muncul pada tabel admin dan layar publik.

### B. Pemanggilan dan penyelesaian

1. Admin memilih bay aktif yang kosong.
2. Admin menekan **Panggil**.
3. Sistem mengambil tiket Terdaftar paling awal secara FIFO.
4. Status berubah menjadi Dikerjakan, timestamp panggil dicatat, dan nomor tampil pada layar publik.
5. Admin dapat memilih **Update WA** untuk membuka pesan WhatsApp kepada pelanggan.
6. Setelah pekerjaan selesai, admin menekan **Selesai** pada bay.
7. Status berubah menjadi Selesai, timestamp selesai dicatat, dan bay menjadi kosong.
8. Aplikasi membuka dialog struk serta menawarkan untuk menghubungi pelanggan.

### C. Pengambilan kendaraan

1. Admin memilih tiket Selesai pada tabel.
2. Admin menekan **Ambil**.
3. Status berubah menjadi Diambil dan tiket disembunyikan dari tabel aktif.
4. Admin dapat mengonfirmasi WhatsApp setelah pengambilan.

### D. Pembatalan

1. Admin memilih tiket berstatus Terdaftar.
2. Admin menekan **Batalkan**.
3. Status berubah menjadi Dibatalkan.
4. Admin dapat mengirim pesan pembatalan melalui WhatsApp.

### E. Pengaktifan bay

1. Admin mengubah checkbox **Aktif** pada bay.
2. Sistem menyimpan status bay ke `state.json`.
3. Perhitungan ETA diperbarui.
4. Bay dinonaktifkan ditampilkan sebagai `TUTUP` pada layar publik.

### F. Penutupan dan pembukaan aplikasi

1. Saat aplikasi dibuka, `Storage.load()` memuat urutan nomor, pelanggan, dan status bay.
2. Tiket Dikerjakan dipulihkan ke bay sesuai `counter_id`.
3. Setiap perubahan aksi utama disimpan ke `state.json`.
4. Log START ditambahkan setiap kali aplikasi dijalankan.

## 7. Arsitektur

### Modul

- `main.py`: titik masuk, form pendaftaran, dialog struk, jendela admin, dan layar publik.
- `assets/theme.py`: palet warna, font, komponen tema, pemuatan logo, dan penerapan ikon jendela.
- `manager.py`: logika antrean, pemanggilan bay, status, durasi gabungan, dan perhitungan ETA.
- `models.py`: model `Service`, `Customer`, dan `Bay`, template pesan WhatsApp, serta konversi model pelanggan.
- `storage.py`: penyimpanan JSON, log, tiket TXT, dan rekap CSV.
- `tests/test_app.py`: pengujian model, validasi nomor HP, antrean, ETA, penyimpanan, ekspor, dan alur integrasi.

### Struktur penyimpanan

```text
mototrack/
├── main.py
├── manager.py
├── models.py
├── storage.py
├── data/
│   ├── state.json
│   └── activity.log
├── exports/
│   └── recap_YYYY-MM-DD.csv
├── tickets/
│   └── YYYY-MM-DD/
│       └── NOMOR.txt
├── assets/
│   ├── theme.py
│   ├── MotoTrack.png
│   └── MotoTrack_Icon.ico
├── docs/
│   └── PRD.md
└── tests/
    └── test_app.py
```

### Contoh struktur `state.json`

```json
{
  "seq": {"GO": 4, "TU": 1, "SB": 1},
  "customers": [],
  "bays": [
    {"id": 1, "name": "Bay 1", "active": true},
    {"id": 2, "name": "Bay 2", "active": true}
  ]
}
```

Setiap pelanggan menyimpan nomor, daftar layanan, nama, HP, kendaraan, plat, status, waktu daftar, waktu panggil, waktu selesai, dan bay terkait.

### Format rekap CSV

Kolom saat ini:

```text
Kode, Nama, HP, Kendaraan, Plat, Layanan, Total Menit,
Status, Waktu Daftar, Waktu Panggil, Waktu Selesai
```

File memakai nama `recap_YYYY-MM-DD.csv`, encoding UTF-8 with BOM, dan ditulis ulang setiap kali tombol rekap ditekan pada hari yang sama.

### Format log

Setiap baris berisi:

```text
YYYY-MM-DD HH:MM:SS | ACTION | NOMOR | DETAIL
```

Tindakan saat ini meliputi `START`, `ADD`, `CALL`, `DONE`, `CANCEL`, `PICKUP`, `WA`, dan `TOGGLE`.

### Contoh tiket

Tiket berisi nama bengkel, nomor antrean, tanggal, pelanggan, nomor HP yang diformat, kendaraan, plat, daftar layanan, total biaya, dan pesan pengambilan.

## 8. Batasan Implementasi Saat Ini

- WhatsApp tidak dikirim otomatis; aplikasi membuka URL `https://wa.me/...` dan admin menekan Kirim pada WhatsApp.
- Tampilan admin, dialog, dan layar publik menggunakan token visual bersama dari `assets/theme.py`; layar publik mempertahankan palet gelap berkontras tinggi.
- Ikon tersedia dalam format `.ico` dan logo dalam format `.png`; Pillow diperlukan untuk memuat aset gambar.

## 9. Pengujian

Pengujian dijalankan dengan:

```bash
python -m unittest discover -s tests -p "test*.py" -v
```

Hasil yang diverifikasi: 35 pengujian lulus.

Bidang pengujian mencakup:

- Field model dan serialisasi Customer
- Konversi data lama `service` ke `services`
- Pemformatan template dan URL WhatsApp
- Validasi nomor HP
- Nomor antrean per prefix
- Validasi pendaftaran
- Durasi gabungan layanan
- FIFO dan kondisi bay sibuk/tidak aktif
- Perubahan status selesai, diambil, dan batal
- Format countdown dan ETA
- Penjadwalan satu atau dua bay
- Penyimpanan, pemulihan, dan pemulihan data legacy
- Penanganan JSON rusak atau hilang
- Log aktivitas
- Ekspor tiket dan CSV
- Alur integrasi register–call–finish–cancel–persist–export–log

## 10. Kriteria Selesai

- Pendaftaran berhasil untuk input valid dan ditolak untuk input wajib atau HP yang tidak valid.
- Nomor antrean unik dan bertambah secara terpisah per jenis layanan.
- Status tiket hanya mengikuti transisi yang diizinkan aplikasi.
- Antrean dipanggil FIFO oleh bay aktif yang kosong.
- ETA menghitung durasi gabungan dan beban bay aktif.
- Data pelanggan dan bay tersimpan kembali setelah aplikasi dibuka ulang.
- Tiket TXT, log, dan rekap CSV dapat dibuat pada lokasi yang ditentukan.
- Layar publik memperbarui nomor, status bay, dan ETA.
- Pengujian otomatis lulus dan tidak ada error pada skenario inti.