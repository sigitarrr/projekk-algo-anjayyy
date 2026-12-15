# 💈 Barbershop – Sistem Manajemen & Reservasi

Aplikasi terminal (CLI) berbasis Python untuk mengelola reservasi barbershop: booking online dengan DP, walk-in, check-in, antrean, proses layanan, pembayaran, rating, hingga laporan bulanan. Seluruh data disimpan dalam file CSV.

## ✨ Fitur

**Pelanggan**
- Buat booking (pilih tanggal, capster, layanan, dan jam yang tersedia)
- Walk-in (langsung hari ini)
- Lihat status pesanan
- Reschedule (maks. 1x, minimal 24 jam sebelum jadwal) & pembatalan
- Beri rating untuk layanan yang sudah selesai

**Admin**
- Kelola capster & layanan (tambah, ubah, cari, aktif/nonaktif)
- Verifikasi DP, check-in & pelunasan, verifikasi walk-in
- Antrean & proses layanan (mulai / selesai, koreksi waktu)
- Pembatalan oleh barbershop (refund 100%)
- Riwayat transaksi & laporan bulanan
- Rekap rating per capster

## 🔄 Alur Pesanan

```
Booking  →  T-xxx (Pending, DP 50% ditahan 15 menit)
         →  B-xxx (Confirmed, DP terverifikasi)
         →  D-xxx (Checked-in, lunas)  →  Antrean  →  IN SERVICE  →  COMPLETED  →  Rating

Walk-in  →  W-xxx (Pending, bayar 100%)  →  Checked-in  →  Antrean  →  ...
```

## 📏 Aturan Operasional

| Aturan | Nilai |
|---|---|
| Jam buka | 09:00 – 21:00 |
| Istirahat | 12:00 – 13:00 |
| Hari libur | Minggu |
| Batas bayar DP | 15 menit |
| Check-in dibuka | 15 menit sebelum jadwal |
| Terlambat > 30 menit | Otomatis No-show, DP hangus |
| Batal ≥ 24 jam sebelum jadwal | DP di-refund 100% |

Aturan dapat diubah di bagian atas `csv_handler.py`.

## 🚀 Cara Menjalankan

```bash
git clone https://github.com/sigitarrr/projekk-algo-anjayyy.git
cd projekk-algo-anjayyy
pip install -r requirements.txt
python main.py
```

Jika folder `data/` belum ada, program akan membuatnya otomatis beserta semua file CSV. Bila belum ada akun admin, program akan meminta Anda membuat akun admin pertama.

## 📁 Struktur Proyek

```
├── main.py               # Menu utama
├── csv_handler.py        # Penyimpanan CSV & utilitas (waktu, slot, input)
├── customer_menu.py      # Menu pelanggan: booking, walk-in, status
├── admin_menu.py         # Login & dashboard admin, laporan
├── checkin_queue.py      # Verifikasi pembayaran, check-in, antrean
├── reschedule_cancel.py  # Reschedule & pembatalan
├── rating_module.py      # Rating capster
└── data/                 # File CSV (admin, capster, layanan, pesanan, dll.)
```

## 🛠️ Teknologi

- Python 3
- [questionary](https://github.com/tmbo/questionary) – menu interaktif
- [pyfiglet](https://github.com/pwaller/pyfiglet) – judul ASCII art
- [colorama](https://github.com/tartley/colorama) – warna terminal
