"""checkin_queue.py - Bagian 05 & 06: verifikasi pembayaran, check-in, antrean, proses layanan."""
from datetime import timedelta
import csv_handler as db


# ------------------------------------------------------------ verifikasi pembayaran awal
def verifikasi_dp(kode):
    db.expire_pending()
    p = db.cari_pesanan(kode)
    if not p:
        print("Kode tidak ditemukan.")
        return
    kode = p["kode_booking"]
    if p["status_pesanan"] == "Expired":
        print("DP tidak diverifikasi dalam 15 menit: GAGAL/kedaluwarsa. Slot sudah dilepas.")
        return
    if p["status_pesanan"] != "Pending" or p["jenis_pesanan"] != "Booking":
        print(f"{kode} bukan booking yang menunggu DP (status {p['status_pesanan']}).")
        return
    dp = int(p["total_harga"]) // 2
    if not db.yakin(f"DP 50% sebesar {db.rupiah(dp)} sudah diterima?"):
        return
    db.set_status_transaksi(kode, "DP", "Menunggu", "Terverifikasi", "DP 50% terverifikasi")
    baru = db.next_kode("B")
    db.rename_kode(kode, baru)
    db.update_pesanan(baru, status_pesanan="Confirmed")
    print(f"DP terverifikasi. Status: Confirmed. Kode booking: {baru}")


def verifikasi_walkin(kode):
    db.expire_pending()
    p = db.cari_pesanan(kode)
    if not p:
        print("Kode tidak ditemukan.")
        return
    kode = p["kode_booking"]
    if p["status_pesanan"] == "Expired":
        print("Pembayaran walk-in melewati batas waktu. Slot sudah dilepas.")
        return
    if p["status_pesanan"] != "Pending" or p["jenis_pesanan"] != "Walk-in":
        print(f"{kode} bukan walk-in yang menunggu pembayaran (status {p['status_pesanan']}).")
        return
    if not db.yakin(f"Pembayaran 100% {db.rupiah(p['total_harga'])} sudah diterima?"):
        return
    db.set_status_transaksi(kode, "Walk-in", "Menunggu", "Terverifikasi", "Walk-in lunas 100%")
    db.update_pesanan(kode, status_pesanan="Checked-in")
    print(f"Walk-in lunas. Antrean: {buat_antrean(kode)}")


# ------------------------------------------------------------ check-in
def _no_show(p):
    kode = p["kode_booking"]
    dp = db.net_dibayar(kode)
    db.update_pesanan(kode, status_pesanan="No-show")
    db.catat_transaksi(kode, "DP_Hangus", 0, "Terverifikasi",
                       f"No-show: DP {db.rupiah(dp)} hangus, kode tidak berlaku")


def proses_checkin(kode):
    db.expire_pending()
    p = db.cari_pesanan(kode)
    if not p:
        print("Kode tidak ditemukan.")
        return
    kode = p["kode_booking"]
    if p["status_pesanan"] != "Confirmed":
        print(f"Check-in hanya untuk status Confirmed (status saat ini: {p['status_pesanan']}).")
        return
    jadwal = db.to_dt(p["tanggal"], p["jam_mulai"])
    jam = db.ask("Waktu kedatangan HH:MM (Enter = sekarang; isi untuk koreksi keterlambatan): ")
    try:
        datang = db.to_dt(p["tanggal"], jam) if jam else db.now()
    except ValueError:
        print("Format jam tidak valid.")
        return
    if datang < jadwal - timedelta(minutes=15):
        print(f"Check-in belum dibuka. Dibuka mulai {(jadwal - timedelta(minutes=15)):%H:%M} (15 menit sebelum jadwal).")
        return
    if datang > jadwal + timedelta(minutes=30):
        _no_show(p)
        print("Terlambat >30 menit: status No-show, DP hangus, slot dibuka, kode tidak berlaku.")
        return
    sisa = int(p["total_harga"]) - db.net_dibayar(kode)
    print(f"Sisa pembayaran 50%: {db.rupiah(sisa)}")
    if not db.yakin("Pelunasan sudah diterima & diverifikasi?"):
        print("Belum lunas. Check-in ditunda.")
        return
    db.catat_transaksi(kode, "Pelunasan", sisa, "Terverifikasi", "Pelunasan 50% saat check-in")
    baru = "D" + kode[1:]
    db.rename_kode(kode, baru)
    db.update_pesanan(baru, status_pesanan="Checked-in")
    print(f"Lunas. Kode {kode} -> {baru}. Status: Checked-in. Antrean: {buat_antrean(baru)}")


def sapu_no_show():
    """Tandai otomatis booking Confirmed yang terlambat >30 menit."""
    db.expire_pending()
    n = 0
    for p in db.read("pesanan"):
        if p["status_pesanan"] == "Confirmed" and db.now() > db.to_dt(p["tanggal"], p["jam_mulai"]) + timedelta(minutes=30):
            _no_show(p)
            print(f"  {p['kode_booking']} -> No-show")
            n += 1
    print(f"Selesai. {n} booking ditandai No-show; booking kedaluwarsa dilepas otomatis.")


# ------------------------------------------------------------ antrean
def buat_antrean(kode):
    rows = db.read("antrean")
    no = db.next_id("Q", rows, "no_antrean")
    rows.append({"no_antrean": no, "kode_booking": kode, "status_antrean": "MENUNGGU",
                 "waktu_masuk": db.ws(db.now()), "waktu_mulai_layanan": "", "waktu_selesai_layanan": ""})
    db.write("antrean", rows)
    return no


def antrean_aktif():
    pes = {p["kode_booking"]: p for p in db.read("pesanan")}
    rows = [(a, pes[a["kode_booking"]]) for a in db.read("antrean")
            if a["status_antrean"] in ("MENUNGGU", "IN SERVICE") and a["kode_booking"] in pes]
    rows.sort(key=lambda x: (x[1]["tanggal"], x[1]["jam_mulai"]))   # prioritas sesuai jadwal
    return rows


def tampil_antrean():
    db.judul("ANTREAN AKTIF (urut jadwal)")
    rows = antrean_aktif()
    if not rows:
        print("Antrean kosong.")
        return rows
    db.tabel(["No", "Kode", "Pelanggan", "Capster", "Tanggal", "Jam", "Status"],
             [[a["no_antrean"], p["kode_booking"], p["nama_pelanggan"], db.nama_capster(p["id_capster"]),
               p["tanggal"], f"{p['jam_mulai']}-{p['jam_selesai']}", a["status_antrean"]] for a, p in rows])
    return rows


def _pilih(rows, status):
    kode = db.ask("Kode booking (0=batal): ")
    if kode == "0":
        return None
    kode = (db.cari_pesanan(kode) or {}).get("kode_booking", "")
    for a, p in rows:
        if p["kode_booking"] == kode and a["status_antrean"] == status:
            return a, p
    print(f"Kode tidak ada di antrean dengan status {status}.")
    return None


def koreksi_waktu(kode):
    p = db.cari_pesanan(kode)
    if not p or p["status_pesanan"] not in ("Confirmed", "Checked-in", "IN SERVICE"):
        print("Pesanan tidak ditemukan / status tidak dapat dikoreksi.")
        return
    kode = p["kode_booking"]
    print(f"{kode}: {p['jam_mulai']} - {p['jam_selesai']} (durasi {db.durasi_total(kode)} mnt)")
    pil = db.ask("1. Koreksi waktu mulai (hitung ulang estimasi selesai)  2. Koreksi estimasi selesai  0. Batal: ")
    if pil == "1" and p["status_pesanan"] != "IN SERVICE":
        jam = db.ask_jam("Waktu mulai baru HH:MM: ")
        if jam is None:
            return
        s = db.to_dt(p["tanggal"], jam)
        e = s + timedelta(minutes=db.durasi_total(kode))
        b = db.bentrok(p["id_capster"], p["tanggal"], s, e, abaikan=kode)
        if b:
            print(f"Ditolak: bentrok dengan {b['kode_booking']} ({b['jam_mulai']}-{b['jam_selesai']}).")
            return
        db.update_pesanan(kode, jam_mulai=jam, jam_selesai=e.strftime(db.FMT_T))
        print(f"Waktu mulai {jam}, estimasi selesai {e:%H:%M}.")
    elif pil == "2":
        jam = db.ask_jam("Estimasi selesai baru HH:MM: ")
        if jam is None:
            return
        if jam <= p["jam_mulai"]:
            print("Estimasi selesai harus setelah waktu mulai.")
            return
        b = db.bentrok(p["id_capster"], p["tanggal"], db.to_dt(p["tanggal"], p["jam_mulai"]),
                       db.to_dt(p["tanggal"], jam), abaikan=kode)
        if b:
            print(f"Peringatan: estimasi baru menabrak booking {b['kode_booking']} ({b['jam_mulai']}). Tetap disimpan.")
        db.update_pesanan(kode, jam_selesai=jam)
        print(f"Estimasi selesai diperbarui: {jam}")
    else:
        print("Tidak ada perubahan.")


def mulai_layanan():
    rows = tampil_antrean()
    if not rows:
        return
    pil = _pilih(rows, "MENUNGGU")
    if not pil:
        return
    a, p = pil
    kode = p["kode_booking"]
    for a2, p2 in rows:   # prioritas booking sesuai jadwal
        if (a2["status_antrean"] == "MENUNGGU" and p2["id_capster"] == p["id_capster"] and p2["tanggal"] == p["tanggal"]
                and p2["jam_mulai"] < p["jam_mulai"]):
            print(f"Prioritas: {p2['kode_booking']} (jam {p2['jam_mulai']}) harus dilayani lebih dulu untuk capster ini.")
            return
    jadwal = db.to_dt(p["tanggal"], p["jam_mulai"])
    n = db.now()
    if n < jadwal:
        print(f"Waktu jadwal belum tiba (mulai {p['jam_mulai']}). Menunggu giliran.")
        return
    sibuk = any(p2["id_capster"] == p["id_capster"] and a2["status_antrean"] == "IN SERVICE" for a2, p2 in rows)
    if sibuk:
        print("Capster masih melayani pelanggan lain.")
    if sibuk or not db.yakin("Capster siap?"):
        print("Capster belum siap -> admin koreksi waktu mulai.")
        koreksi_waktu(kode)
        return
    selesai = p["jam_selesai"]
    if n > jadwal:   # mulai terlambat -> hitung ulang estimasi
        e = n + timedelta(minutes=db.durasi_total(kode))
        selesai = e.strftime(db.FMT_T) if e.date() == n.date() else "23:59"
    db.update_pesanan(kode, status_pesanan="IN SERVICE", jam_selesai=selesai)
    db.update_antrean(kode, status_antrean="IN SERVICE", waktu_mulai_layanan=db.ws(n))
    print(f"Status: IN SERVICE. Estimasi selesai {selesai}.")


def selesai_layanan():
    rows = tampil_antrean()
    pil = _pilih(rows, "IN SERVICE") if rows else None
    if not pil:
        return
    a, p = pil
    kode = p["kode_booking"]
    est = db.to_dt(p["tanggal"], p["jam_selesai"])
    n = db.now()
    if n < est:
        print(f"Estimasi durasi belum berakhir (sisa {int((est - n).total_seconds() // 60)} menit, estimasi {p['jam_selesai']}).")
        if db.yakin("Koreksi estimasi selesai?"):
            koreksi_waktu(kode)
        return
    if not db.yakin("Layanan benar-benar selesai?"):
        tambah = db.ask_int("Koreksi: tambahan menit dari sekarang: ", 1, 240)
        db.update_pesanan(kode, jam_selesai=(n + timedelta(minutes=tambah)).strftime(db.FMT_T))
        print("Estimasi diperbarui, layanan tetap IN SERVICE.")
        return
    db.update_pesanan(kode, status_pesanan="COMPLETED")
    db.update_antrean(kode, status_antrean="COMPLETED", waktu_selesai_layanan=db.ws(n))
    print("Status: COMPLETED. Waktu selesai tersimpan. Pelanggan kini dapat memberi rating.")


def menu_antrean():
    while True:
        db.judul("ANTREAN & PROSES LAYANAN")
        pil = db.menu("ANTREAN & PROSES LAYANAN", [("Lihat antrean", "1"),
            ("Mulai layanan", "2"), ("Selesaikan layanan", "3"), ("Kembali", "0")])
        if pil is None:
            return
        if pil == "1":
            tampil_antrean()
        elif pil == "2":
            mulai_layanan()
        elif pil == "3":
            selesai_layanan()
        elif pil == "0":
            return
