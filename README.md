# MotoTrack

Sistem manajemen antrian untuk bengkel berbasis Python + tkinter. Sistem dapat membantu pengelolaan antrian, mencatat kendaraan dan jenis layanan, membuat nomor antrian otomatis serta pembagian ke _service bay_ yang tersedia. 

Proyek Akhir UAS Pemrograman Dasar 2026.

## Fitur Utama

- Pendaftaran kendaraan lewat form pop-up
- Nomor antrean otomatis per jenis layanan
- Status tiket: `Terdaftar → Dikerjakan → Selesai → Diambil` (opsional `Batal`)
- Estimasi waktu selesai
- Countdown layanan aktif dan ETA antrean sampai mulai dilayani (`Segera` jika terlewat)
- Dua layar: **Admin** (kelola tiket) dan **Publik** (layar ruang tunggu, _auto-refresh_)
- Log aktivitas
- _Multi service bay_ yang dapat diaktifkan atau dinonaktifkan
- Penyimpanan data permanen yang dapat diambil kembali
- Rekap riwayat layanan
- Tiket Servis
- Pratinjau tiket setelah pendaftaran dengan pilihan cetak atau tidak
- Struk bertarif saat servis selesai, disertai konfirmasi untuk menghubungi pelanggan via WhatsApp
- Sistem update status kendaraan pelanggan melalui WhatsApp

## Struktur Proyek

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
## Kelompok
 
| Nama | NIM | Bagian |
| --- | --- | --- |
| Hendarwan Raditya Harsinanto | 26031554066 | Source Code Aplikasi |
| Ricky | 26031554088 | Laporan Akhir Proyek |
| Arory Putra Setiaboma | 26031554142 | UI/UX Aplikasi |
 
Dosen pengampu: Sabrina Amelialevi, S.Kom, M.Kom