# PRD: MotoTrack, Sistem Manajemen Antrean Bengkel

Proyek UAS Pemrograman Dasar 2026. Python + tkinter. Penyimpanan JSON, CSV, dan LOG.

## 1. Ringkasan

**MotoTrack** adalah sistem manajemen antrean untuk bengkel (motor/mobil). Sistem dapat melacak durasi layanan servis hingga tracking status kendaraan, bukan cuma nomor antrean. Terdapat dua layar: **Admin** (admin bengkel mengelola tiket dan status) dan **Publik** (layar ruang tunggu, menampilkan nomor antrian yang sedang dikerjakan).

## 2. Masalah dan Tujuan

**Masalah:** Pelanggan bengkel tidak tahu urutan antrean, progres kendaraannya, dan estimasi kapan servis selesai. Admin biasanya mencatat manual dan harus mengabari pelanggan satu per satu, namun tentu tidak efektif dan efisien.

**Tujuan:**

- Nomor antrean otomatis per jenis layanan.
- Pelanggan bisa lihat siapa yang sedang dikerjakan dan siapa berikutnya.
- Admin bisa mendaftarkan kendaraan, mengubah status servis, dan membatalkan tiket dengan efisien.
- Estimasi selesai berdasarkan durasi normal layanan dan jumlah service bay aktif.
- Pelanggan dikabari lewat WhatsApp setiap status berubah.
- Riwayat status per tiket dan statistik tersimpan.

## 3. Pengguna

- **Admin bengkel:** mendaftarkan kendaraan dan mengisi data tiket, mengubah status servis, mengirim kabar via WhatsApp, mengonfirmasi kendaraan sesuai nomor antrean saat pengambilan, melihat statistik.
- **Pelanggan:** melihat layar publik di ruang tunggu dan menerima pesan WhatsApp dari admin.

## 4. Fitur

**Fitur Utama:**

- Pendaftaran kendaraan lewat form pop-up
- Multi jenis layanan bengkel, masing-masing punya prefix nomor dan durasi estimasi (misal SR001: servis rutin, GO001: ganti oli).
- Multi _service bay_, bisa diaktifkan atau dinonaktifkan.
- Antrean diambil FIFO, status tiket berjalan: Terdaftar → Dikerjakan → Selesai → Diambil (opsional Batal).
- ETA = sisa waktu service bay yang paling cepat kosong + durasi tiket sendiri
- Layar publik auto-refresh tiap 1 detik.
- Penyimpanan permanen (data tidak hilang saat app ditutup).
- Riwayat layanan dan jumlah pelanggan.

* Tiket servis dengan data: nomor antrean, plat nomor, jenis kendaraan, nama customer, no HP (WA), jenis layanan, service bay, estimasi selesai, status, timestamp.
* Export tiket ke file TXT, satu file per tiket. Format ada di bagian 6.
* Export rekap layanan harian ke CSV.
* Tombol **Update via WA** di layar admin: membuka `wa.me/<no HP>?text=<pesan>` (no HP dinormalisasi 08xx → 628xx), dipakai tiap perubahan status (Terdaftar, Dikerjakan, Selesai, Diambil, Dibatalkan). Admin melakukan send manual dari akun WhatsApp yang login di device admin.
* Log aktivitas ke file LOG.

**Nice to Have:**

- Background image dan logo di layar publik (Canvas).
- Export tiket ke bentuk gambar, dalam PNG/PDF
- Pengiriman WA otomatis (WhatsApp Business Cloud API).

**Future Work:**

- Live status online via QR.
- Export tiket PNG atau PDF, dan QR pada tiket.


## 5. Pemetaan ke Pedoman UAS

- **GUI:** tkinter, window admin (`Tk`) dan layar publik (`Toplevel`).
- **Pengolahan file:** aktivitas di LOG (append), export CSV, dan data utama di JSON. Detail di bagian 6.
- **Class:** `Service`, `Customer`, `Bay`, `QueueManager`, `Storage`, `AdminWindow`, `PublicDisplay`, `RegistrationForm`.
- **Kondisi dan perulangan:** validasi status, loop panel service bay, loop antrean, dan hitung ETA.

## 6. Arsitektur Penyimpanan

Penyimpanan dengan file: JSON untuk data utama, CSV untuk export, LOG untuk log aktivitas. Semua logika baca-tulis file ada di class `Storage`.

Tiket servis disimpan di `state.json` bersama no HP dan riwayat status per tiket.

**Format tiket:**

```
================================
        BENGKEL KO RICKY
================================
NO ANTREAN : SR001
TANGGAL    : 30 Nov 2026 10:15
--------------------------------
CUSTOMER   : David
NO HP      : 0812-3456-7890
KENDARAAN  : Motor
PLAT       : L 1234 XY
LAYANAN    : Servis Rutin
--------------------------------
     Simpan nota ini untuk
     pengambilan kendaraan.
================================
      powered by MotoTrack      
================================
```

Tiket dibuat oleh `Storage` (satu file per tiket di folder `tickets/`). Isi yang sama dipakai sebagai teks pesan WhatsApp lewat `wa.me`.

**Struktur folder:**

```
mototrack/
├── main.py         # GUI Utama
├── manager.py      # QueueManager: antrian, status, ETA
├── models.py       # Service, Customer, Bays
├── storage.py      # Storage: baca/tulis file
├── data/
│   ├── state.json     # data utama
│   └── activity.log   # log aktivitas
├── exports/           # riwayat layanan harian (.csv)
├── tickets/           # tiket per nomor antrian (.txt)
└── assets/            # elemen statik UI aplikasi
```
- `main.py`: titik masuk program. Berisi `AdminWindow`, `PublicDisplay`, dan `RegistrationForm`. Memuat modul `QueueManager` dan `Storage`.
- `manager.py`: class `QueueManager`, logika utama aplikasi. Mengurus ambil nomor, panggil, selesai, batal, dan hitung ETA. Tidak menyentuh GUI maupun file.
- `models.py`: class data `Service`, `Customer`, dan `Bay`, termasuk konversi ke dan dari dict untuk JSON. Hanya menyimpan data, tanpa logika antrean.
- `storage.py`: class `Storage`, satu-satunya yang membaca dan menulis file. Menyimpan dan memuat `state.json`, menambah baris ke `activity.log`, export CSV, dan menulis tiket.
- `data/state.json`: services, bays, nomor antrean terakhir, dan semua customer.
- `data/activity.log`: log aktivitas.
- `exports/rekap_YYYY-MM-DD.csv`: rekap harian layanan yang sudah selesai.
- `tickets/SR001.txt`: tiket servis dalam format TXT, satu file per tiket.
- `assets/`: background dan logo.

**Aliran data:**

- Tiap aksi admin: state di memori berubah, `Storage.save()` menulis `state.json` (ke file sementara dulu, lalu `os.replace`, supaya file tidak rusak kalau program crash), dan `Storage.log()` menambah satu baris ke `activity.log`.
- Buka app: `Storage.load()` membaca `state.json`, lalu memulihkan antrean dan service bay yang sedang melayani.
- Export: tombol di admin, loop semua customer berstatus `done`, tulis dengan `csv.writer`.

## 7. User Flow

**Flow A: Pelanggan datang (Admin)**

1. Pelanggan datang ke bengkel dengan kendaraannya.
2. Admin mengisi form pendaftaran: plat nomor, jenis kendaraan, nama, no HP, dan layanan.
3. Sistem membuat nomor antrean, status `Terdaftar`, dan menghitung estimasi selesai.
4. Antrean muncul di tabel admin dan di daftar "Berikutnya" layar publik.
5. Admin klik **Kirim via WA**, lalu menekan send manual. Tiket diexport ke file TXT.

**Flow B: Memanggil dan melayani (Admin)**

1. Service bay kosong, admin klik **Panggil**.
2. Sistem mengambil tiket `Terdaftar` paling awal, status menjadi `Dikerjakan`, waktunya dicatat di riwayat status.
3. Nomor tampil pada layar publik. Admin update status ke pelanggan via WA.
4. Servis selesai, admin klik **Selesai**, status menjadi `Selesai`, lalu update WA "siap diambil".
5. Pelanggan mengambil kendaraan. Admin mencari tiket lewat no antrean atau plat, lalu status menjadi `Diambil`.
6. Ulangi dari langkah 1.

**Flow C: Pelanggan batal (Admin)**

1. Admin pilih baris di tabel antrean, klik **Batalkan**.
2. Status menjadi `Batal`, antrean di belakangnya naik, ETA dihitung ulang.

**Flow D: Service bay tutup atau buka (Admin)**

1. Admin mencentang atau menghapus centang **Aktif**.
2. ETA dihitung ulang dengan jumlah service bay aktif yang baru. Layar publik menampilkan "TUTUP" untuk service bay nonaktif.

**Flow E: Pelanggan melihat layar (Publik)**

1. Layar menampilkan nomor yang sedang dilayani dan antrean berikutnya.
2. Layar refresh otomatis tiap 1 detik.

**Flow F: Buka dan tutup aplikasi**

1. Buka app: baca data dari state.json, pulihkan antrean dan service bay.
2. Setiap aksi langsung disimpan, jadi tutup app kapan saja tidak menghilangkan data.

## 8. Pembagian Tugas

1. **Backend Aplikasi:** <br>Membuat `main.py`, `models.py`, `manager.py`, `storage.py`, hingga arsitektur penyimpanan `JSON`, `CSV`, `LOG`. 
2. **Laporan Akhir Proyek:** <br>Menyusun laporan (pendahuluan, penjelasan aplikasi, penggunaan aplikasi, pengujian, kesimpulan, referensi) dan bagian implementasi (penjelasan program dan listing code).
3. **Frontend Aplikasi:** <br>Mendesain tampilan (UI) dan alur penggunaan (UX) aplikasi, mencakup tata letak, color pallete, user flow, dan konsistensi keseluruhan UI.

## 9. Kriteria Selesai

- Fungsional: semua fitur inti jalan tanpa error, status mengikuti alur, nomor antrean unik, ETA sesuai kasus uji.
- Data: data bertahan setelah aplikasi ditutup, log, export CSV, dan tiket TXT terbentuk.
- Ketahanan: input salah atau antrean kosong ditangani dengan pesan, bukan crash.
- Pengguna: admin tidak mencatat manual, pelanggan melihat posisi dan estimasi di layar publik, update status WA diterima.
- Pengujian: checklist 10 skenario uji, target semua lulus.