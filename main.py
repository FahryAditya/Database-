from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy import (
    create_engine, Column, Integer, String,
    Date, DateTime, Float, Enum, ForeignKey, Text
)
from sqlalchemy.orm import declarative_base, sessionmaker, Session, relationship

from pydantic import BaseModel
from datetime import date, datetime
from typing import Optional, List

import enum
import os

# ─── Database Setup ────────────────────────────────────────────────────────────
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./ekskul_programming.db")

# Railway/Supabase kadang pakai prefix "postgres://" — SQLAlchemy butuh "postgresql://"
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

if DATABASE_URL.startswith("postgresql"):
    engine = create_engine(DATABASE_URL)
else:
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ─── Enums ─────────────────────────────────────────────────────────────────────
class StatusKehadiran(str, enum.Enum):
    hadir = "hadir"
    alpha = "alpha"
    izin = "izin"
    sakit = "sakit"

class JenisKas(str, enum.Enum):
    masuk = "masuk"
    keluar = "keluar"

# ─── Models ────────────────────────────────────────────────────────────────────
class Siswa(Base):
    __tablename__ = "siswa"
    id = Column(Integer, primary_key=True, index=True)
    nama = Column(String(100), nullable=False)
    nis = Column(String(20), unique=True, nullable=False)
    kelas = Column(String(20), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    absensi = relationship("Absensi", back_populates="siswa")

class Absensi(Base):
    __tablename__ = "absensi"
    id = Column(Integer, primary_key=True, index=True)
    siswa_id = Column(Integer, ForeignKey("siswa.id"), nullable=False)
    tanggal = Column(Date, nullable=False)
    status = Column(Enum(StatusKehadiran), nullable=False)
    keterangan = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    siswa = relationship("Siswa", back_populates="absensi")

class Pertemuan(Base):
    __tablename__ = "pertemuan"
    id = Column(Integer, primary_key=True, index=True)
    tanggal = Column(Date, unique=True, nullable=False)
    topik = Column(String(200), nullable=True)
    catatan = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Kas(Base):
    __tablename__ = "kas"
    id = Column(Integer, primary_key=True, index=True)
    tanggal = Column(Date, nullable=False)
    jenis = Column(Enum(JenisKas), nullable=False)
    jumlah = Column(Float, nullable=False)
    keterangan = Column(String(200), nullable=False)
    siswa_id = Column(Integer, ForeignKey("siswa.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    siswa = relationship("Siswa")

Base.metadata.create_all(bind=engine)

# ─── Dependency ────────────────────────────────────────────────────────────────
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ─── Pydantic Schemas ──────────────────────────────────────────────────────────
class SiswaCreate(BaseModel):
    nama: str
    nis: str
    kelas: str

class SiswaOut(BaseModel):
    id: int
    nama: str
    nis: str
    kelas: str
    created_at: datetime
    class Config:
        from_attributes = True

class AbsensiCreate(BaseModel):
    siswa_id: int
    tanggal: date
    status: StatusKehadiran
    keterangan: Optional[str] = None

class AbsensiOut(BaseModel):
    id: int
    siswa_id: int
    tanggal: date
    status: StatusKehadiran
    keterangan: Optional[str]
    created_at: datetime
    updated_at: datetime
    siswa: SiswaOut
    class Config:
        from_attributes = True

class AbsensiBulkItem(BaseModel):
    siswa_id: int
    status: StatusKehadiran
    keterangan: Optional[str] = None

class AbsensiBulk(BaseModel):
    tanggal: date
    data: List[AbsensiBulkItem]

class PertemuanCreate(BaseModel):
    tanggal: date
    topik: Optional[str] = None
    catatan: Optional[str] = None

class PertemuanOut(BaseModel):
    id: int
    tanggal: date
    topik: Optional[str]
    catatan: Optional[str]
    created_at: datetime
    class Config:
        from_attributes = True

class KasCreate(BaseModel):
    tanggal: date
    jenis: JenisKas
    jumlah: float
    keterangan: str
    siswa_id: Optional[int] = None

class KasOut(BaseModel):
    id: int
    tanggal: date
    jenis: JenisKas
    jumlah: float
    keterangan: str
    siswa_id: Optional[int]
    created_at: datetime
    class Config:
        from_attributes = True

# ─── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(title="Ekskul Programming API", version="1.0.0")

FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:3000")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Siswa Routes ──────────────────────────────────────────────────────────────
@app.get("/api/siswa", response_model=List[SiswaOut])
def get_all_siswa(db: Session = Depends(get_db)):
    return db.query(Siswa).all()

@app.post("/api/siswa", response_model=SiswaOut)
def create_siswa(siswa: SiswaCreate, db: Session = Depends(get_db)):
    existing = db.query(Siswa).filter(Siswa.nis == siswa.nis).first()
    if existing:
        raise HTTPException(status_code=400, detail="NIS sudah terdaftar")
    db_siswa = Siswa(**siswa.dict())
    db.add(db_siswa)
    db.commit()
    db.refresh(db_siswa)
    return db_siswa

@app.put("/api/siswa/{siswa_id}", response_model=SiswaOut)
def update_siswa(siswa_id: int, siswa: SiswaCreate, db: Session = Depends(get_db)):
    db_siswa = db.query(Siswa).filter(Siswa.id == siswa_id).first()
    if not db_siswa:
        raise HTTPException(status_code=404, detail="Siswa tidak ditemukan")
    for key, val in siswa.dict().items():
        setattr(db_siswa, key, val)
    db.commit()
    db.refresh(db_siswa)
    return db_siswa

@app.delete("/api/siswa/{siswa_id}")
def delete_siswa(siswa_id: int, db: Session = Depends(get_db)):
    db_siswa = db.query(Siswa).filter(Siswa.id == siswa_id).first()
    if not db_siswa:
        raise HTTPException(status_code=404, detail="Siswa tidak ditemukan")
    db.delete(db_siswa)
    db.commit()
    return {"message": "Siswa dihapus"}

# ─── Absensi Routes ────────────────────────────────────────────────────────────
@app.get("/api/absensi", response_model=List[AbsensiOut])
def get_absensi(tanggal: Optional[date] = None, siswa_id: Optional[int] = None, db: Session = Depends(get_db)):
    q = db.query(Absensi)
    if tanggal:
        q = q.filter(Absensi.tanggal == tanggal)
    if siswa_id:
        q = q.filter(Absensi.siswa_id == siswa_id)
    return q.order_by(Absensi.tanggal.desc()).all()

@app.post("/api/absensi/bulk")
def create_absensi_bulk(payload: AbsensiBulk, db: Session = Depends(get_db)):
    results = []
    for item in payload.data:
        existing = db.query(Absensi).filter(
            Absensi.siswa_id == item.siswa_id,
            Absensi.tanggal == payload.tanggal
        ).first()
        if existing:
            existing.status = item.status
            existing.keterangan = item.keterangan
            existing.updated_at = datetime.utcnow()
            results.append(existing)
        else:
            ab = Absensi(siswa_id=item.siswa_id, tanggal=payload.tanggal,
                         status=item.status, keterangan=item.keterangan)
            db.add(ab)
            results.append(ab)
    db.commit()
    return {"message": f"{len(results)} absensi disimpan", "tanggal": str(payload.tanggal)}

@app.get("/api/absensi/rekap")
def rekap_absensi(db: Session = Depends(get_db)):
    siswa_list = db.query(Siswa).all()
    result = []
    for s in siswa_list:
        total = db.query(Absensi).filter(Absensi.siswa_id == s.id).count()
        hadir = db.query(Absensi).filter(Absensi.siswa_id == s.id, Absensi.status == StatusKehadiran.hadir).count()
        alpha = db.query(Absensi).filter(Absensi.siswa_id == s.id, Absensi.status == StatusKehadiran.alpha).count()
        izin = db.query(Absensi).filter(Absensi.siswa_id == s.id, Absensi.status == StatusKehadiran.izin).count()
        sakit = db.query(Absensi).filter(Absensi.siswa_id == s.id, Absensi.status == StatusKehadiran.sakit).count()
        result.append({
            "siswa": {"id": s.id, "nama": s.nama, "nis": s.nis, "kelas": s.kelas},
            "total": total, "hadir": hadir, "alpha": alpha, "izin": izin, "sakit": sakit,
            "persentase_hadir": round((hadir / total * 100) if total > 0 else 0, 1)
        })
    return result

# ─── Pertemuan Routes ──────────────────────────────────────────────────────────
@app.get("/api/pertemuan", response_model=List[PertemuanOut])
def get_pertemuan(db: Session = Depends(get_db)):
    return db.query(Pertemuan).order_by(Pertemuan.tanggal.desc()).all()

@app.post("/api/pertemuan", response_model=PertemuanOut)
def create_pertemuan(p: PertemuanCreate, db: Session = Depends(get_db)):
    existing = db.query(Pertemuan).filter(Pertemuan.tanggal == p.tanggal).first()
    if existing:
        raise HTTPException(status_code=400, detail="Pertemuan pada tanggal ini sudah ada")
    db_p = Pertemuan(**p.dict())
    db.add(db_p)
    db.commit()
    db.refresh(db_p)
    return db_p

# ─── Kas Routes ────────────────────────────────────────────────────────────────
@app.get("/api/kas", response_model=List[KasOut])
def get_kas(db: Session = Depends(get_db)):
    return db.query(Kas).order_by(Kas.tanggal.desc()).all()

@app.post("/api/kas", response_model=KasOut)
def create_kas(kas: KasCreate, db: Session = Depends(get_db)):
    db_kas = Kas(**kas.dict())
    db.add(db_kas)
    db.commit()
    db.refresh(db_kas)
    return db_kas

@app.delete("/api/kas/{kas_id}")
def delete_kas(kas_id: int, db: Session = Depends(get_db)):
    db_kas = db.query(Kas).filter(Kas.id == kas_id).first()
    if not db_kas:
        raise HTTPException(status_code=404, detail="Data kas tidak ditemukan")
    db.delete(db_kas)
    db.commit()
    return {"message": "Data kas dihapus"}

@app.get("/api/kas/saldo")
def get_saldo(db: Session = Depends(get_db)):
    from sqlalchemy import func
    masuk = db.query(func.sum(Kas.jumlah)).filter(Kas.jenis == JenisKas.masuk).scalar() or 0
    keluar = db.query(func.sum(Kas.jumlah)).filter(Kas.jenis == JenisKas.keluar).scalar() or 0
    return {"masuk": masuk, "keluar": keluar, "saldo": masuk - keluar}

# ─── Dashboard Stats ───────────────────────────────────────────────────────────
@app.get("/api/dashboard/stats")
def get_stats(db: Session = Depends(get_db)):
    from sqlalchemy import func
    total_siswa = db.query(Siswa).count()
    total_pertemuan = db.query(Pertemuan).count()
    today = date.today()
    hadir_hari_ini = db.query(Absensi).filter(
        Absensi.tanggal == today, Absensi.status == StatusKehadiran.hadir
    ).count()
    kas_masuk = db.query(func.sum(Kas.jumlah)).filter(Kas.jenis == JenisKas.masuk).scalar() or 0
    kas_keluar = db.query(func.sum(Kas.jumlah)).filter(Kas.jenis == JenisKas.keluar).scalar() or 0
    absensi_terakhir = db.query(Absensi).order_by(Absensi.tanggal.desc()).first()
    return {
        "total_siswa": total_siswa,
        "total_pertemuan": total_pertemuan,
        "hadir_hari_ini": hadir_hari_ini,
        "saldo_kas": kas_masuk - kas_keluar,
        "pertemuan_terakhir": str(absensi_terakhir.tanggal) if absensi_terakhir else None
    }

@app.get("/")
def root():
    return {"message": "Ekskul Programming API - Running!"}
