"""Pengujian ITS-RegAssist terhadap ground truth di tests/ground_truth.csv.

Jalankan dari folder proyek:  python -m pytest -v
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import regassist  # noqa: E402

KASUS = regassist.muat_ground_truth()


@pytest.fixture(scope="session")
def onto():
    kb = regassist.read_kb()
    regassist.reason(kb)  # data valid tidak boleh memicu inkonsistensi
    return kb


@pytest.mark.parametrize("case", KASUS, ids=[f"{c['id']}-{c['kategori']}-{c['cq']}" for c in KASUS])
def test_ground_truth(onto, case):
    result = regassist.answer(onto, case["cq"], case["mahasiswa"], case["konteks"] or None, case["asal"] or None)
    keputusan, penjelas, aturan, pasal = regassist.cocok(result, case)
    assert keputusan, f"Keputusan berbeda: harapan {case['status']} {case['kunci']}={case['nilai']}, hasil {result}"
    assert penjelas, f"Penjelasan berbeda: aturan {aturan}, pasal {pasal}, data_kurang {result.get('data_kurang')}"


def test_setiap_cq_teruji():
    assert {c["cq"] for c in KASUS} == {f"CQ{i}" for i in range(1, 7)}


def test_jumlah_minimal_kasus():
    assert len(KASUS) >= 15


def test_inkonsistensi_terdeteksi():
    assert regassist.uji_inkonsistensi()["terdeteksi"]


def test_penjelasan_kalimat_tersedia(onto):
    for case in KASUS:
        result = regassist.answer(onto, case["cq"], case["mahasiswa"], case["konteks"] or None, case["asal"] or None)
        assert regassist.penjelasan(result)


def test_mahasiswa_tidak_dikenal(onto):
    with pytest.raises(ValueError):
        regassist.answer(onto, "CQ1", "M99")


# ---------- Input data pengguna sendiri (World sementara) ----------
CUTI_UMUM_OK = {"semester_tujuan": 3, "alasan": "umum", "durasi": 2, "cuti_umum_terpakai": 2,
                "semester_awal_diikuti": 2, "tepat_tenggat": 1, "dokumen_ok": 1,
                "pihak_mengetahui": 1, "periode_studi_ok": 1}
KUSTOM = [
    # normal
    ("CQ1", {"semester_tujuan": 4, "ips_sebelumnya": "3,10"}, None, "batas_ditemukan", ["R51_22"]),
    ("CQ2", {"semester_tujuan": 4, "mata_kuliah": "EF234405",
             "riwayat": {"EF234201": "E", "EF234305": "A"}}, None, "tidak_memenuhi",
     ["R70_DibawahD", "R70_MinimalD"]),
    ("CQ2", {"semester_tujuan": 3, "mata_kuliah": "EF234201", "riwayat": {"EF234101": "belum_diambil"}},
     None, "tidak_memenuhi", ["R70_BelumDiambil"]),
    ("CQ5", {"semester_tujuan": 11, "semester_evaluasi": 10, "transkrip_lengkap": 1, "sks_minimal_c": 96},
     None, "memenuhi", ["R69_Gagal", "R75_DasarTerpenuhi"]),
    # nilai batas
    ("CQ1", {"semester_tujuan": 3, "ips_sebelumnya": "2,50"}, None, "batas_ditemukan", ["R51_20"]),
    ("CQ2", {"semester_tujuan": 3, "mata_kuliah": "EF234201", "riwayat": {"EF234101": "D"}},
     None, "memenuhi", ["R70_MinimalD"]),
    ("CQ3", CUTI_UMUM_OK, None, "memenuhi", ["R74_Umum"]),
    ("CQ4", {"semester_tujuan": 11, "semester_evaluasi": 10, "transkrip_lengkap": 1, "sks_minimal_c": 100},
     None, "memenuhi", ["R69_Lolos"]),
    # data kosong → data_belum_tersedia (Open World)
    ("CQ1", {"semester_tujuan": 4, "ips_sebelumnya": ""}, None, "data_belum_tersedia", []),
    ("CQ2", {"semester_tujuan": 4, "mata_kuliah": "EF234405", "riwayat": {"EF234201": "D"}},
     None, "data_belum_tersedia", ["R70_MinimalD"]),
    ("CQ3", {"semester_tujuan": 3, "alasan": "umum"}, None, "data_belum_tersedia", []),
    ("CQ4", {"semester_tujuan": 11}, None, "data_belum_tersedia", []),
    ("CQ6", {"semester_tujuan": 4}, "CQ1", "ada_data_kurang", []),
]


@pytest.mark.parametrize("cq,data,asal,status,aturan", KUSTOM,
                         ids=[f"{c}-{s}-{i}" for i, (c, _, _, s, _) in enumerate(KUSTOM)])
def test_periksa_kustom(cq, data, asal, status, aturan):
    result = regassist.periksa_kustom(cq, data, asal)
    assert result["status"] == status, result
    assert regassist.jejak_lengkap(result)[0] == aturan
    assert regassist.penjelasan(result)


def test_kustom_tidak_disimpan(onto):
    before = regassist.OWL.read_bytes()
    regassist.periksa_kustom("CQ1", {"semester_tujuan": 4, "ips_sebelumnya": "3,00"})
    assert regassist.OWL.read_bytes() == before
    assert not [x for x in onto.Mahasiswa.instances() if x.name.startswith("U_")]


@pytest.mark.parametrize("cq,data", [
    ("CQ1", {}),
    ("CQ1", {"semester_tujuan": 20}),
    ("CQ1", {"semester_tujuan": 4, "ips_sebelumnya": "4,50"}),
    ("CQ2", {"semester_tujuan": 4, "mata_kuliah": "XX"}),
    ("CQ2", {"semester_tujuan": 4, "mata_kuliah": "EF234405", "riwayat": {"EF234201": "Z"}}),
    ("CQ2", {"semester_tujuan": 4, "mata_kuliah": "EF234405", "riwayat": {"XX": "A"}}),
    ("CQ3", {"semester_tujuan": 3, "alasan": "liburan"}),
    ("CQ4", {"semester_tujuan": 5, "semester_evaluasi": 10}),
    ("CQ9", {"semester_tujuan": 4}),
])
def test_kustom_input_tidak_valid(cq, data):
    with pytest.raises(ValueError):
        regassist.periksa_kustom(cq, data)


# ---------- Kelengkapan data dummy ----------
LENGKAP = [f"M{i:02}" for i in range(1, 13)]


def test_profil_lengkap_dapat_dinalar(onto):
    """M01-M12 punya semua data sehingga tidak ada pemeriksaan yang berakhir data_belum_tersedia."""
    cuti = {r["mahasiswa"]: r["id"] for r in regassist.rows("cuti.csv")}
    for m in LENGKAP:
        for cq, konteks in (("CQ1", None), ("CQ3", cuti[m]), ("CQ4", None), ("CQ5", None)):
            hasil = regassist.answer(onto, cq, m, konteks)
            assert hasil["status"] != "data_belum_tersedia" and not hasil.get("data_kurang"), hasil
        for mk in regassist.saran_mata_kuliah(onto, m)["mata_kuliah"]:
            assert mk["data_kurang"] in ([], ["Daftar prasyarat terverifikasi"]), mk


def test_semua_aturan_terpicu_oleh_data_dummy(onto):
    terpicu = {a.label[0] for k in onto.Keputusan.instances() for a in k.aturan_terpicu}
    assert terpicu == {a.label[0] for a in onto.Aturan.instances()}


def test_rekap_sesuai_riwayat():
    """IPS, total sks, dan urutan prasyarat pada data dummy cocok dengan riwayat nilainya."""
    mk = {r["kode"]: r for r in regassist.rows("mata_kuliah.csv")}
    rekap = {r["mahasiswa"]: r for r in regassist.rows("evaluasi.csv")}
    for m in regassist.rows("mahasiswa.csv"):
        if m["id"] not in LENGKAP:
            continue
        nilai = {r["kode"]: r for r in regassist.rows("riwayat.csv")
                 if r["mahasiswa"] == m["id"] and r["nilai"]}
        poin = lambda r: regassist.BOBOT[r["nilai"]] / 10
        sks = lambda r: int(mk[r["kode"]]["sks"])
        akhir = [r for r in nilai.values() if int(r["semester"]) == int(m["semester_tujuan"]) - 1]
        ips = sum(poin(r) * sks(r) for r in akhir) / sum(map(sks, akhir))
        # 2,49 dan 3,49 adalah nilai uji batas yang tidak mungkin terbentuk persis dari nilai huruf
        assert abs(ips - float(m["ips_sebelumnya"].replace(",", "."))) < 0.031, m
        assert sum(sks(r) for r in nilai.values() if poin(r) >= 2) == int(rekap[m["id"]]["sks_minimal_c"]), m
        for r in nilai.values():
            for p in filter(None, mk[r["kode"]]["prasyarat"].split(";")):
                assert p in nilai and nilai[p]["nilai"] != "E" and int(nilai[p]["semester"]) < int(r["semester"]), (m["id"], r["kode"], p)


# ---------- Saran mata kuliah ----------
def saran(hasil):
    return {x["mata_kuliah"]: x for x in hasil["mata_kuliah"]}


def test_saran_mata_kuliah_sintetis(onto):
    hasil = regassist.saran_mata_kuliah(onto, "M05")
    mk = saran(hasil)
    assert hasil["beban"]["maks_sks"] == 22
    assert "EF234101" not in mk                                   # sudah lulus
    assert mk["EF234201"]["mengulang"] and mk["EF234201"]["status"] == "memenuhi"
    assert mk["EF234405"]["status"] == "tidak_memenuhi"           # Struktur Data bernilai E
    assert mk["EF234404"]["status"] == "memenuhi" and mk["EF234404"]["sesuai_semester"]
    assert not mk["EF234303"]["sesuai_semester"]                  # semester ganjil
    assert mk["EF234602"]["status"] == "data_belum_tersedia"      # prasyarat belum terverifikasi


def test_saran_sama_dengan_cq2(onto):
    for kode, x in saran(regassist.saran_mata_kuliah(onto, "M06")).items():
        assert x["status"] == regassist.answer(onto, "CQ2", "M06", kode)["status"]


def test_saran_profil_sendiri():
    data = {"semester_tujuan": 3, "ips_sebelumnya": "3,00", "riwayat": {"EF234101": "B"}}
    mk = saran(regassist.periksa_kustom("SARAN", data))
    assert mk["EF234201"]["status"] == "memenuhi"
    assert mk["EF234301"]["status"] == "data_belum_tersedia"      # Sistem Basis Data belum diisi
    mk = saran(regassist.periksa_kustom("SARAN", {**data, "riwayat_lengkap": 1}))
    assert mk["EF234301"]["status"] == "tidak_memenuhi"
    assert mk["EF234301"]["prasyarat"][0]["aturan"] == ["R70_BelumDiambil"]
