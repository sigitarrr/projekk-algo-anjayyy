"""admin_menu.py - Bagian 02: Login & Dashboard Admin."""
from collections import Counter
from datetime import timedelta
import csv_handler as db
import checkin_queue as cq
import reschedule_cancel
import rating_module
import questionary


def login():
    db.judul("LOGIN ADMIN")
    for _ in range(3):
        u, pw = db.ask("Username: "), questionary.password("Password:").ask() or ""
        for a in db.read("admin"):
            if a["username"] == u and a["password"] == pw:
                print(f"Login berhasil. Selamat datang, {a['nama_admin']}!")
                return a
        print("Username/password salah.")
    print("Terlalu banyak percobaan gagal.")
    return None


# ------------------------------------------------------------ master data (capster & layanan)
def kelola_master(judul_, tabel_, prefix, kolom_id, fields):
    """fields: list (kolom, label, tipe) yang bisa diisi/diubah."""
    kolom_nama = fields[0][0]

    def tampil(rows):
        db.tabel([kolom_id] + [f[0] for f in fields] + ["status_aktif"],
                 [[r[kolom_id]] + [r[f[0]] for f in fields] + [r["status_aktif"]] for r in rows] if rows else [])
        if not rows:
            print("(kosong)")

    def pilih_id():
        return db.norm_id(prefix, db.ask(f"{kolom_id}: "))

    while True:
        db.judul(f"KELOLA {judul_.upper()}")
        pil = db.menu("Pilih menu:", [("Tambah", "1"), ("Tampilkan", "2"), ("Cari", "3"),
                                      ("Ubah", "4"), ("Aktifkan/Nonaktifkan", "5"), ("Kembali", "0")])
        if pil is None:
            return
        rows = db.read(tabel_)
        if pil == "1":
            r = {kolom_id: db.next_id(prefix, rows, kolom_id), "status_aktif": "Aktif"}
            for k, label, tipe in fields:
                r[k] = db.ask(f"{label}: ") if tipe is str else db.ask_int(f"{label}: ", 1)
                while r[k] == "":
                    r[k] = db.ask(f"{label} (wajib): ")
            rows.append(r)
            db.write(tabel_, rows)
            print(f"Ditambahkan: {r[kolom_id]}")
        elif pil == "2":
            tampil(rows)
        elif pil == "3":
            q = db.ask("Kata kunci (ID/nama): ").lower()
            tampil([r for r in rows if q in r[kolom_id].lower() or q in r[kolom_nama].lower()])
        elif pil in ("4", "5"):
            i = pilih_id()
            r = next((x for x in rows if x[kolom_id] == i), None)
            if not r:
                print("ID tidak ditemukan.")
                continue
            if pil == "4":
                for k, label, tipe in fields:
                    v = db.ask(f"{label} [{r[k]}] (Enter=tetap): ")
                    if v and (tipe is str or v.isdigit()):
                        r[k] = v
                print("Data diubah.")
            else:
                r["status_aktif"] = "Nonaktif" if r["status_aktif"] == "Aktif" else "Aktif"
                print(f"{i} sekarang {r['status_aktif']}.")
            db.write(tabel_, rows)
        elif pil == "0":
            return


def kelola_capster():
    kelola_master("Capster", "capster", "C", "id_capster", [("nama_capster", "Nama capster", str)])


def kelola_layanan():
    kelola_master("Layanan", "layanan", "L", "id_layanan",
                  [("nama_layanan", "Nama layanan", str), ("harga", "Harga (Rp)", int),
                   ("durasi_menit", "Durasi (menit)", int)])


# ------------------------------------------------------------ booking & antrean
def kelola_booking():
    while True:
        db.expire_pending()
        db.judul("KELOLA BOOKING & ANTREAN")
        pil = db.menu("Pilih menu:", [("Cari kode / daftar pesanan", "1"), ("Verifikasi DP (T-xxx)", "2"),
            ("Check-in & pelunasan (B-xxx)", "3"), ("Verifikasi walk-in (W-xxx)", "4"),
            ("Antrean & proses layanan", "5"), ("Koreksi waktu", "6"),
            ("Batalkan dengan alasan", "7"), ("Sapu no-show / kedaluwarsa", "8"), ("Kembali", "0")])
        if pil is None:
            return
        if pil == "1":
            k = db.ask("Kode (Enter = tampilkan semua): ")
            if k:
                p = db.cari_pesanan(k)
                db.tampil_detail(p) if p else print("Kode tidak ditemukan.")
            else:
                db.tabel(["Kode", "Pelanggan", "Capster", "Tanggal", "Jam", "Total", "Status"],
                         [[p["kode_booking"], p["nama_pelanggan"], p["id_capster"], p["tanggal"],
                           p["jam_mulai"], p["total_harga"], p["status_pesanan"]] for p in db.read("pesanan")])
        elif pil == "2":
            cq.verifikasi_dp(db.ask("Kode booking sementara: "))
        elif pil == "3":
            cq.proses_checkin(db.ask("Kode booking (B-xxx): "))
        elif pil == "4":
            cq.verifikasi_walkin(db.ask("Kode walk-in: "))
        elif pil == "5":
            cq.menu_antrean()
            continue
        elif pil == "6":
            cq.koreksi_waktu(db.ask("Kode booking: "))
        elif pil == "7":
            p = db.cari_pesanan(db.ask("Kode booking: "))
            if not p:
                print("Kode tidak ditemukan.")
            else:
                alasan = ""
                while not alasan:
                    alasan = db.ask("Alasan pembatalan (wajib): ")
                if db.yakin(f"Batalkan {p['kode_booking']}? Refund 100%"):
                    reschedule_cancel.batal_barbershop(p, alasan)
        elif pil == "8":
            cq.sapu_no_show()
        elif pil == "0":
            return
        db.pause()


# ------------------------------------------------------------ transaksi
def kelola_transaksi():
    while True:
        db.judul("KELOLA TRANSAKSI")
        pil = db.menu("Pilih menu:", [("Catat DP", "1"), ("Catat pelunasan (check-in)", "2"),
            ("Catat pembayaran walk-in", "3"), ("Refund", "4"), ("Riwayat pembayaran", "5"), ("Kembali", "0")])
        if pil is None:
            return
        if pil == "1":
            cq.verifikasi_dp(db.ask("Kode booking sementara (T-xxx): "))
        elif pil == "2":
            cq.proses_checkin(db.ask("Kode booking (B-xxx): "))
        elif pil == "3":
            cq.verifikasi_walkin(db.ask("Kode walk-in (W-xxx): "))
        elif pil == "4":
            p = db.cari_pesanan(db.ask("Kode booking: "))
            if not p:
                print("Kode tidak ditemukan.")
            else:
                alasan = db.ask("Alasan (wajib): ")
                if alasan and db.yakin("Refund 100% dan batalkan pesanan?"):
                    reschedule_cancel.batal_barbershop(p, alasan)
        elif pil == "5":
            k = db.ask("Kode booking (Enter = semua): ")
            k = (db.cari_pesanan(k) or {}).get("kode_booking", k.upper()) if k else ""
            db.tabel(["ID", "Kode", "Jenis", "Nominal", "Status", "Waktu", "Keterangan"],
                     [[t["id_transaksi"], t["kode_booking"], t["jenis_transaksi"], t["nominal"], t["status_pembayaran"],
                       t["waktu_transaksi"], t["keterangan"]] for t in db.read("transaksi") if not k or t["kode_booking"] == k])
        elif pil == "0":
            return
        db.pause()


# ------------------------------------------------------------ laporan
def laporan_bulanan():
    bln = db.ask("Bulan (YYYY-MM, Enter = bulan ini): ") or db.now().strftime("%Y-%m")
    pes = [p for p in db.read("pesanan") if p["tanggal"].startswith(bln) and p["status_pesanan"] not in ("Pending", "Expired")]
    trx = [t for t in db.read("transaksi") if t["waktu_transaksi"].startswith(bln) and t["status_pembayaran"] == "Terverifikasi"]
    masuk = sum(int(t["nominal"]) for t in trx if t["jenis_transaksi"] in ("DP", "Pelunasan", "Walk-in", "Pindah_DP"))
    refund = sum(int(t["nominal"]) for t in trx if t["jenis_transaksi"] == "Refund")
    selesai = [p["kode_booking"] for p in pes if p["status_pesanan"] == "COMPLETED"]
    lay = {l["id_layanan"]: l["nama_layanan"] for l in db.read("layanan")}
    hit = Counter(d["id_layanan"] for d in db.read("detail_pesanan") if d["kode_booking"] in selesai)
    db.judul(f"LAPORAN BULANAN {bln}")
    print(f"Total pesanan      : {len(pes)}")
    print(f"Selesai            : {len(selesai)}")
    print(f"Batal              : {sum(p['status_pesanan'] == 'Cancelled' for p in pes)}")
    print(f"Uang masuk         : {db.rupiah(masuk)}")
    print(f"Refund             : {db.rupiah(refund)}")
    print(f"Uang masuk bersih  : {db.rupiah(masuk - refund)}")
    top = hit.most_common(3)
    print("Layanan terlaris   : " + (", ".join(f"{lay.get(k, k)} ({v}x)" for k, v in top) if top else "-"))
    print("Rata-rata rating per capster:")
    for c in db.read("capster"):
        avg, n = rating_module.rata_rata(c["id_capster"], bln)
        print(f"  - {c['nama_capster']:<16}: {avg:.2f} ({n} rating)" if n else f"  - {c['nama_capster']:<16}: belum ada rating")


def simulasi_waktu():
    print(f"Waktu sistem saat ini: {db.now()} (offset {db.get_offset()})")
    print("Untuk uji coba (cek 15 menit, 24 jam, no-show, dll). Isi 'reset' untuk kembali ke waktu asli.")
    s = db.ask("Majukan waktu berapa menit (negatif = mundur): ")
    if s.lower() == "reset":
        db.set_offset(timedelta(0))
    elif s.lstrip("-").isdigit():
        db.set_offset(db.get_offset() + timedelta(minutes=int(s)))
    print(f"Waktu sistem sekarang: {db.now()}")


def dashboard(admin):
    while True:
        db.expire_pending()
        db.judul(f"DASHBOARD ADMIN - {admin['nama_admin']}")
        pil = db.menu("MENU ADMIN", [("Kelola Capster", "1"), ("Kelola Layanan", "2"),
            ("Kelola Booking & Antrean", "3"), ("Kelola Transaksi", "4"),
            ("Lihat Rating Capster", "5"), ("Laporan Bulanan", "6"),
            ("Simulasi Waktu", "7"), ("Logout", "8")])
        if pil is None:
            return
        if pil == "1":
            kelola_capster()
        elif pil == "2":
            kelola_layanan()
        elif pil == "3":
            kelola_booking()
        elif pil == "4":
            kelola_transaksi()
        elif pil == "5":
            rating_module.lihat_rating_capster()
            db.pause()
        elif pil == "6":
            laporan_bulanan()
            db.pause()
        elif pil == "7":
            simulasi_waktu()
        elif pil == "8":
            print("Logout.")
            return
        else:
            print("Pilihan tidak valid.")
