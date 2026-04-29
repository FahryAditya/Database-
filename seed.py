"""
Jalankan script ini untuk mengisi data awal (sample data)
python seed.py
"""
from main import SessionLocal, Siswa, Pertemuan, Kas, JenisKas
from datetime import date, timedelta

db = SessionLocal()

# Siswa sample
siswa_data = [
    {"nama": "Ahmad Fauzi", "nis": "001", "kelas": "X RPL 1"},
    {"nama": "Budi Santoso", "nis": "002", "kelas": "X RPL 1"},
    {"nama": "Citra Dewi", "nis": "003", "kelas": "X RPL 2"},
    {"nama": "Dina Pratiwi", "nis": "004", "kelas": "X RPL 2"},
    {"nama": "Eko Prasetyo", "nis": "005", "kelas": "XI RPL 1"},
    {"nama": "Fajar Nugroho", "nis": "006", "kelas": "XI RPL 1"},
    {"nama": "Gilang Ramadhan", "nis": "007", "kelas": "XI RPL 2"},
    {"nama": "Hana Putri", "nis": "008", "kelas": "XI RPL 2"},
]

for s in siswa_data:
    existing = db.query(Siswa).filter(Siswa.nis == s["nis"]).first()
    if not existing:
        db.add(Siswa(**s))

db.commit()

# Pertemuan sample
pertemuan_data = [
    {"tanggal": date.today() - timedelta(weeks=3), "topik": "Perkenalan Python & Instalasi", "catatan": "Semua siswa antusias"},
    {"tanggal": date.today() - timedelta(weeks=2), "topik": "Variabel & Tipe Data", "catatan": "Latihan soal"},
    {"tanggal": date.today() - timedelta(weeks=1), "topik": "Percabangan if-else", "catatan": "Quiz mini"},
]
for p in pertemuan_data:
    existing = db.query(Pertemuan).filter(Pertemuan.tanggal == p["tanggal"]).first()
    if not existing:
        db.add(Pertemuan(**p))

db.commit()

# Kas sample
kas_data = [
    {"tanggal": date.today() - timedelta(weeks=3), "jenis": JenisKas.masuk, "jumlah": 50000, "keterangan": "Iuran kas bulan ini - Ahmad Fauzi"},
    {"tanggal": date.today() - timedelta(weeks=3), "jenis": JenisKas.masuk, "jumlah": 50000, "keterangan": "Iuran kas bulan ini - Budi Santoso"},
    {"tanggal": date.today() - timedelta(weeks=2), "jenis": JenisKas.keluar, "jumlah": 30000, "keterangan": "Beli kertas HVS & spidol"},
    {"tanggal": date.today() - timedelta(weeks=1), "jenis": JenisKas.masuk, "jumlah": 100000, "keterangan": "Donasi dari alumni"},
    {"tanggal": date.today() - timedelta(days=3), "jenis": JenisKas.keluar, "jumlah": 25000, "keterangan": "Snack rapat"},
]
for k in kas_data:
    db.add(Kas(**k))

db.commit()
db.close()

print("✅ Seed data berhasil ditambahkan!")
