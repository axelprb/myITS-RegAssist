# CONTEXT: ITS-RegAssist

## Ringkasan proyek
Final Project mata kuliah Rekayasa Sistem Berbasis Pengetahuan (EF234505, ITS), Opsi A "Build a KBS".
ITS-RegAssist adalah sistem berbasis pengetahuan yang memeriksa ketentuan akademik Program Sarjana ITS
berdasarkan Peraturan Rektor ITS Nomor 33 Tahun 2025. Teknologi inti: ontologi OWL 2 + 21 aturan SWRL,
reasoner Pellet via Owlready2, hasil dibaca dengan SPARQL. Setiap jawaban harus menyertakan status,
fakta, ID aturan yang terpicu, dan pasal sumber. Sistem bersifat advisory (bukan keputusan resmi).

Anggota: Ahmad Loka Arziki (5025241044), Mochamad Ramadhan Aditya Rachman (5025241129),
Lucky Himawan Prasetya (5025241147), Christian Mikaxelo (5025241178).
Dosen: Shintami Chusnul Hidayati, S.Kom., M.Sc., Ph.D.

## Aturan kerja
- Rencanakan dulu dan tanyakan sebelum mengubah kode. Kerjakan hanya yang diminta.
- Jangan membuat diagram, file, atau dokumen tambahan kecuali diminta.
- Bahasa antarmuka dan dokumentasi: Bahasa Indonesia.
- Jangan mengganti OWL/SWRL/Pellet dengan logika Python biasa. Keputusan HARUS berasal dari aturan SWRL
  yang dinalar Pellet. Python hanya untuk validasi, penggabungan hasil, dan penyusunan penjelasan.
  (Ketentuan dosen: aplikasi CRUD, keyword search, atau LLM-only tidak memenuhi syarat.)

## Ketentuan dosen (target minimum)
>5 competency questions, >3 skenario inferensi, >10 test case, minimal 50 fakta/instance,
reasoning yang dapat didemonstrasikan dan dijelaskan. Penilaian: knowledge acquisition 15%,
representasi 25%, reasoning 25%, implementasi 15%, evaluasi & explainability 15%, demo 5%.
Timeline: pekan 13 proposal, 14 model & build, 15–16 test & evaluate, 17 demo & submit.

## Cakupan (sudah diputuskan: 6 CQ, bukan 10 CQ di PRD v1.0)
| CQ | Pertanyaan | Pasal | Konteks |
|---|---|---|---|
| CQ1 | Batas maksimum sks semester berikutnya | 51 (1)–(2) | - |
| CQ2 | Boleh ambil mata kuliah K berdasarkan prasyarat? | 70 (1) | kode MK |
| CQ3 | Pengajuan cuti diterima? Sisa jatah cuti umum? | 74 | ID cuti |
| CQ4 | Lolos evaluasi pertama Tahap Sarjana akhir semester X (≥100 sks nilai ≥ C)? | 69 (1) b angka 1 | - |
| CQ5 | Ada dasar berhenti studi? (rantai 69 → 75) | 75 (1) d, 75 (2) | - |
| CQ6 | Data apa yang masih kurang untuk CQ lain? | semua | CQ asal |

Status keputusan: `memenuhi`, `tidak_memenuhi`, `data_belum_tersedia`, ditambah
`batas_ditemukan` (CQ1), `perlu_tinjauan` (CQ3), `belum_waktunya` / `di_luar_cakupan` (CQ4/5),
`data_lengkap` / `ada_data_kurang` (CQ6).

Open World Assumption: `TidakMemenuhi` hanya diturunkan dari fakta yang melanggar syarat.
Ketiadaan data = `data_belum_tersedia`, BUKAN gagal. Pengecualian: riwayat yang secara eksplisit
mencatat `belum_diambil` → aturan `R70_BelumDiambil` → TidakMemenuhi (closed-world lokal).

## Struktur proyek
```
ITS-RegAssist/
├── regassist.py              # inti: build ontologi, Pellet, SPARQL, penjelasan, evaluasi, CLI
├── ITS-RegAssist_Week14.owl  # ontologi RDF/XML (hasil `python regassist.py build`)
├── data/
│   ├── aturan.json           # 21 aturan SWRL: id, jika, maka, pasal
│   ├── mata_kuliah.csv       # 25 MK sem I–IV; halaman_prasyarat kosong = prasyarat belum diverifikasi
│   ├── mahasiswa.csv         # 12 profil sintetis M01–M12 (id, semester_tujuan, ips_sebelumnya "2,50")
│   ├── riwayat.csv           # 18 rekaman nilai; status nilai_final | belum_diambil
│   ├── cuti.csv              # CT01–CT05; 1=terverifikasi, 0=diketahui gagal, kosong=belum diketahui
│   └── evaluasi.csv          # rekap evaluasi: semester_evaluasi, transkrip_lengkap, sks_minimal_c
├── tests/
│   ├── ground_truth.csv      # 22 test case (draf, belum dicek ulang 2 anggota)
│   └── test_regassist.py     # pytest (50 test, semua lolos; termasuk 23 test input kustom)
├── backend/app.py            # FastAPI
├── frontend/                 # HTML/CSS/JS statis tanpa build step
│   ├── index.html
│   ├── css/style.css         # variabel warna di :root untuk disesuaikan dengan UI kampus
│   └── js/config.js, js/app.js
├── docs/PRD_ITS-RegAssist.md # PRD v1.1 (sudah disesuaikan ke 6 CQ)
├── requirements.txt          # owlready2==0.47, fastapi, uvicorn, pytest
└── README.md
```

## Menjalankan
Butuh Python 3 dan Java (Pellet). Dicek dengan Python 3.13, Owlready2 0.47, OpenJDK 21.
Owlready2 harus ≥0.30 karena SPARQL (versi 0.51 gagal dengan Java 21; pakai 0.47).
```
pip install -r requirements.txt
python regassist.py build            # bentuk ulang OWL setelah ubah CSV/aturan
python -m pytest -v
uvicorn backend.app:app --reload --port 8000     # backend
cd frontend && python -m http.server 5500         # frontend → http://localhost:5500
python regassist.py query CQ2 M04 EF234405 --teks
python regassist.py evaluasi | konsistensi | demo | stats
```
Variabel lingkungan opsional `REGASSIST_JAVA` = lokasi java.exe.

## Rincian regassist.py
- Konstanta: `IRI = "https://example.org/its-regassist/week14.owl"`, `PASAL` (id → label, mis.
  `P51_2` → "Pasal 51 ayat (2)"), `BOBOT` nilai dalam persepuluh (A=40, AB=35, B=30, BC=25, C=20, D=10, E=0),
  `KOLOM_CUTI` (rentang tiap kolom cuti), `DATA_CUTI_INTI/UMUM/KHUSUS` (kolom wajib per jalur).
- `model(onto)`: TBox. Kelas `Mahasiswa, MataKuliah, Pengambilan, NilaiHuruf, Pasal, Aturan, Keputusan`;
  subkelas Keputusan: `Memenuhi, TidakMemenuhi, DataBelumTersedia` (AllDisjoint), `PeriksaBeban,
  PeriksaMataKuliah, PeriksaPrasyarat, PengajuanCuti, EvaluasiSarjana, PeriksaDasarBerhenti`.
  Properti dibuat dengan helper `prop()`; sebagian besar FunctionalProperty.
- Loader: `load_catalog`, `load_students`, `load_records`, `load_cuti`, `load_evaluations`, `load_rules`.
  Validasi pakai `integer()`, `ips_perseratus()` (IPS disimpan ×100, "2,50" → 250), `put_unique()`.
- `build()` → World baru, isi TBox+ABox+aturan, simpan OWL. `read_kb()` → muat OWL ke World baru.
  `reason(onto)` → `sync_reasoner_pellet(infer_property_values=True, infer_data_property_values=True)`.
- Pembacaan hasil (SPARQL): `sparql(onto, query, *params)` (parameter `??1`, `??2`),
  `fakta(onto, item)` (semua data property, termasuk hasil inferensi), `status()`, `trace()`
  (aturan_terpicu & dasar_hukum → label), `individu(onto, name, kelas)`.
- Jawaban: `load_answer` (CQ1), `course_answer` (CQ2), `leave_answer` (CQ3), `evaluation_answer`
  (CQ4/CQ5), `answer(onto, cq, student, context=None, asal=None)` sebagai pintu masuk.
- Lainnya: `jejak_lengkap(result)`, `penjelasan(result)` (kalimat), `LABEL_STATUS`, `cocok()`,
  `muat_ground_truth()`, `evaluasi(onto)`, `uji_inkonsistensi()`.

### Konvensi nama individu (dipakai `answer()` untuk mencari data)
| Individu | Nama | Dibuat di |
|---|---|---|
| Mahasiswa | `M01` | load_students |
| Pemeriksaan beban (CQ1) | `Beban_{M}` (semester_tujuan, ips_perseratus) | load_students |
| Rekaman nilai | `Rekaman_{M}_{kodeMK}` (semester_pengambilan < semester_tujuan, bernilai `Nilai_X`) | load_records |
| Pemeriksaan MK (CQ2) | `MK_{M}_{kodeMK}`, hanya untuk MK dengan prasyarat terverifikasi | load_records |
| Pemeriksaan prasyarat | `PR_{M}_{kodeMK}_{kodePrasyarat}` (memakai_rekaman atau tercatat_belum_diambil=1) | load_records |
| Pengajuan cuti (CQ3) | ID dari CSV, mis. `CT01`; semester_pengajuan harus = semester_tujuan mahasiswa | load_cuti |
| Evaluasi (CQ4) | `Evaluasi_{M}` | load_evaluations |
| Dasar berhenti (CQ5) | `DasarBerhenti_{M}` (merujuk_evaluasi → Evaluasi_{M}) | load_evaluations |
| Nilai huruf | `Nilai_A` … `Nilai_E` | build |
| Pasal | `P51_1`, `P70_1`, … | build |
| Tag aturan | `Tag_{IDaturan}` | load_rules |

Catatan cuti: `jalur_umum=1` jika alasan "umum"; `jalur_khusus=1` jika "hamil" atau
"pengobatan_menghalangi_kuliah"; `total_cuti_umum = cuti_umum_terpakai + durasi` dihitung di Python.
Evaluasi: semester_evaluasi <10 → belum_waktunya, >10 → di_luar_cakupan; transkrip_lengkap=1 wajib ada sks.
Pellet mengembalikan `maks_sks` sebagai float; `load_answer` mengubahnya ke int.

## Backend (backend/app.py)
FastAPI + CORS terbuka. Ontologi dimuat dan dinalar SEKALI saat start (lifespan), disimpan di `_state`.
Akses dikunci dengan `threading.RLock()` (harus RLock: endpoint memanggil `kb()` yang juga mengunci).
Endpoint: `GET /api/info`, `GET /api/mahasiswa`, `GET /api/mahasiswa/{id}`, `GET /api/mata-kuliah`,
`POST /api/periksa` body `{cq, mahasiswa, konteks?, asal?}` → `{status, label_status, penjelasan, aturan,
pasal, data_kurang, catatan, hasil}`, `GET /api/validasi`. Label CQ5 diganti menjadi
"Dasar Berhenti Studi Terpenuhi" / "Tidak Ada Dasar Berhenti Studi".

## Frontend (frontend/)
Tanpa framework. `app.js` hanya memanggil API (tidak ada logika aturan). Halaman `#periksa`
(pilih mahasiswa + profil, pilih CQ + konteks, hasil) dan `#tentang` (info + tabel validasi).
Pengguna akan merombak tampilan agar mirip UI kampus; jaga agar logika tetap di backend.

## Status saat ini
- 22/22 test case sesuai ground truth (keputusan dan penjelasan); uji kontradiksi terdeteksi Pellet.
- Ground truth masih DRAF; wajib dicek ulang dua anggota secara independen sebelum dilaporkan.
- 55 individu dasar (25 MK + 12 mahasiswa + 18 rekaman), pas di atas batas 50.
- Belum ada: perhitungan IPS/IPK/sks dari transkrip penuh, pemilihan nilai terakhir MK ulang
  (riwayat saat ini maksimal satu rekaman per MK).

## SELESAI (2026-12-11): input data pengguna sendiri
Sudah dikerjakan dengan formulir per CQ (pilihan pengguna): `periksa_kustom()` + loader `tambah_*()` di
regassist.py, `POST /api/periksa-kustom`, mode "Pakai data sendiri" di frontend, test, README, PRD (F-17).
Rancangan awal di bawah dipertahankan sebagai catatan.

### Rancangan awal
Tujuan: di web, pengguna bisa mengisi datanya sendiri (bukan hanya memilih profil sintetis M01–M12).

Rancangan yang disarankan (konfirmasi ke pengguna sebelum mengerjakan):
1. Mode profil sintetis TETAP ada (dipakai untuk demo dan validasi). Tambah mode "Pakai data sendiri".
2. Formulir per CQ (disarankan) atau satu formulir profil lengkap. TANYAKAN pengguna mana yang dipilih.
   - CQ1: semester tujuan, IPS semester sebelumnya (boleh kosong).
   - CQ2: pilih MK (hanya yang prasyaratnya terverifikasi), lalu untuk tiap prasyarat: nilai A–E,
     "belum diambil", atau kosong (= belum tersedia).
   - CQ3: alasan, durasi, cuti_umum_terpakai, semester_awal_diikuti, tepat_tenggat, dokumen_ok,
     pihak_mengetahui, periode_studi_ok, periode_khusus_ok (tiap flag: Ya / Tidak / Belum diketahui).
   - CQ4/CQ5: semester_evaluasi, transkrip_lengkap, sks_minimal_c.
   - CQ6: dijalankan dari isian CQ asal.
3. Backend: endpoint baru, mis. `POST /api/periksa-kustom`. Untuk SETIAP permintaan:
   `onto = read_kb()` (World baru, jangan sentuh KB bersama di `_state`) → buat individu sementara
   dengan konvensi nama di atas memakai ID khusus (mis. `U_<uuid pendek>`) → `reason(onto)` →
   `answer(onto, cq, id, ...)` → buang World. Pellet menalar ±2 detik per permintaan.
   Sebaiknya refactor loader di regassist.py agar bisa menerima dict (bukan hanya baris CSV),
   misalnya fungsi `tambah_mahasiswa(onto, data)`, supaya validasi yang sama dipakai ulang.
   Catatan: individu `MK_*`/`PR_*` untuk CQ2 harus dibuat sendiri karena di build hanya dibuat
   untuk mahasiswa di CSV.
4. Data pengguna TIDAK disimpan ke CSV/OWL. Tangani error validasi sebagai HTTP 400 dengan pesan jelas.
5. Isian kosong harus menghasilkan `data_belum_tersedia`, bukan gagal (Open World).
6. Tambah test pytest untuk jalur input kustom (normal, batas, data kosong, input tidak valid).
7. Perbarui PRD (bagian privasi: "data masukan diproses sementara dan tidak disimpan") dan README.

## Hal yang sering keliru
- Jangan pakai `threading.Lock` biasa di backend (deadlock). Pakai RLock.
- Teks CSV yang mengandung koma harus dikutip (lihat ground_truth.csv).
- `semester_pengambilan` rekaman harus < semester_tujuan; `semester_pengajuan` cuti harus = semester_tujuan.
- Setelah mengubah data/aturan, jalankan `python regassist.py build` lalu `python -m pytest`.
