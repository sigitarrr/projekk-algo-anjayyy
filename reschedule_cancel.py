"""reschedule_cancel.py - Bagian 04: Pembatalan & Reschedule."""
from datetime import timedelta
import csv_handler as db


def _sisa_jam(p):
    return (db.to_dt(p["tanggal"], p["jam_mulai"]) - db.now()) / timedelta(hours=1)


def reschedule(p):
    kode = p["kode_booking"]
    if p["status_pesanan"] != "Confirmed":
        print("Reschedule hanya untuk booking berstatus Confirmed (DP terverifikasi).")
        return
    if int(p["jumlah_reschedule"]) >= 1:
        print("Reschedule maksimal 1 kali per pesanan. Syarat tidak terpenuhi.")
        return
    if _sisa_jam(p) < 24:
        print("Reschedule minimal 24 jam sebelum jadwal awal. Syarat tidak terpenuhi.")
        return
    dur = db.durasi_total(kode)
    while True:
        tgl = db.ask_tanggal("Tanggal baru YYYY-MM-DD (0=batal): ")
        if tgl is None:
            return
        kosong = db.jam_kosong(p["id_capster"], tgl, dur, abaikan=kode)
        if not kosong:
            print("  Tidak ada slot kosong pada tanggal itu untuk capster yang sama.")
            continue
        print("  Jam tersedia:", ", ".join(kosong))
        jam = db.ask_jam("Jam baru HH:MM (0=pilih ulang): ")
        if jam is None:
            continue
        ok, msg = db.cek_slot(p["id_capster"], tgl, jam, dur, abaikan=kode)
        if not ok:
            print("  Slot baru tidak valid:", msg)
            continue
        break
    dp = db.net_dibayar(kode)
    layanan = [{"id_layanan": d["id_layanan"], "harga": d["harga_saat_pesan"], "durasi_menit": d["durasi_menit"]}
               for d in db.detail_pesanan(kode)]
    baru = db.next_kode("B")
    db.buat_pesanan(baru, p["nama_pelanggan"], p["no_hp"], p["id_capster"], tgl, jam, layanan,
                    p["jenis_pesanan"], "Confirmed", int(p["jumlah_reschedule"]) + 1)
    db.catat_transaksi(kode, "Pindah_DP", -dp, "Terverifikasi", f"DP dipindahkan ke {baru}")
    db.catat_transaksi(baru, "DP", dp, "Terverifikasi", f"DP pindahan dari {kode}")
    db.update_pesanan(kode, status_pesanan="Rescheduled")
    print(f"Reschedule berhasil. Booking lama {kode}: Rescheduled. Kode baru: {baru} ({tgl} {jam}). "
          f"DP {db.rupiah(dp)} dipindahkan.")


def batal_pelanggan(p):
    kode = p["kode_booking"]
    if p["status_pesanan"] == "Pending":
        if db.yakin("Batalkan booking yang belum dibayar DP-nya?"):
            db.set_status_transaksi(kode, "DP", "Menunggu", "Gagal", "Dibatalkan pelanggan")
            db.update_pesanan(kode, status_pesanan="Cancelled")
            print("Booking dibatalkan, slot dibuka kembali.")
        return
    if p["status_pesanan"] != "Confirmed":
        print(f"Pesanan berstatus {p['status_pesanan']} tidak dapat dibatalkan oleh pelanggan.")
        return
    dp = db.net_dibayar(kode)
    refund = _sisa_jam(p) >= 24
    print("Pembatalan >=24 jam sebelum jadwal: DP di-refund 100%." if refund
          else "Pembatalan <24 jam sebelum jadwal: DP HANGUS.")
    if not db.yakin("Lanjutkan pembatalan?"):
        return
    if refund:
        db.catat_transaksi(kode, "Refund", dp, "Terverifikasi", "Refund DP 100% - batal oleh pelanggan")
    else:
        db.catat_transaksi(kode, "DP_Hangus", 0, "Terverifikasi", f"DP {db.rupiah(dp)} hangus - batal <24 jam")
    db.update_pesanan(kode, status_pesanan="Cancelled")
    print("Status: Cancelled. Slot dibuka kembali.")


def batal_barbershop(p, alasan):
    """Dipanggil admin: refund 100% tanpa pengecualian."""
    kode = p["kode_booking"]
    if p["status_pesanan"] not in ("Pending", "Confirmed", "Checked-in"):
        print(f"Pesanan berstatus {p['status_pesanan']} tidak dapat dibatalkan.")
        return False
    db.set_status_transaksi(kode, "DP", "Menunggu", "Gagal", "Dibatalkan barbershop")
    db.set_status_transaksi(kode, "Walk-in", "Menunggu", "Gagal", "Dibatalkan barbershop")
    paid = db.net_dibayar(kode)
    db.catat_transaksi(kode, "Refund", paid, "Terverifikasi", f"Dibatalkan barbershop: {alasan}")
    db.update_pesanan(kode, status_pesanan="Cancelled")
    db.update_antrean(kode, status_antrean="CANCELLED")
    print(f"{kode} Cancelled. Refund 100% = {db.rupiah(paid)}. Slot dibuka kembali.")
    return True


def menu_batal_reschedule():
    db.judul("BATALKAN / RESCHEDULE")
    db.expire_pending()
    p = db.cari_pesanan(db.ask("Kode booking: "))
    if not p:
        print("Kode booking tidak ditemukan.")
        return
    print(f"{p['kode_booking']} | {p['tanggal']} {p['jam_mulai']} | {p['status_pesanan']}")
    pil = db.menu("Pilih tindakan:", [("Reschedule", "1"), ("Pembatalan", "2"), ("Kembali", "0")])
    if pil == "1":
        reschedule(p)
    elif pil == "2":
        batal_pelanggan(p)
