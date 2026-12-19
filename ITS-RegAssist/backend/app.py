"""Backend API ITS-RegAssist (FastAPI).

    uvicorn backend.app:app --reload --port 8000

"""
import sys
import threading
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import regassist as rg  # noqa: E402

CQ = [
    {"id": "CQ1", "judul": "Batas maksimum sks semester berikutnya", "pasal": "Pasal 51", "konteks": None},
    {"id": "CQ2", "judul": "Boleh mengambil mata kuliah berdasarkan prasyarat?", "pasal": "Pasal 70", "konteks": "mata_kuliah"},
    {"id": "CQ3", "judul": "Pengajuan cuti diterima? Sisa jatah cuti?", "pasal": "Pasal 74", "konteks": "cuti"},
    {"id": "CQ4", "judul": "Lolos evaluasi pertama Tahap Sarjana (akhir semester X)?", "pasal": "Pasal 69 (1) b", "konteks": None},
    {"id": "CQ5", "judul": "Ada dasar berhenti studi? Atas pasal apa?", "pasal": "Pasal 75, 69", "konteks": None},
    {"id": "CQ6", "judul": "Data apa yang masih kurang?", "pasal": "Semua", "konteks": "asal"},
]

@asynccontextmanager
async def lifespan(_app):
    kb()  # muat ontologi dan jalankan Pellet sekali saat start
    yield


app = FastAPI(title="ITS-RegAssist API", version="1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

_lock = threading.RLock()
_state = {}


def kb():
    """Ontologi yang sudah dinalar. Dimuat sekali, lalu dipakai ulang."""
    with _lock:
        if "onto" not in _state:
            if not rg.OWL.is_file():
                rg.build()
            onto = rg.read_kb()
            rg.reason(onto)
            _state["onto"] = onto
        return _state["onto"]


def q(query, *params):
    return rg.sparql(kb(), query, *params)


@app.get("/api/info")
def info():
    with _lock:
        stats = rg.stats(kb())
    return {
        "nama": "ITS-RegAssist",
        "deskripsi": "Alat bantu pemeriksaan ketentuan akademik Program Sarjana ITS berbasis ontologi OWL 2, "
                     "aturan SWRL, dan reasoner Pellet.",
        "advisory": "Hasil bersifat advisory dan bukan keputusan resmi. Keputusan tetap berada pada dosen wali, "
                    "departemen, dan pimpinan ITS.",
        "sumber": [
            {"judul": "Peraturan Rektor ITS Nomor 33 Tahun 2025 tentang Peraturan Akademik ITS", "url": rg.PERATURAN},
            {"judul": "Module Handbook Bachelor of Informatics Program ITS", "url": rg.HANDBOOK},
        ],
        "pasal": sorted(rg.PASAL.values()),
        "statistik": stats,
        "cq": CQ,
        "batasan": [
            "Hanya Program Sarjana reguler; data mahasiswa sintetis.",
            "IPS semester sebelumnya dan total sks minimal C dimuat dari rekap, belum dihitung dari transkrip penuh.",
            "Evaluasi hanya evaluasi pertama Tahap Sarjana di akhir semester X.",
            "Prasyarat hanya untuk mata kuliah yang sudah diverifikasi ke handbook.",
            "Saran mata kuliah memeriksa prasyarat (Pasal 70) dan batas sks (Pasal 51); jadwal dan kuota kelas "
            "tidak diperiksa.",
            "Penetapan berhenti studi dan persetujuan cuti tetap melalui pejabat berwenang.",
        ],
    }


@app.get("/api/mahasiswa")
def daftar_mahasiswa():
    with _lock:
        rows = q("""
            SELECT ?m ?s ?i WHERE {
                ?b a :PeriksaBeban ; :untuk_mahasiswa ?m ; :semester_tujuan ?s .
                OPTIONAL { ?b :ips_perseratus ?i . }
            } ORDER BY ?m
        """)
    return [{"id": m.name, "semester_tujuan": s, "ips_sebelumnya": rg_ips(i)} for m, s, i in rows]


def rg_ips(value):
    return None if value is None else f"{value / 100:.2f}".replace(".", ",")


@app.get("/api/mahasiswa/{mid}")
def profil(mid: str):
    with _lock:
        onto = kb()
        student = rg.individu(onto, mid, "Mahasiswa")
        if student is None:
            raise HTTPException(404, f"Mahasiswa {mid} tidak ditemukan")
        beban = rg.fakta(onto, onto[f"Beban_{mid}"])
        riwayat = q("""
            SELECT ?mk ?nama ?nilai ?sem WHERE {
                ?r :pemilik_rekaman ??1 ; :mata_kuliah_rekaman ?mk ; :bernilai ?n ; :semester_pengambilan ?sem .
                ?mk rdfs:label ?nama . ?n rdfs:label ?nilai .
            } ORDER BY ?sem ?mk
        """, student)
        belum = q("""
            SELECT DISTINCT ?mk WHERE {
                ?p a :PeriksaPrasyarat ; :untuk_mahasiswa ??1 ; :tercatat_belum_diambil 1 ; :kode_prasyarat ?mk .
            } ORDER BY ?mk
        """, student)
        cuti = q("""
            SELECT ?c ?a WHERE { ?c a :PengajuanCuti ; :untuk_mahasiswa ??1 . OPTIONAL { ?c :alasan ?a . } } ORDER BY ?c
        """, student)
        cuti_list = [{"id": c.name, "alasan": a, **rg.fakta(onto, c)} for c, a in cuti]
        ev = onto[f"Evaluasi_{mid}"]
        evaluasi = rg.fakta(onto, ev) if ev is not None else None
    return {
        "id": mid,
        "semester_tujuan": beban.get("semester_tujuan"),
        "ips_sebelumnya": rg_ips(beban.get("ips_perseratus")),
        "riwayat": [{"kode": mk.name, "nama": nama, "nilai": nilai, "semester": sem} for mk, nama, nilai, sem in riwayat],
        "prasyarat_belum_diambil": [mk.name for (mk,) in belum],
        "cuti": cuti_list,
        "evaluasi": evaluasi,
    }


@app.get("/api/mata-kuliah")
def mata_kuliah():
    with _lock:
        rows = q("""
            SELECT ?mk ?nama ?sks ?sem ?v WHERE {
                ?mk a :MataKuliah ; rdfs:label ?nama ; :sks ?sks ; :semester_kurikulum ?sem .
                OPTIONAL { ?mk :prasyarat_terverifikasi ?v . }
            } ORDER BY ?sem ?mk
        """)
        result = []
        for mk, nama, sks, sem, v in rows:
            pre = q("SELECT ?p WHERE { ??1 :memiliki_prasyarat ?p . } ORDER BY ?p", mk)
            result.append({"kode": mk.name, "nama": nama, "sks": sks, "semester": sem,
                           "prasyarat_terverifikasi": v == 1, "prasyarat": [p.name for (p,) in pre]})
    return result


class Permintaan(BaseModel):
    cq: str
    mahasiswa: str
    konteks: Optional[str] = None
    asal: Optional[str] = None


@app.post("/api/periksa")
def periksa(req: Permintaan):
    with _lock:
        try:
            hasil = rg.answer(kb(), req.cq, req.mahasiswa, req.konteks or None, req.asal or None)
        except ValueError as exc:
            raise HTTPException(400, str(exc))
    return respons(req.cq, hasil)


class PermintaanKustom(BaseModel):
    cq: str
    data: dict = {}
    asal: Optional[str] = None


def nalar_kustom(cq, data, asal=None):
    """Data pengguna dinalar di World sementara, lalu dibuang. Tidak disimpan."""
    # ponytail: satu kunci global (Owlready2 tidak thread-safe); antrean per-World jika pengguna banyak
    with _lock:
        try:
            return rg.periksa_kustom(cq, data, asal)
        except ValueError as exc:
            raise HTTPException(400, str(exc))
        except rg.owlready2.OwlReadyInconsistentOntologyError:
            raise HTTPException(400, "Data yang diisi saling bertentangan menurut aturan.")


@app.post("/api/periksa-kustom")
def periksa_kustom(req: PermintaanKustom):
    if req.cq not in {c["id"] for c in CQ}:
        raise HTTPException(400, f"CQ tidak dikenal: {req.cq}")
    return respons(req.cq, nalar_kustom(req.cq, req.data, req.asal or None))


class PermintaanSaran(BaseModel):
    mahasiswa: Optional[str] = None
    data: Optional[dict] = None


@app.post("/api/saran-mata-kuliah")
def saran_mata_kuliah(req: PermintaanSaran):
    """Isi `mahasiswa` untuk profil sintetis, atau `data` untuk profil milik pengguna."""
    if req.data is not None:
        hasil = nalar_kustom("SARAN", req.data)
    else:
        with _lock:
            try:
                hasil = rg.saran_mata_kuliah(kb(), req.mahasiswa or "")
            except ValueError as exc:
                raise HTTPException(400, str(exc))
    for mk in hasil["mata_kuliah"]:
        mk["label_status"] = rg.LABEL_STATUS[mk["status"]]
    return hasil


def respons(cq, hasil):
    aturan, pasal = rg.jejak_lengkap(hasil)
    label = rg.LABEL_STATUS.get(hasil["status"], hasil["status"])
    if cq == "CQ5":
        label = {"memenuhi": "Dasar Berhenti Studi Terpenuhi",
                 "tidak_memenuhi": "Tidak Ada Dasar Berhenti Studi"}.get(hasil["status"], label)
    return {
        "status": hasil["status"],
        "label_status": label,
        "penjelasan": rg.penjelasan(hasil),
        "aturan": aturan,
        "pasal": pasal,
        "data_kurang": hasil.get("data_kurang", []),
        "catatan": hasil.get("catatan"),
        "hasil": hasil,
    }


@app.get("/api/validasi")
def validasi():
    with _lock:
        if "validasi" not in _state:
            hasil = rg.evaluasi(kb())
            hasil["konsistensi"] = {
                "data_valid_konsisten": True,
                "uji_kontradiksi": rg.uji_inkonsistensi(),
            }
            _state["validasi"] = hasil
        return _state["validasi"]
