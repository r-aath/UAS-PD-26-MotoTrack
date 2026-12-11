# MotoTrack
![MotoTrack Banner](assets/banner.png)

Sistem manajemen antrian untuk bengkel berbasis Python, tkinter, dan CustomTkinter. Sistem membantu pengelolaan antrian, pencatatan kendaraan dan layanan, nomor antrean otomatis, pembagian ke _service bay_, serta pemantauan status secara real-time.

Proyek Akhir UAS Pemrograman Dasar 2026.

## Fitur Utama

- Pendaftaran kendaraan lewat form pop-up bergaya CustomTkinter
- Tampilan admin, form, dan dialog konsisten melalui tema bersama
- Layar publik berkontras tinggi dengan status bay dan antrean real-time
- Ikon aplikasi MotoTrack pada jendela utama dan pop-up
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

## Cara Menjalankan

**Kebutuhan:** Python 3.10 atau lebih baru, CustomTkinter, dan Pillow.

```bash
git clone https://github.com/r-aath/UAS-PD-26-MotoTrack.git
cd UAS-PD-26-MotoTrack
pip install -r requirements.txt
python main.py
```

Di macOS/Linux, jika `python` tidak dikenali, pakai `python3 main.py`.

**Catatan platform:**
- **Windows:** tkinter sudah ikut terinstal bersama Python dari python.org (pastikan opsi *tcl/tk* tidak dicentang off saat instalasi).
- **Linux:** jika muncul `No module named 'tkinter'`, jalankan `sudo apt install python3-tk`.
- **macOS:** gunakan Python dari python.org atau Homebrew (`brew install python-tk`).

Folder `data/`, `exports/`, dan `tickets/` dibuat otomatis saat program pertama kali dijalankan.

## Pengujian

```bash
python -m unittest discover -v
```

## Struktur Proyek

```
mototrack/
├── main.py         # GUI utama dan jendela pop-up
├── manager.py      # QueueManager: antrian, status, ETA
├── models.py       # Service, Customer, Bays
├── storage.py      # Storage: baca/tulis file
├── data/
│   ├── state.json     # data utama
│   └── activity.log   # log aktivitas
├── exports/           # riwayat layanan harian (.csv)
├── tickets/           # tiket per nomor antrian (.txt)
└── assets/
    ├── theme.py          # warna, font, tema, dan ikon
    ├── MotoTrack.png     # logo aplikasi
    └── MotoTrack_Icon.ico # ikon jendela
```
## Kelompok
 
| Nama | NIM | Bagian |
| --- | --- | --- |
| Hendarwan Raditya Harsinanto | 26031554066 | Source Code Aplikasi |
| Ricky | 26031554088 | Laporan Akhir Proyek |
| Arory Putra Setiaboma | 26031554142 | UI/UX Aplikasi |
 
Dosen pengampu: Sabrina Amelialevi, S.Kom, M.Kom