"""csv_handler.py - Bagian S: penyimpanan CSV + utilitas bersama (waktu, slot, input).

Setiap perubahan langsung ditulis ke file CSV di folder data/ (real-time).
"""
import csv
import os
from datetime import datetime, timedelta
import questionary
from colorama import Fore, Style, init

init(autoreset=True)

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

SCHEMA = {
    "admin": ["username", "password", "nama_admin"],
    "capster": ["id_capster", "nama_capster", "status_aktif"],
    "layanan": ["id_layanan", "nama_layanan", "harga", "durasi_menit", "status_aktif"],
    "pesanan": ["kode_booking", "nama_pelanggan", "no_hp", "id_capster", "tanggal", "jam_mulai",
                "jam_selesai", "total_harga", "status_pesanan", "jenis_pesanan", "jumlah_reschedule"],
    "detail_pesanan": ["id_detail", "kode_booking", "id_layanan", "harga_saat_pesan", "durasi_menit"],
    "antrean": ["no_antrean", "kode_booking", "status_antrean", "waktu_masuk",
                "waktu_mulai_layanan", "waktu_selesai_layanan"],
    "transaksi": ["id_transaksi", "kode_booking", "jenis_transaksi", "nominal", "status_pembayaran",
                  "waktu_transaksi", "keterangan"],
    "rating": ["id_rating", "kode_booking", "id_capster", "bintang", "komentar", "waktu_rating"],
}

# ---- Aturan operasional (ubah di sini bila perlu) ----
JAM_BUKA, JAM_TUTUP = "09:00", "21:00"
ISTIRAHAT = ("12:00", "13:00")
HARI_TUTUP = (6,)            # 6 = Minggu
HOLD_MENIT = 15              # tahan slot untuk pembayaran DP
STATUS_AKTIF = ("Pending", "Confirmed", "Checked-in", "IN SERVICE")  # status yang memakai slot
NAMA_HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
FMT_D, FMT_T, FMT_DT = "%Y-%m-%d", "%H:%M", "%Y-%m-%d %H:%M:%S"

# ---------------------------------------------------------------- waktu
_offset = timedelta(0)


def now():
    return datetime.now().replace(microsecond=0) + _offset


def set_offset(td):
    global _offset
    _offset = td


def get_offset():
    return _offset


def to_dt(tanggal, jam):
    return datetime.strptime(f"{tanggal} {jam}", f"{FMT_D} {FMT_T}")


def ws(dt):
    return dt.strftime(FMT_DT)


def rupiah(n):
    return "Rp" + "{:,}".format(int(n)).replace(",", ".")


# ---------------------------------------------------------------- CSV dasar
def _path(nama):
    return os.path.join(DATA_DIR, nama + ".csv")


def read(nama):
    with open(_path(nama), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(nama, rows):
    with open(_path(nama), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=SCHEMA[nama])
        w.writeheader()
        w.writerows(rows)


def _dummy():
    hari_ini = datetime.now().date()
    lalu = hari_ini - timedelta(days=1)
    if lalu.weekday() == 6:
        lalu -= timedelta(days=1)
    depan = hari_ini + timedelta(days=3)
    if depan.weekday() == 6:
        depan += timedelta(days=1)
    lalu, depan = lalu.strftime(FMT_D), depan.strftime(FMT_D)
    return {
        "admin": [["admin", "admin123", "Administrator"], ["kasir", "kasir123", "Kasir Barbershop"]],
        "capster": [["C-001", "Rizky Pratama", "Aktif"], ["C-002", "Dimas Saputra", "Aktif"],
                    ["C-003", "Bagas Wijaya", "Aktif"], ["C-004", "Fajar Nugroho", "Nonaktif"]],
        "layanan": [["L-001", "Haircut Reguler", 45000, 30, "Aktif"],
                    ["L-002", "Haircut + Keramas", 60000, 45, "Aktif"],
                    ["L-003", "Cukur Jenggot", 25000, 15, "Aktif"],
                    ["L-004", "Hair Coloring", 150000, 90, "Aktif"],
                    ["L-005", "Creambath", 70000, 45, "Aktif"],
                    ["L-006", "Hair Spa", 120000, 60, "Nonaktif"]],
        "pesanan": [["D-001", "Andi Setiawan", "081234567890", "C-001", lalu, "10:00", "10:45", 70000,
                     "COMPLETED", "Booking", 0],
                    ["B-002", "Budi Santoso", "081298765432", "C-002", depan, "14:00", "14:45", 60000,
                     "Confirmed", "Booking", 0]],
        "detail_pesanan": [["DT-001", "D-001", "L-001", 45000, 30], ["DT-002", "D-001", "L-003", 25000, 15],
                           ["DT-003", "B-002", "L-002", 60000, 45]],
        "antrean": [["Q-001", "D-001", "COMPLETED", f"{lalu} 09:50:00", f"{lalu} 10:00:00", f"{lalu} 10:45:00"]],
        "transaksi": [["TR-001", "D-001", "DP", 35000, "Terverifikasi", f"{lalu} 08:00:00", "DP 50%"],
                      ["TR-002", "D-001", "Pelunasan", 35000, "Terverifikasi", f"{lalu} 09:55:00", "Pelunasan 50%"],
                      ["TR-003", "B-002", "DP", 30000, "Terverifikasi", f"{lalu} 12:00:00", "DP 50%"]],
        "rating": [["RT-001", "D-001", "C-001", 5, "Potongan rapi, pelayanan ramah", f"{lalu} 11:00:00"]],
    }


def init_data():
    """Buat folder data/ + 8 CSV (header + dummy data) bila belum ada."""
    os.makedirs(DATA_DIR, exist_ok=True)
    dummy = _dummy()
    for nama, kolom in SCHEMA.items():
        if not os.path.exists(_path(nama)):
            write(nama, [dict(zip(kolom, r)) for r in dummy[nama]])


def simpan_semua():
    """Simpan/perbarui seluruh data CSV (dipanggil saat keluar)."""
    for nama in SCHEMA:
        write(nama, read(nama))


# ---------------------------------------------------------------- ID & pencarian
def next_id(prefix, rows, kolom):
    n = 0
    for r in rows:
        try:
            n = max(n, int(r[kolom].split("-")[-1]))
        except ValueError:
            pass
    return f"{prefix}-{n + 1:03d}"


def next_kode(prefix):
    """B-001 & D-001 berbagi nomor urut (B berubah menjadi D saat check-in)."""
    grup = "BD" if prefix in ("B", "D") else prefix
    n = 0
    for r in read("pesanan"):
        k = r["kode_booking"]
        if k[:1] in grup:
            n = max(n, int(k.split("-")[1]))
    return f"{prefix}-{n + 1:03d}"


def norm_id(prefix, s):
    s = s.strip().upper()
    return f"{prefix}-{int(s):03d}" if s.isdigit() else s


def cari_pesanan(kode):
    kode = kode.strip().upper()
    rows = read("pesanan")
    for r in rows:
        if r["kode_booking"] == kode:
            return r
    if len(kode) > 2 and kode[0] in "BD":      # B-001 yang sudah menjadi D-001
        alt = ("D" if kode[0] == "B" else "B") + kode[1:]
        for r in rows:
            if r["kode_booking"] == alt:
                return r
    return None


def get_capster(id_capster):
    return next((c for c in read("capster") if c["id_capster"] == id_capster), None)


def nama_capster(id_capster):
    c = get_capster(id_capster)
    return c["nama_capster"] if c else id_capster


def detail_pesanan(kode):
    return [d for d in read("detail_pesanan") if d["kode_booking"] == kode]


def durasi_total(kode):
    return sum(int(d["durasi_menit"]) for d in detail_pesanan(kode))


def update_pesanan(kode, **kw):
    rows = read("pesanan")
    for r in rows:
        if r["kode_booking"] == kode:
            r.update({k: str(v) for k, v in kw.items()})
    write("pesanan", rows)


def update_antrean(kode, **kw):
    rows = read("antrean")
    for r in rows:
        if r["kode_booking"] == kode:
            r.update({k: str(v) for k, v in kw.items()})
    write("antrean", rows)


def rename_kode(lama, baru):
    for tabel_ in ("pesanan", "detail_pesanan", "antrean", "transaksi", "rating"):
        rows = read(tabel_)
        for r in rows:
            if r["kode_booking"] == lama:
                r["kode_booking"] = baru
        write(tabel_, rows)


def catat_transaksi(kode, jenis, nominal, status, ket=""):
    rows = read("transaksi")
    rows.append({"id_transaksi": next_id("TR", rows, "id_transaksi"), "kode_booking": kode,
                 "jenis_transaksi": jenis, "nominal": int(nominal), "status_pembayaran": status,
                 "waktu_transaksi": ws(now()), "keterangan": ket})
    write("transaksi", rows)


def set_status_transaksi(kode, jenis, lama, baru, ket=None):
    rows = read("transaksi")
    for r in rows:
        if r["kode_booking"] == kode and r["jenis_transaksi"] == jenis and r["status_pembayaran"] == lama:
            r["status_pembayaran"] = baru
            if ket:
                r["keterangan"] = ket
    write("transaksi", rows)


def net_dibayar(kode):
    """Total uang bersih yang tercatat (terverifikasi) untuk satu kode booking."""
    total = 0
    for t in read("transaksi"):
        if t["kode_booking"] == kode and t["status_pembayaran"] == "Terverifikasi":
            n = int(t["nominal"])
            if t["jenis_transaksi"] in ("DP", "Pelunasan", "Walk-in", "Pindah_DP"):
                total += n
            elif t["jenis_transaksi"] == "Refund":
                total -= n
    return total


def buat_pesanan(kode, nama, hp, id_capster, tgl, jam, layanan, jenis, status, jml_resch=0):
    """layanan: list dict berkunci id_layanan, harga, durasi_menit."""
    dur = sum(int(l["durasi_menit"]) for l in layanan)
    total = sum(int(l["harga"]) for l in layanan)
    selesai = (to_dt(tgl, jam) + timedelta(minutes=dur)).strftime(FMT_T)
    pes = read("pesanan")
    pes.append({"kode_booking": kode, "nama_pelanggan": nama, "no_hp": hp, "id_capster": id_capster,
                "tanggal": tgl, "jam_mulai": jam, "jam_selesai": selesai, "total_harga": total,
                "status_pesanan": status, "jenis_pesanan": jenis, "jumlah_reschedule": jml_resch})
    write("pesanan", pes)
    det = read("detail_pesanan")
    for l in layanan:
        det.append({"id_detail": next_id("DT", det, "id_detail"), "kode_booking": kode,
                    "id_layanan": l["id_layanan"], "harga_saat_pesan": l["harga"],
                    "durasi_menit": l["durasi_menit"]})
    write("detail_pesanan", det)
    return total, dur


# ---------------------------------------------------------------- slot & jadwal
def expire_pending():
    """Lepaskan slot Pending yang DP/pembayarannya melewati batas 15 menit."""
    pes, trx, hasil = read("pesanan"), read("transaksi"), []
    for p in pes:
        if p["status_pesanan"] != "Pending":
            continue
        for t in trx:
            if t["kode_booking"] == p["kode_booking"] and t["status_pembayaran"] == "Menunggu":
                batas = datetime.strptime(t["waktu_transaksi"], FMT_DT) + timedelta(minutes=HOLD_MENIT)
                if now() > batas:
                    p["status_pesanan"], t["status_pembayaran"] = "Expired", "Gagal"
                    t["keterangan"] = "Kedaluwarsa (lewat 15 menit), slot dilepas"
                    hasil.append(p["kode_booking"])
    if hasil:
        write("pesanan", pes)
        write("transaksi", trx)
    return hasil


def bentrok(id_capster, tgl, s_dt, e_dt, abaikan=None):
    for r in read("pesanan"):
        if (r["id_capster"] == id_capster and r["tanggal"] == tgl and r["status_pesanan"] in STATUS_AKTIF
                and r["kode_booking"] != abaikan):
            if s_dt < to_dt(tgl, r["jam_selesai"]) and e_dt > to_dt(tgl, r["jam_mulai"]):
                return r
    return None


def cek_slot(id_capster, tgl, jam, durasi, abaikan=None):
    """Return (True, '') bila slot valid, selain itu (False, alasan)."""
    expire_pending()
    try:
        s = to_dt(tgl, jam)
    except ValueError:
        return False, "Format tanggal/jam tidak valid."
    e = s + timedelta(minutes=durasi)
    c = get_capster(id_capster)
    if not c or c["status_aktif"] != "Aktif":
        return False, "Capster tidak aktif/tidak ditemukan."
    if s < now().replace(second=0):
        return False, "Waktu sudah lewat."
    if s.weekday() in HARI_TUTUP:
        return False, f"Barbershop tutup pada hari {NAMA_HARI[s.weekday()]}."
    if s < to_dt(tgl, JAM_BUKA) or e > to_dt(tgl, JAM_TUTUP):
        return False, f"Di luar jam operasional ({JAM_BUKA}-{JAM_TUTUP}); layanan selesai {e:%H:%M}."
    if s < to_dt(tgl, ISTIRAHAT[1]) and e > to_dt(tgl, ISTIRAHAT[0]):
        return False, f"Bentrok jam istirahat ({ISTIRAHAT[0]}-{ISTIRAHAT[1]})."
    b = bentrok(id_capster, tgl, s, e, abaikan)
    if b:
        return False, f"Bentrok dengan booking lain ({b['jam_mulai']}-{b['jam_selesai']})."
    return True, ""


def jam_kosong(id_capster, tgl, durasi, abaikan=None):
    try:
        mulai = to_dt(tgl, JAM_BUKA)
    except ValueError:
        return []
    hasil, tutup = [], to_dt(tgl, JAM_TUTUP)
    while mulai + timedelta(minutes=durasi) <= tutup:
        if cek_slot(id_capster, tgl, mulai.strftime(FMT_T), durasi, abaikan)[0]:
            hasil.append(mulai.strftime(FMT_T))
        mulai += timedelta(minutes=15)
    return hasil


# ---------------------------------------------------------------- tampilan & input
def tabel(headers, rows):
    rows = [[str(c) for c in r] for r in rows]
    w = [max([len(h)] + [len(r[i]) for r in rows]) for i, h in enumerate(headers)]
    print(" | ".join(h.ljust(w[i]) for i, h in enumerate(headers)))
    print("-+-".join("-" * x for x in w))
    for r in rows:
        print(" | ".join(c.ljust(w[i]) for i, c in enumerate(r)))


def judul(teks):
    print(Fore.YELLOW + "\n" + "=" * 55)
    print(Fore.CYAN + Style.BRIGHT + f"  {teks}")
    print(Fore.YELLOW + "=" * 55)


def menu(prompt, pilihan):
    """Menu panah atas/bawah dengan warna yang sama seperti main.py."""
    return questionary.select(
        prompt,
        choices=[questionary.Choice(title=label, value=value) for label, value in pilihan],
        pointer="➤",
        style=questionary.Style([
            ("question", "fg:cyan bold"),
            ("pointer", "fg:yellow bold"),
            ("selected", "fg:green bold"),
            ("highlighted", "fg:cyan bold")
        ])
    ).ask()


def pilih_satu(prompt, pilihan):
    """Memilih satu data dengan tombol panah atas/bawah."""
    return questionary.select(
        prompt, choices=[questionary.Choice(label, value) for label, value in pilihan],
        pointer="➤", style=questionary.Style([
            ("question", "fg:cyan bold"), ("pointer", "fg:yellow bold"),
            ("selected", "fg:green bold"), ("highlighted", "fg:cyan bold")
        ])
    ).ask()


def pilih_banyak(prompt, pilihan):
    """Memilih beberapa data dengan tombol panah dan spasi."""
    return questionary.checkbox(
        prompt, choices=[questionary.Choice(label, value) for label, value in pilihan],
        pointer="➤", style=questionary.Style([
            ("question", "fg:cyan bold"), ("pointer", "fg:yellow bold"),
            ("selected", "fg:green bold"), ("highlighted", "fg:cyan bold")
        ])
    ).ask()


def tampil_detail(p):
    kode = p["kode_booking"]
    judul(f"DETAIL PESANAN {kode}")
    d = to_dt(p["tanggal"], p["jam_mulai"])
    print(f"Status       : {p['status_pesanan']}   ({p['jenis_pesanan']})")
    print(f"Pelanggan    : {p['nama_pelanggan']} / {p['no_hp']}")
    print(f"Capster      : {nama_capster(p['id_capster'])}")
    print(f"Jadwal       : {NAMA_HARI[d.weekday()]}, {p['tanggal']}  {p['jam_mulai']} - {p['jam_selesai']}")
    lay = {l["id_layanan"]: l["nama_layanan"] for l in read("layanan")}
    for x in detail_pesanan(kode):
        print(f"  - {lay.get(x['id_layanan'], x['id_layanan'])} ({rupiah(x['harga_saat_pesan'])}, {x['durasi_menit']} mnt)")
    bayar = net_dibayar(kode)
    print(f"Total harga  : {rupiah(p['total_harga'])}   Terbayar: {rupiah(bayar)}")
    print(f"Reschedule   : {p['jumlah_reschedule']}x")
    for a in read("antrean"):
        if a["kode_booking"] == kode:
            print(f"Antrean      : {a['no_antrean']} ({a['status_antrean']})")


def ask(prompt):
    return (questionary.text(prompt).ask() or "").strip()


def ask_int(prompt, lo=None, hi=None):
    while True:
        s = ask(prompt)
        if s.lstrip("-").isdigit():
            n = int(s)
            if (lo is None or n >= lo) and (hi is None or n <= hi):
                return n
        print("  Input tidak valid.")


def yakin(prompt):
    return bool(questionary.confirm(prompt, default=False).ask())


def ask_tanggal(prompt):
    while True:
        s = ask(prompt)
        if s == "0":
            return None
        try:
            return datetime.strptime(s, FMT_D).strftime(FMT_D)
        except ValueError:
            print("  Format harus YYYY-MM-DD.")


def ask_jam(prompt):
    while True:
        s = ask(prompt)
        if s == "0":
            return None
        try:
            return datetime.strptime(s, FMT_T).strftime(FMT_T)
        except ValueError:
            print("  Format harus HH:MM.")


def pause():
    input("\nTekan Enter untuk lanjut...")
