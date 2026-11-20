"""rating_module.py - Bagian 06: pemberian & tampilan rating."""
import csv_handler as db


def beri_rating():
    db.judul("BERI RATING")
    p = db.cari_pesanan(db.ask("Kode booking: "))
    if not p:
        print("Kode booking tidak ditemukan.")
        return
    if p["status_pesanan"] != "COMPLETED":
        print("Rating belum tersedia. Layanan harus berstatus COMPLETED.")
        return
    if any(r["kode_booking"] == p["kode_booking"] for r in db.read("rating")):
        print("Pesanan ini sudah diberi rating (maksimal 1 rating per pesanan).")
        return
    bintang = db.ask_int("Bintang (1-5): ", 1, 5)
    komentar = db.ask("Komentar (opsional): ").replace("\n", " ")
    rows = db.read("rating")
    rows.append({"id_rating": db.next_id("RT", rows, "id_rating"), "kode_booking": p["kode_booking"],
                 "id_capster": p["id_capster"], "bintang": bintang, "komentar": komentar,
                 "waktu_rating": db.ws(db.now())})
    db.write("rating", rows)
    print("Terima kasih! Rating tersimpan.")


def rata_rata(id_capster, bulan=None):
    r = [int(x["bintang"]) for x in db.read("rating")
         if x["id_capster"] == id_capster and (bulan is None or x["waktu_rating"].startswith(bulan))]
    return (sum(r) / len(r), len(r)) if r else (0.0, 0)


def lihat_rating_capster():
    db.judul("RATING CAPSTER")
    caps = db.read("capster")
    db.tabel(["ID", "Capster", "Rata-rata", "Jumlah"],
             [[c["id_capster"], c["nama_capster"], f"{rata_rata(c['id_capster'])[0]:.2f}",
               rata_rata(c["id_capster"])[1]] for c in caps])
    i = db.norm_id("C", db.ask("\nID capster untuk lihat komentar (Enter=lewati): "))
    if i:
        for r in db.read("rating"):
            if r["id_capster"] == i:
                print(f"  {r['waktu_rating']} | {r['kode_booking']} | {r['bintang']}* | {r['komentar']}")
