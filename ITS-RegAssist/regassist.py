"""ITS-RegAssist Week 14. Bangun ontologi dan baca hasil Pellet."""
import argparse
import csv
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
from types import new_class
from uuid import uuid4

import owlready2
from owlready2 import AllDisjoint, AnnotationProperty, FunctionalProperty, Imp
from owlready2 import Thing, World, sync_reasoner_pellet

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OWL = ROOT / "ITS-RegAssist_Week14.owl"
IRI = "https://example.org/its-regassist/week14.owl"
PERATURAN = "https://jdih.its.ac.id/landing_page/detail/4DD1DD12-BFCA-48C4-AA2B-DBF23CCDCAF0"
HANDBOOK = (
    "https://www.its.ac.id/informatika/wp-content/uploads/sites/44/2023/11/"
    "Module-Handbook-Bachelor-of-Informatics-Program-ITS.pdf"
)
PASAL = {
    "P51_1": "Pasal 51 ayat (1)",
    "P51_2": "Pasal 51 ayat (2)",
    "P68_3": "Pasal 68 ayat (3)",
    "P69_1_b_1": "Pasal 69 ayat (1) huruf b angka 1",
    "P70_1": "Pasal 70 ayat (1)",
    "P74_1_a": "Pasal 74 ayat (1) huruf a",
    "P74_1_b": "Pasal 74 ayat (1) huruf b",
    "P74_2_a": "Pasal 74 ayat (2) huruf a",
    "P74_3": "Pasal 74 ayat (3)",
    "P74_4": "Pasal 74 ayat (4)",
    "P74_5": "Pasal 74 ayat (5)",
    "P74_6": "Pasal 74 ayat (6)",
    "P74_9": "Pasal 74 ayat (9)",
    "P75_1_d": "Pasal 75 ayat (1) huruf d",
    "P75_2": "Pasal 75 ayat (2)",
}
BOBOT = {"A": 40, "AB": 35, "B": 30, "BC": 25, "C": 20, "D": 10, "E": 0}
KOLOM_CUTI = {
    "semester_awal_diikuti": (0, 14),
    "durasi": (1, None),
    "cuti_umum_terpakai": (0, 4),
    "tepat_tenggat": (0, 1),
    "dokumen_ok": (0, 1),
    "pihak_mengetahui": (0, 1),
    "periode_studi_ok": (0, 1),
    "periode_khusus_ok": (0, 1),
}
DATA_CUTI_UMUM = ("semester_awal_diikuti", "cuti_umum_terpakai", "tepat_tenggat")
DATA_CUTI_KHUSUS = ("periode_khusus_ok",)
DATA_CUTI_INTI = ("alasan", "durasi", "dokumen_ok", "pihak_mengetahui", "periode_studi_ok")
DEMO = [
    ("CQ1", "M02", None),
    ("CQ2", "M01", "EF234201"),
    ("CQ2", "M04", "EF234405"),
    ("CQ2", "M05", "EF234405"),
    ("CQ3", "M10", "CT02"),
    ("CQ4", "M07", None),
    ("CQ5", "M07", None),
    ("CQ6", "M13", "EF234405"),
]


def rows(filename):
    with (DATA / filename).open(encoding="utf-8-sig", newline="") as source:
        yield from csv.DictReader(source)


def integer(value, field, minimum, maximum=None, optional=False):
    if optional and value == "":
        return None
    try:
        number = int(value)
    except ValueError as exc:
        raise ValueError(f"{field} harus berupa bilangan bulat: {value!r}") from exc
    if number < minimum or (maximum is not None and number > maximum):
        raise ValueError(f"{field} di luar rentang: {value}")
    return number


def ips_perseratus(value):
    if not value:
        return None
    try:
        number = Decimal(value.replace(",", "."))
    except InvalidOperation as exc:
        raise ValueError(f"IPS tidak valid: {value}") from exc
    if not number.is_finite() or not 0 <= number <= 4:
        raise ValueError(f"IPS di luar rentang 0-4: {value}")
    scaled = number * 100
    if scaled != scaled.to_integral_value():
        raise ValueError(f"IPS memerlukan maksimal dua angka desimal: {value}")
    return int(scaled)


def put_unique(index, key, value):
    if key in index:
        raise ValueError(f"Data ganda untuk {key}")
    index[key] = value


def model(onto):
    with onto:
        schema = {}
        for name in ("Mahasiswa", "MataKuliah", "Pengambilan", "NilaiHuruf",
                     "Pasal", "Aturan", "Keputusan"):
            schema[name] = new_class(name, (Thing,))
        keputusan = schema["Keputusan"]
        for name in ("Memenuhi", "TidakMemenuhi", "DataBelumTersedia", "PeriksaBeban",
                     "PeriksaMataKuliah", "PeriksaPrasyarat", "PengajuanCuti",
                     "EvaluasiSarjana", "PeriksaDasarBerhenti"):
            schema[name] = new_class(name, (keputusan,))
        AllDisjoint([onto.Memenuhi, onto.TidakMemenuhi, onto.DataBelumTersedia])

        def prop(name, domain, target, one=True):
            parent = schema[domain] >> schema.get(target, target)
            bases = (parent, FunctionalProperty) if one else (parent,)
            return new_class(name, bases)

        prop("memiliki_prasyarat", "MataKuliah", "MataKuliah", one=False)
        prop("pemilik_rekaman", "Pengambilan", "Mahasiswa")
        prop("mata_kuliah_rekaman", "Pengambilan", "MataKuliah")
        prop("bernilai", "Pengambilan", "NilaiHuruf")
        prop("untuk_mahasiswa", "Keputusan", "Mahasiswa")
        prop("mata_kuliah_tujuan", "PeriksaMataKuliah", "MataKuliah")
        prop("item_prasyarat", "PeriksaMataKuliah", "PeriksaPrasyarat", one=False)
        prop("kode_prasyarat", "PeriksaPrasyarat", "MataKuliah")
        prop("memakai_rekaman", "PeriksaPrasyarat", "Pengambilan")
        prop("merujuk_evaluasi", "PeriksaDasarBerhenti", "EvaluasiSarjana")
        prop("aturan_terpicu", "Keputusan", "Aturan", one=False)
        prop("rujukan_aturan", "Aturan", "Pasal", one=False)
        prop("dasar_hukum", "Keputusan", "Pasal", one=False)

        for domain, names in {
            "MataKuliah": ("sks", "semester_kurikulum", "prasyarat_terverifikasi"),
            "Pengambilan": ("semester_pengambilan",),
            "NilaiHuruf": ("bobot_persepuluh",),
            "PeriksaBeban": ("semester_tujuan", "ips_perseratus", "maks_sks"),
            "PeriksaPrasyarat": ("tercatat_belum_diambil",),
            "PengajuanCuti": (*KOLOM_CUTI, "semester_pengajuan", "jalur_umum",
                             "jalur_khusus", "total_cuti_umum"),
            "EvaluasiSarjana": ("semester_evaluasi", "transkrip_lengkap", "sks_minimal_c"),
        }.items():
            for name in names:
                prop(name, domain, int)
        prop("alasan", "PengajuanCuti", str)
        new_class("sumber", (AnnotationProperty,))
        new_class("rujukan_normatif", (AnnotationProperty,))


def load_catalog(onto):
    catalog = {}
    catalog_rows = list(rows("mata_kuliah.csv"))
    for row in catalog_rows:
        code = row["kode"]
        semester = integer(row["semester_kurikulum"], f"{code}.semester", 1, 8)
        course = onto.MataKuliah(
            code, label=[row["nama"]], sks=integer(row["sks"], f"{code}.sks", 1),
            semester_kurikulum=semester,
        )
        course.sumber = [f"{HANDBOOK}#page=4"]
        put_unique(catalog, code, course)
    for row in catalog_rows:
        course = catalog[row["kode"]]
        page = row["halaman_prasyarat"]
        if page:
            course.prasyarat_terverifikasi = 1
            course.sumber.append(f"{HANDBOOK}#page={page}")
            if row["prasyarat"]:
                course.memiliki_prasyarat = [catalog[code] for code in row["prasyarat"].split(";")]
        elif row["prasyarat"]:
            raise ValueError(f"Halaman prasyarat kurang untuk {course.name}")
    return catalog


def tambah_mahasiswa(onto, code, data, sumber):
    """Mahasiswa + pemeriksaan beban (CQ1) dari satu dict. Dipakai CSV dan masukan pengguna."""
    student = onto.Mahasiswa(code)
    student.sumber = [sumber]
    semester = integer(data["semester_tujuan"], f"{code}.semester_tujuan", 1, 14)
    target = onto.PeriksaBeban(f"Beban_{code}", untuk_mahasiswa=student, semester_tujuan=semester)
    target.ips_perseratus = ips_perseratus(data.get("ips_sebelumnya", ""))
    return student, semester


def load_students(onto):
    profiles = {}
    for row in rows("mahasiswa.csv"):
        put_unique(profiles, row["id"], tambah_mahasiswa(onto, row["id"], row, "Sintetis: data/mahasiswa.csv"))
    return profiles


def tambah_rekaman(onto, student, target_semester, course, data, sumber, semester_wajib=True):
    """Satu baris riwayat: (status, rekaman). Rekaman None jika berstatus belum_diambil."""
    code, status, grade = student.name, data["status"], data.get("nilai", "")
    if status == "nilai_final":
        if grade not in BOBOT:
            raise ValueError(f"Nilai {course.name} tidak dikenal: {grade!r}")
        semester = integer(data.get("semester", ""), f"{code}/{course.name}.semester", 1,
                           target_semester - 1, optional=not semester_wajib)
        record = onto.Pengambilan(
            f"Rekaman_{code}_{course.name}", pemilik_rekaman=student, mata_kuliah_rekaman=course,
            semester_pengambilan=semester, bernilai=onto[f"Nilai_{grade}"],
        )
        record.sumber = [sumber]
        return status, record
    if status != "belum_diambil" or grade or data.get("semester"):
        raise ValueError(f"Status atau bukti riwayat tidak valid untuk {code}/{course.name}")
    return status, None


def tambah_pemeriksaan_mk(onto, student, course, records, sumber):
    """Individu MK_* dan PR_* (CQ2) untuk satu mata kuliah berprasyarat terverifikasi."""
    check = onto.PeriksaMataKuliah(
        f"MK_{student.name}_{course.name}", untuk_mahasiswa=student, mata_kuliah_tujuan=course,
    )
    for requisite in course.memiliki_prasyarat:
        item = onto.PeriksaPrasyarat(
            f"PR_{student.name}_{course.name}_{requisite.name}",
            untuk_mahasiswa=student, kode_prasyarat=requisite,
        )
        evidence = records.get((student.name, requisite.name))
        if evidence:
            status, record = evidence
            if status == "nilai_final":
                item.memakai_rekaman = record
            else:
                item.tercatat_belum_diambil = 1
                item.sumber = [sumber]
        check.item_prasyarat.append(item)


def tutup_riwayat(records, code, catalog):
    """Riwayat dinyatakan lengkap: mata kuliah tanpa catatan berarti belum diambil (closed-world lokal)."""
    for course in catalog:
        records.setdefault((code, course), ("belum_diambil", None))


def load_records(onto, profiles, catalog):
    sumber = "Sintetis: data/riwayat.csv"
    records = {}
    for row in rows("riwayat.csv"):
        code, course = row["mahasiswa"], row["kode"]
        student, target_semester = profiles[code]
        put_unique(records, (code, course),
                   tambah_rekaman(onto, student, target_semester, catalog[course], row, sumber))
    for row in rows("mahasiswa.csv"):
        if integer(row["riwayat_lengkap"], f"{row['id']}.riwayat_lengkap", 0, 1, optional=True) == 1:
            tutup_riwayat(records, row["id"], catalog)
    for student, _ in profiles.values():
        for course in catalog.values():
            if course.prasyarat_terverifikasi == 1:
                tambah_pemeriksaan_mk(onto, student, course, records, sumber)


def tambah_cuti(onto, code, student, semester_tujuan, data, sumber):
    cuti = onto.PengajuanCuti(
        code, untuk_mahasiswa=student, semester_pengajuan=integer(
            data["semester_pengajuan"], f"{code}.semester_pengajuan", 1, 14,
        ),
    )
    if cuti.semester_pengajuan != semester_tujuan:
        raise ValueError(f"Waktu pengajuan {code} berbeda dari semester tujuan profil")
    cuti.sumber = [sumber]
    alasan = data.get("alasan", "")
    if alasan == "umum":
        cuti.jalur_umum = 1
    elif alasan in ("hamil", "pengobatan_menghalangi_kuliah"):
        cuti.jalur_khusus = 1
    elif alasan:
        raise ValueError(f"Alasan cuti belum dikenal: {alasan}")
    if alasan:
        cuti.alasan = alasan
    for field, (minimum, maximum) in KOLOM_CUTI.items():
        setattr(cuti, field, integer(data.get(field, ""), f"{code}.{field}", minimum, maximum, optional=True))
    if cuti.cuti_umum_terpakai is not None and cuti.durasi is not None:
        cuti.total_cuti_umum = cuti.cuti_umum_terpakai + cuti.durasi
    return cuti


def load_cuti(onto, profiles):
    seen = set()
    for row in rows("cuti.csv"):
        code = row["id"]
        if code in seen:
            raise ValueError(f"ID cuti berulang: {code}")
        seen.add(code)
        student, semester_tujuan = profiles[row["mahasiswa"]]
        tambah_cuti(onto, code, student, semester_tujuan, row, "Sintetis: data/cuti.csv")


def tambah_evaluasi(onto, student, semester_tujuan, data, sumber):
    code = student.name
    semester = integer(data["semester_evaluasi"], f"{code}.semester_evaluasi", 1, semester_tujuan - 1)
    completed = integer(data["transkrip_lengkap"], "transkrip_lengkap", 0, 1)
    credits = integer(data.get("sks_minimal_c", ""), "sks_minimal_c", 0, optional=True)
    if completed == 1 and credits is None:
        raise ValueError(f"Total sks harus tersedia untuk rekap lengkap: {code}")
    evaluation = onto.EvaluasiSarjana(
        f"Evaluasi_{code}", untuk_mahasiswa=student, semester_evaluasi=semester,
        transkrip_lengkap=completed, sks_minimal_c=credits,
    )
    evaluation.sumber = [sumber]
    onto.PeriksaDasarBerhenti(
        f"DasarBerhenti_{code}", untuk_mahasiswa=student, merujuk_evaluasi=evaluation,
    )


def load_evaluations(onto, profiles):
    seen = set()
    for row in rows("evaluasi.csv"):
        code = row["mahasiswa"]
        if code in seen:
            raise ValueError(f"Evaluasi ganda: {code}")
        seen.add(code)
        student, semester_tujuan = profiles[code]
        tambah_evaluasi(onto, student, semester_tujuan, row, "Rekap sintetis: data/evaluasi.csv")


def load_rules(onto, laws):
    rules = json.loads((DATA / "aturan.json").read_text(encoding="utf-8-sig"))
    metadata = {}
    with onto:
        for entry in rules:
            rule_id = entry["id"]
            references = [laws[law_id] for law_id in entry["pasal"]]
            tag = onto.Aturan(f"Tag_{rule_id}", label=[rule_id], rujukan_aturan=references)
            put_unique(metadata, rule_id, tag)
            rule = Imp(rule_id, label=[rule_id], rujukan_normatif=[x.label[0] for x in references])
            laws_in_head = ", ".join(f"dasar_hukum(?x, {x.name})" for x in references)
            rule.set_as_rule(
                f"{entry['jika']} -> {entry['maka']}, aturan_terpicu(?x, {tag.name}), {laws_in_head}"
            )


def kerangka():
    """Skema, pasal, katalog, dan aturan SWRL tanpa data mahasiswa."""
    world = World()
    onto = world.get_ontology(IRI)
    model(onto)
    laws = {code: onto.Pasal(code, label=[label], sumber=[PERATURAN]) for code, label in PASAL.items()}
    for letter, weight in BOBOT.items():
        onto.NilaiHuruf(f"Nilai_{letter}", label=[letter], bobot_persepuluh=weight,
                        rujukan_normatif=[PASAL["P68_3"]], sumber=[PERATURAN])
    catalog = load_catalog(onto)
    load_rules(onto, laws)
    return onto, catalog


def build():
    onto, catalog = kerangka()
    profiles = load_students(onto)
    load_records(onto, profiles, catalog)
    load_cuti(onto, profiles)
    load_evaluations(onto, profiles)
    onto.save(file=str(OWL), format="rdfxml")
    return onto


def stats(onto):
    base = {name: len(list(onto[name].instances())) for name in ("MataKuliah", "Mahasiswa", "Pengambilan")}
    return {
        "individu_dasar": base,
        "total_dasar": sum(base.values()),
        "mata_kuliah_prasyarat_terverifikasi": sum(
            item.prasyarat_terverifikasi == 1 for item in onto.MataKuliah.instances()
        ),
        "aturan_swrl": len(list(onto.rules())),
    }


SPARQL_PREFIX = (
    f"PREFIX : <{IRI}#>\n"
    "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n"
    "PREFIX owl: <http://www.w3.org/2002/07/owl#>\n"
)


def sparql(onto, query, *params):
    """Jalankan SPARQL pada world ontologi. Parameter ??1, ??2 diisi dari params."""
    return list(onto.world.sparql(SPARQL_PREFIX + query, list(params)))


def fakta(onto, item):
    """Semua nilai data property milik satu individu, termasuk hasil inferensi."""
    rows = sparql(onto, """
        SELECT ?p ?v WHERE { ??1 ?p ?v . ?p a owl:DatatypeProperty . }
    """, item)
    return {prop.name: value for prop, value in rows}


def status(onto, item):
    rows = sparql(onto, """
        SELECT ?k WHERE { ??1 a ?k . FILTER(?k = :Memenuhi || ?k = :TidakMemenuhi) }
    """, item)
    kinds = {row[0].name for row in rows}
    if "Memenuhi" in kinds:
        return "memenuhi"
    if "TidakMemenuhi" in kinds:
        return "tidak_memenuhi"
    return "data_belum_tersedia"


def trace(onto, item):
    rules = sparql(onto, "SELECT ?l WHERE { ??1 :aturan_terpicu ?a . ?a rdfs:label ?l . }", item)
    laws = sparql(onto, "SELECT ?l WHERE { ??1 :dasar_hukum ?p . ?p rdfs:label ?l . }", item)
    return {
        "aturan": sorted({row[0] for row in rules}),
        "pasal": sorted({row[0] for row in laws}),
    }


def individu(onto, name, kelas):
    found = onto[name]
    if found is None or not isinstance(found, onto[kelas]):
        return None
    return found


def course_answer(onto, student, course_code):
    course = individu(onto, course_code, "MataKuliah")
    if course is None:
        raise ValueError(f"Kode mata kuliah tidak dikenal: {course_code}")
    base = {"pasal_rujukan": PASAL["P70_1"], "mata_kuliah": course_code,
            "nama_mata_kuliah": course.label[0]}
    check = individu(onto, f"MK_{student}_{course_code}", "PeriksaMataKuliah")
    if check is None:
        return {**base, "status": "data_belum_tersedia", "data_kurang": ["Daftar prasyarat terverifikasi"]}
    rows = sparql(onto, """
        SELECT ?item ?mk ?nilai ?belum WHERE {
            ??1 :item_prasyarat ?item .
            ?item :kode_prasyarat ?mk .
            OPTIONAL { ?item :memakai_rekaman ?r . ?r :bernilai ?n . ?n rdfs:label ?nilai . }
            OPTIONAL { ?item :tercatat_belum_diambil ?belum . }
        } ORDER BY ?mk
    """, check)
    items = []
    missing = []
    for item, requisite, grade, not_taken in rows:
        code = requisite.name
        detail = {"prasyarat": code, "nama": requisite.label[0], "status": status(onto, item),
                  **trace(onto, item)}
        if grade is not None:
            detail["nilai"] = grade
        elif not_taken == 1:
            detail["riwayat"] = "belum_diambil"
        else:
            missing.append(f"Nilai final atau status pengambilan {code}")
        items.append(detail)
    result = "memenuhi"
    if any(item["status"] == "tidak_memenuhi" for item in items):
        result = "tidak_memenuhi"
    elif missing:
        result = "data_belum_tersedia"
    result_data = {**base, "status": result, "prasyarat": items, "data_kurang": missing}
    if not items:
        result_data["keterangan"] = "Katalog terverifikasi mencatat mata kuliah tanpa prasyarat."
    return result_data


def saran_mata_kuliah(onto, student):
    """Kelayakan setiap mata kuliah yang belum lulus, dibaca dari hasil inferensi Pasal 70 dan 51.

    Python hanya menyaring dan mengurutkan; status tiap mata kuliah berasal dari aturan R70_*.
    """
    owner = individu(onto, student, "Mahasiswa")
    if owner is None:
        raise ValueError(f"ID mahasiswa sintetis tidak dikenal: {student}")
    beban = load_answer(onto, student)
    semester = beban["semester_tujuan"]
    nilai = {course.name: grade for course, grade in sparql(onto, """
        SELECT ?mk ?l WHERE { ?r :pemilik_rekaman ??1 ; :mata_kuliah_rekaman ?mk ; :bernilai ?n . ?n rdfs:label ?l . }
    """, owner)}
    daftar = []
    for course in onto.MataKuliah.instances():
        grade = nilai.get(course.name)
        if grade not in (None, "E"):
            continue  # sudah lulus, tidak perlu disarankan
        daftar.append({
            **course_answer(onto, student, course.name), "sks": course.sks,
            "semester_kurikulum": course.semester_kurikulum, "mengulang": grade == "E",
            # semester ganjil/genap yang sama dan tidak melampaui semester tujuan
            "sesuai_semester": course.semester_kurikulum <= semester
            and course.semester_kurikulum % 2 == semester % 2,
        })
    daftar.sort(key=lambda x: (x["semester_kurikulum"], x["mata_kuliah"]))
    return {"mahasiswa": student, "beban": beban, "mata_kuliah": daftar}


def leave_answer(onto, student, leave_id):
    item = individu(onto, leave_id, "PengajuanCuti")
    owner = sparql(onto, "SELECT ?m WHERE { ??1 :untuk_mahasiswa ?m . }", item) if item else []
    if item is None or not owner or owner[0][0].name != student:
        raise ValueError(f"Pengajuan {leave_id} tidak ditemukan untuk {student}")
    data = fakta(onto, item)
    alasan = sparql(onto, "SELECT ?a WHERE { ??1 :alasan ?a . }", item)
    result = status(onto, item)
    fields = DATA_CUTI_INTI
    if data.get("jalur_umum") == 1:
        fields += DATA_CUTI_UMUM
    elif data.get("jalur_khusus") == 1:
        fields += DATA_CUTI_KHUSUS
    missing = [name for name in fields
               if name not in data and not (name == "alasan" and alasan)]
    if "cuti_umum_terpakai" not in data and "cuti_umum_terpakai" not in missing:
        missing.append("cuti_umum_terpakai untuk menghitung sisa kuota")
    if result == "data_belum_tersedia" and data.get("jalur_khusus") == 1 and data.get("periode_khusus_ok") == 0:
        result = "perlu_tinjauan"
    remaining = None
    projected = None
    if "cuti_umum_terpakai" in data:
        remaining = 4 - data["cuti_umum_terpakai"]
        if result == "memenuhi":
            projected = remaining if data.get("jalur_khusus") == 1 else remaining - data["durasi"]
    return {
        "status": result,
        "id_pengajuan": leave_id,
        "alasan": alasan[0][0] if alasan else None,
        "durasi": data.get("durasi"),
        "sisa_kuota_umum_saat_ini": remaining,
        "proyeksi_sisa_kuota_umum": projected,
        "data_kurang": missing,
        **trace(onto, item),
        "catatan": "Hasil pemeriksaan awal. Persetujuan cuti mengikuti Pasal 74 ayat (5).",
    }


def evaluation_answer(onto, student, cq):
    item = individu(onto, f"Evaluasi_{student}", "EvaluasiSarjana")
    if item is None:
        return {"status": "data_belum_tersedia", "data_kurang": ["Rekap evaluasi akhir semester X"]}
    data = fakta(onto, item)
    semester = data["semester_evaluasi"]
    if semester < 10:
        return {"status": "belum_waktunya", "semester_evaluasi": semester, "data_kurang": []}
    if semester > 10:
        return {"status": "di_luar_cakupan", "semester_evaluasi": semester, "data_kurang": []}
    result = status(onto, item)
    credits = data.get("sks_minimal_c")
    evaluation = {
        "status": result, "semester_evaluasi": semester,
        "sks_minimal_c": credits,
        "kekurangan_sks": max(0, 100 - credits) if result != "data_belum_tersedia" else None,
        "data_kurang": ["Rekap akhir semester X yang lengkap"] if result == "data_belum_tersedia" else [],
        **trace(onto, item),
    }
    if cq == "CQ4":
        return evaluation
    basis = individu(onto, f"DasarBerhenti_{student}", "PeriksaDasarBerhenti")
    return {
        "status": status(onto, basis), "evaluasi_dasar": evaluation,
        "data_kurang": evaluation["data_kurang"], **trace(onto, basis),
        "catatan": "Status ini merujuk pada dasar yang diperiksa. Penetapan resmi melalui Keputusan Rektor.",
    }


def load_answer(onto, student):
    item = individu(onto, f"Beban_{student}", "PeriksaBeban")
    data = fakta(onto, item)
    value = data.get("maks_sks")
    if value is not None:
        value = int(value)
    semester = data["semester_tujuan"]
    result = {
        "status": "batas_ditemukan" if value is not None else "data_belum_tersedia",
        "semester_tujuan": semester, "ips_sebelumnya": None,
        "maks_sks": value, "persetujuan_dosen_wali": semester >= 3,
        "data_kurang": [f"IPS semester {semester - 1}"] if value is None else [],
        **trace(onto, item),
    }
    if "ips_perseratus" in data:
        result["ips_sebelumnya"] = f"{data['ips_perseratus'] / 100:.2f}".replace(".", ",")
    return result


def answer(onto, cq, student, context=None, asal=None):
    if individu(onto, student, "Mahasiswa") is None:
        raise ValueError(f"ID mahasiswa sintetis tidak dikenal: {student}")
    if cq == "CQ6":
        original = asal or "CQ2"
        if original not in ("CQ1", "CQ2", "CQ3", "CQ4", "CQ5"):
            raise ValueError("CQ6 membutuhkan kueri asal CQ1-CQ5")
        outcome = answer(onto, original, student, context)
        result = {"cq_asal": original, "status_asal": outcome["status"],
                  "data_kurang": outcome.get("data_kurang", [])}
        result["status"] = "data_lengkap" if not result["data_kurang"] else "ada_data_kurang"
    elif cq == "CQ1":
        result = load_answer(onto, student)
    elif cq == "CQ2":
        if not context:
            raise ValueError("CQ2 membutuhkan kode mata kuliah")
        result = course_answer(onto, student, context)
    elif cq == "CQ3":
        if not context:
            raise ValueError("CQ3 membutuhkan ID pengajuan cuti")
        result = leave_answer(onto, student, context)
    elif cq in ("CQ4", "CQ5"):
        result = evaluation_answer(onto, student, cq)
    else:
        raise ValueError(f"CQ tidak dikenal: {cq}")
    return {"cq": cq, "mahasiswa": student, **result}


def periksa_kustom(cq, data, asal=None):
    """Periksa profil milik pengguna di World sementara. Tidak ada yang disimpan ke CSV/OWL.

    cq: CQ1-CQ6, atau SARAN untuk saran mata kuliah.
    data: satu profil (lihat README), semester_tujuan wajib. Hanya bagian yang dibutuhkan cq yang dibaca.
    Isian kosong tidak dibuat sebagai fakta sehingga hasilnya data_belum_tersedia (Open World).
    """
    target = (asal or "CQ2") if cq == "CQ6" else cq
    if target not in ("CQ1", "CQ2", "CQ3", "CQ4", "CQ5", "SARAN"):
        raise ValueError(f"CQ tidak dikenal: {cq if cq != 'CQ6' else asal}")
    data = {key: value if isinstance(value, dict) else "" if value is None else str(value).strip()
            for key, value in (data or {}).items()}
    if not data.get("semester_tujuan"):
        raise ValueError("Semester tujuan wajib diisi")
    code = f"U_{uuid4().hex[:8]}"
    sumber = "Masukan pengguna (sementara, tidak disimpan)"
    onto, catalog = kerangka()
    try:
        student, semester = tambah_mahasiswa(onto, code, data, sumber)
        context = None
        if target in ("CQ2", "SARAN"):
            tujuan = catalog.values()
            if target == "CQ2":
                context = data.get("mata_kuliah", "")
                if context not in catalog:
                    raise ValueError(f"Kode mata kuliah tidak dikenal: {context}")
                tujuan = [catalog[context]]
            riwayat = data.get("riwayat") or {}
            if not isinstance(riwayat, dict):
                raise ValueError("Riwayat harus berupa pasangan kode mata kuliah dan nilai")
            records = {}
            for course, value in riwayat.items():
                if course not in catalog:
                    raise ValueError(f"Kode mata kuliah tidak dikenal: {course}")
                if value:  # kosong = belum tersedia, tidak dibuat
                    row = ({"status": "belum_diambil"} if value == "belum_diambil"
                           else {"status": "nilai_final", "nilai": str(value)})
                    records[(code, course)] = tambah_rekaman(
                        onto, student, semester, catalog[course], row, sumber, semester_wajib=False)
            if integer(data.get("riwayat_lengkap", ""), "riwayat_lengkap", 0, 1, optional=True) == 1:
                tutup_riwayat(records, code, catalog)
            for course in tujuan:
                if course.prasyarat_terverifikasi == 1:
                    tambah_pemeriksaan_mk(onto, student, course, records, sumber)
        elif target == "CQ3":
            context = f"Cuti_{code}"
            tambah_cuti(onto, context, student, semester,
                        {**data, "semester_pengajuan": str(semester)}, sumber)
        elif target in ("CQ4", "CQ5") and data.get("semester_evaluasi"):
            # rekap yang tidak dinyatakan lengkap diperlakukan belum lengkap → data_belum_tersedia
            tambah_evaluasi(onto, student, semester,
                            {**data, "transkrip_lengkap": data.get("transkrip_lengkap") or "0"}, sumber)
        reason(onto)
        result = saran_mata_kuliah(onto, code) if cq == "SARAN" else answer(onto, cq, code, context, asal)
    except ValueError as exc:
        raise ValueError(str(exc).replace(f"{code}/", "").replace(f"{code}.", "")
                         .replace(code, "data Anda")) from exc
    finally:
        onto.world.close()
    result["mahasiswa"] = "data_sendiri"
    if "id_pengajuan" in result:
        result["id_pengajuan"] = "Anda"
    return result


LABEL_STATUS = {
    "memenuhi": "Memenuhi",
    "tidak_memenuhi": "Tidak Memenuhi",
    "data_belum_tersedia": "Data Belum Tersedia",
    "batas_ditemukan": "Batas Ditemukan",
    "perlu_tinjauan": "Perlu Tinjauan",
    "belum_waktunya": "Belum Waktunya",
    "di_luar_cakupan": "Di Luar Cakupan",
    "data_lengkap": "Data Lengkap",
    "ada_data_kurang": "Ada Data Kurang",
}
GROUND_TRUTH = ROOT / "tests" / "ground_truth.csv"


def jejak_lengkap(result):
    """Gabungan aturan dan pasal dari hasil utama, rantai evaluasi, dan tiap prasyarat."""
    parts = [result, result.get("evaluasi_dasar") or {}, *result.get("prasyarat", [])]
    aturan = sorted({x for part in parts for x in part.get("aturan", [])})
    pasal = sorted({x for part in parts for x in part.get("pasal", [])})
    return aturan, pasal


def penjelasan(result):
    """Ringkasan kalimat dari hasil satu CQ."""
    cq, st = result["cq"], result["status"]
    kurang = ", ".join(result.get("data_kurang", []))
    if cq == "CQ1":
        if st == "data_belum_tersedia":
            return f"Batas sks belum dapat ditentukan karena data berikut belum tersedia: {kurang}."
        teks = f"Pada semester {result['semester_tujuan']}, batas beban belajar paling banyak {result['maks_sks']} sks"
        if result.get("ips_sebelumnya"):
            teks += f" berdasarkan IPS semester sebelumnya {result['ips_sebelumnya']}"
        teks += "."
        if result.get("persetujuan_dosen_wali"):
            teks += " Pengambilan tetap memerlukan persetujuan dosen wali."
        return teks
    if cq == "CQ2":
        nama = result.get("nama_mata_kuliah", result["mata_kuliah"])
        rinci = "; ".join(
            f"{x['nama']} ({x['prasyarat']}): " + (
                f"nilai {x['nilai']}" if "nilai" in x else
                "tercatat belum diambil" if x.get("riwayat") else "nilai belum tercatat")
            for x in result.get("prasyarat", []))
        awal = {
            "memenuhi": f"Prasyarat {nama} terpenuhi.",
            "tidak_memenuhi": f"Prasyarat {nama} tidak terpenuhi karena ada prasyarat dengan nilai di bawah D atau belum diambil.",
            "data_belum_tersedia": f"Kelayakan mengambil {nama} belum dapat dipastikan. Data yang kurang: {kurang}.",
        }[st]
        return f"{awal} Rincian: {rinci}." if rinci else awal
    if cq == "CQ3":
        if st == "memenuhi":
            teks = f"Pengajuan {result['id_pengajuan']} memenuhi ketentuan cuti yang dimodelkan."
            if result.get("proyeksi_sisa_kuota_umum") is not None:
                teks += f" Proyeksi sisa jatah cuti umum: {result['proyeksi_sisa_kuota_umum']} semester."
            if result.get("alasan") in ("hamil", "pengobatan_menghalangi_kuliah"):
                teks += " Cuti alasan khusus tidak mengurangi hak cuti umum."
            return teks
        if st == "tidak_memenuhi":
            return f"Pengajuan {result['id_pengajuan']} tidak memenuhi ketentuan. Lihat aturan yang terpicu untuk syarat yang dilanggar."
        return f"Pengajuan {result['id_pengajuan']} belum dapat diputuskan. Data yang kurang: {kurang}."
    if cq in ("CQ4", "CQ5"):
        ev = result if cq == "CQ4" else result.get("evaluasi_dasar", result)
        if ev["status"] == "belum_waktunya":
            return "Evaluasi pertama Tahap Sarjana dilakukan pada akhir semester X; rekap yang tersedia belum sampai ke sana."
        if ev["status"] == "data_belum_tersedia":
            return f"Evaluasi belum dapat diputuskan. Data yang kurang: {kurang}."
        if ev["status"] == "di_luar_cakupan":
            return "Rekap berada di luar cakupan evaluasi pertama Tahap Sarjana."
        teks = f"Pada akhir semester X tercatat {ev['sks_minimal_c']} sks bernilai minimal C"
        teks += " sehingga syarat 100 sks terpenuhi." if ev["status"] == "memenuhi" else \
            f", kurang {ev['kekurangan_sks']} sks dari syarat 100 sks."
        if cq == "CQ5":
            teks += (" Hasil ini menjadi dasar berhenti studi menurut Pasal 75 ayat (1) huruf d. "
                     "Penetapan resmi tetap melalui Keputusan Rektor.") if st == "memenuhi" else \
                " Karena itu tidak ada dasar berhenti studi dari evaluasi ini."
        return teks
    if cq == "CQ6":
        if st == "data_lengkap":
            return f"Semua data yang dibutuhkan {result['cq_asal']} sudah tersedia."
        return f"Untuk menjawab {result['cq_asal']}, data berikut masih dibutuhkan: {kurang}."
    return ""


def cocok(result, case):
    """Bandingkan satu hasil dengan satu baris ground truth."""
    keputusan = result["status"] == case["status"]
    if case["kunci"]:
        keputusan = keputusan and str(result.get(case["kunci"])) == case["nilai"]
    aturan, pasal = jejak_lengkap(result)
    harap_aturan = sorted(x for x in case["aturan"].split(";") if x)
    harap_pasal = sorted(x for x in case["pasal"].split(";") if x)
    penjelas = aturan == harap_aturan and pasal == harap_pasal
    if case["data_kurang"]:
        penjelas = penjelas and any(case["data_kurang"] in x for x in result.get("data_kurang", []))
    return keputusan, penjelas, aturan, pasal


def muat_ground_truth():
    with GROUND_TRUTH.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def evaluasi(onto):
    rows = []
    for case in muat_ground_truth():
        result = answer(onto, case["cq"], case["mahasiswa"], case["konteks"] or None, case["asal"] or None)
        keputusan, penjelas, aturan, pasal = cocok(result, case)
        rows.append({
            "id": case["id"], "kategori": case["kategori"], "cq": case["cq"],
            "mahasiswa": case["mahasiswa"], "konteks": case["konteks"],
            "harapan": case["status"] + (f" ({case['kunci']}={case['nilai']})" if case["kunci"] else ""),
            "hasil": result["status"] + (f" ({case['kunci']}={result.get(case['kunci'])})" if case["kunci"] else ""),
            "keputusan_benar": keputusan, "penjelasan_benar": penjelas,
            "aturan": aturan, "pasal": pasal,
        })
    total = len(rows)
    return {
        "jumlah_kasus": total,
        "akurasi_keputusan": sum(r["keputusan_benar"] for r in rows) / total,
        "ketepatan_penjelasan": sum(r["penjelasan_benar"] for r in rows) / total,
        "kasus": rows,
    }


def uji_inkonsistensi():
    """Sisipkan keputusan yang bertentangan dengan aturan, lalu pastikan Pellet melaporkannya.

    Rekaman M01 untuk Dasar Pemrograman bernilai D sehingga R70_MinimalD menurunkan Memenuhi.
    Pemeriksaan yang sama diberi TidakMemenuhi secara manual. Karena kedua kelas disjoint,
    ontologi harus menjadi tidak konsisten.
    """
    onto = read_kb()
    item = onto["PR_M01_EF234201_EF234101"]
    item.is_a.append(onto.TidakMemenuhi)
    try:
        reason(onto)
    except owlready2.OwlReadyInconsistentOntologyError:
        return {"terdeteksi": True, "kasus": "PR_M01_EF234201_EF234101 diberi TidakMemenuhi padahal nilai D"}
    return {"terdeteksi": False, "kasus": "PR_M01_EF234201_EF234101"}


def read_kb():
    if not OWL.is_file():
        raise ValueError("Berkas OWL belum tersedia. Jalankan python regassist.py build.")
    with OWL.open("rb") as source:
        return World().get_ontology(IRI).load(fileobj=source)


def reason(onto):
    java = os.environ.get("REGASSIST_JAVA")
    if java:
        owlready2.JAVA_EXE = java
    sync_reasoner_pellet([onto], infer_property_values=True, infer_data_property_values=True, debug=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("build", "stats", "demo", "evaluasi", "konsistensi"):
        commands.add_parser(command)
    query = commands.add_parser("query")
    query.add_argument("cq", choices=[f"CQ{i}" for i in range(1, 7)])
    query.add_argument("mahasiswa")
    query.add_argument("konteks", nargs="?", help="Kode mata kuliah (CQ2) atau ID pengajuan (CQ3)")
    query.add_argument("--asal", choices=[f"CQ{i}" for i in range(1, 6)], help="Kueri asal untuk CQ6")
    query.add_argument("--teks", action="store_true", help="Tambahkan penjelasan kalimat")
    args = parser.parse_args()
    try:
        if args.command == "konsistensi":
            result = uji_inkonsistensi()
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return
        onto = build() if args.command == "build" else read_kb()
        if args.command in ("build", "stats"):
            result = stats(onto)
        else:
            reason(onto)
            if args.command == "demo":
                result = [answer(onto, cq, student, context) for cq, student, context in DEMO]
            elif args.command == "evaluasi":
                result = evaluasi(onto)
            else:
                result = answer(onto, args.cq, args.mahasiswa, args.konteks, args.asal)
                if args.teks:
                    result["penjelasan"] = penjelasan(result)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, KeyError, owlready2.OwlReadyError, OSError) as exc:
        parser.exit(status=1, message=f"Gagal: {exc}\n")


if __name__ == "__main__":
    main()
