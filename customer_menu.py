"""customer_menu.py - Bagian 03: Menu Pelanggan (booking, walk-in, cek status)."""
import textwrap
import csv_handler as db
import reschedule_cancel
import rating_module


def _identitas():
    nama = ""
    while not nama:
        nama = db.ask("Nama lengkap: ")
    while True:
        hp = db.ask("No. HP: ")
        if hp.isdigit() and 9 <= len(hp) <= 15:
            return nama, hp
        print("  No. HP harus angka 9-15 digit.")


def _pilih_capster():
    aktif = [c for c in db.read("capster") if c["status_aktif"] == "Aktif"]
    if not aktif:
        print("Tidak ada capster aktif.")
        return None
    return db.pilih_satu(
        "Pilih capster (gunakan panah lalu Enter):",
        [(c["nama_capster"], c["id_capster"]) for c in aktif]
    )


def _pilih_layanan():
    aktif = [l for l in db.read("layanan") if l["status_aktif"] == "Aktif"]
    if not aktif:
        print("Tidak ada layanan aktif.")
        return None
    pilihan = [
        (f'{l["nama_layanan"]} | {db.rupiah(l["harga"])} | {l["durasi_menit"]} menit', l)
        for l in aktif
    ]
    while True:
        hasil = db.pilih_banyak(
            "Pilih layanan (↑/↓ geser, Spasi pilih, Enter selesai):", pilihan
        )
        if hasil is None:
            return None
        if hasil:
            return hasil
        print("Pilih minimal satu layanan.")


def _tampil_jam(jam):
    print("Jam mulai yang tersedia:")
    print(textwrap.fill(", ".join(jam), 56, initial_indent="  ", subsequent_indent="  "))


def _pilih_jadwal(walkin=False):
    """Loop pilih tanggal, capster, layanan, jam. Return dict atau None."""
    while True:
        if walkin:
            tgl = db.now().strftime(db.FMT_D)
            print(f"Tanggal walk-in: {tgl} (hari ini)")
        else:
            tgl = db.ask_tanggal("Tanggal (YYYY-MM-DD, 0=batal): ")
            if tgl is None:
                return None
        cap = _pilih_capster()
        if cap is None:
            return None
        lay = _pilih_layanan()
        if lay is None:
            return None
        total = sum(int(l["harga"]) for l in lay)
        dur = sum(int(l["durasi_menit"]) for l in lay)
        print(f"\nTotal harga {db.rupiah(total)} | durasi penuh {dur} menit")
        kosong = db.jam_kosong(cap, tgl, dur)
        if not kosong:
            print("Tidak ada jam tersedia (tutup/penuh/sudah lewat) pada pilihan ini.")
            if not db.yakin("Pilih ulang?"):
                return None
            continue
        _tampil_jam(kosong)
        while True:
            jam = db.ask_jam("Jam mulai HH:MM (0=pilih ulang): ")
            if jam is None:
                break
            ok, msg = db.cek_slot(cap, tgl, jam, dur)
            if ok:
                return {"tgl": tgl, "cap": cap, "lay": lay, "jam": jam, "total": total, "dur": dur}
            print("  Slot tidak tersedia:", msg)


def buat_booking():
    db.judul("BUAT BOOKING")
    nama, hp = _identitas()
    j = _pilih_jadwal()
    if not j:
        print("Booking dibatalkan.")
        return
    kode = db.next_kode("T")
    db.buat_pesanan(kode, nama, hp, j["cap"], j["tgl"], j["jam"], j["lay"], "Booking", "Pending")
    dp = j["total"] // 2
    db.catat_transaksi(kode, "DP", dp, "Menunggu", "DP 50% - menunggu verifikasi admin")
    batas = (db.now() + db.timedelta(minutes=db.HOLD_MENIT)).strftime("%H:%M:%S")
    print(f"\nSlot DITAHAN {db.HOLD_MENIT} menit (sampai {batas}).")
    print(f"Kode sementara : {kode}")
    print(f"Bayar DP 50%   : {db.rupiah(dp)} ke admin sebelum batas waktu.")
    print("Setelah admin memverifikasi, Anda mendapat kode booking tetap (B-xxx).")


def walk_in():
    db.judul("WALK-IN")
    nama, hp = _identitas()
    j = _pilih_jadwal(walkin=True)
    if not j:
        print("Walk-in dibatalkan.")
        return
    kode = db.next_kode("W")
    db.buat_pesanan(kode, nama, hp, j["cap"], j["tgl"], j["jam"], j["lay"], "Walk-in", "Pending")
    db.catat_transaksi(kode, "Walk-in", j["total"], "Menunggu", "Bayar 100% - menunggu konfirmasi admin")
    print(f"\nKode walk-in: {kode}. Bayar 100% = {db.rupiah(j['total'])} ke admin "
          f"dalam {db.HOLD_MENIT} menit. Setelah dikonfirmasi Anda masuk antrean.")


def lihat_status():
    db.judul("LIHAT STATUS")
    db.expire_pending()
    p = db.cari_pesanan(db.ask("Kode booking: "))
    if not p:
        print("Kode booking tidak ditemukan.")
    else:
        db.tampil_detail(p)


def menu_pelanggan():
    while True:
        db.expire_pending()
        db.judul("MENU PELANGGAN")
        pil = db.menu("MENU PELANGGAN", [("Buat Booking", "1"), ("Walk-in", "2"),
            ("Lihat Status", "3"), ("Batalkan / Reschedule", "4"), ("Beri Rating", "5"), ("Kembali", "6")])
        if pil is None:
            return
        if pil == "1":
            buat_booking()
        elif pil == "2":
            walk_in()
        elif pil == "3":
            lihat_status()
        elif pil == "4":
            reschedule_cancel.menu_batal_reschedule()
        elif pil == "5":
            rating_module.beri_rating()
        elif pil == "6":
            return
        else:
            print("Pilihan tidak valid.")
            continue
        db.pause()
