# ITS-RegAssist

Prototipe sistem berbasis pengetahuan (Opsi A, Final Project RSBP EF234505) untuk memeriksa ketentuan akademik Program Sarjana reguler ITS berdasarkan Peraturan Rektor ITS Nomor 33 Tahun 2025. Sistem memakai ontologi OWL 2, 21 aturan SWRL, reasoner Pellet melalui Owlready2, dan query SPARQL. Setiap jawaban menampilkan status, fakta, aturan yang terpicu, dan pasal sumber.

Hasil bersifat advisory. Keputusan resmi tetap berada pada dosen wali, departemen, dan pimpinan ITS.

## Struktur proyek

| Berkas / folder | Fungsi |
| --- | --- |
| `regassist.py` | Inti sistem: membangun ontologi dari dataset, menjalankan Pellet, membaca hasil dengan SPARQL, menyusun penjelasan, evaluasi test case, dan uji inkonsistensi. Juga dapat dipakai sebagai CLI. |
| `ITS-RegAssist_Week14.owl` | Ontologi RDF/XML (skema, fakta, aturan SWRL). Dapat dibuka di Protégé. Dibentuk ulang dengan `python regassist.py build`. |
| `data/aturan.json` | Definisi 21 aturan: ID, kondisi, kesimpulan, dan rujukan pasal. |
| `data/mata_kuliah.csv` | Katalog 109 mata kuliah semester I–VIII; 82 di antaranya prasyaratnya sudah diverifikasi ke handbook. `halaman_prasyarat` kosong berarti prasyarat belum diverifikasi. |
| `data/mahasiswa.csv`, `data/riwayat.csv` | 14 profil dan 242 rekaman nilai sintetis. M01–M12 lengkap; M13 dan M14 sengaja tidak lengkap untuk menguji `data_belum_tersedia`. `belum_diambil` dan `riwayat_lengkap=1` (mata kuliah tanpa catatan berarti belum diambil) adalah fakta eksplisit. |
| `data/cuti.csv`, `data/evaluasi.csv` | Pengajuan cuti dan rekap evaluasi sintetis. Pada data cuti, 1 = terverifikasi, 0 = diketahui gagal, kosong = belum diketahui. |
| `tests/ground_truth.csv` | 22 test case dengan hasil yang diharapkan (draf, wajib diperiksa ulang dua anggota). |
| `tests/test_regassist.py` | Pengujian `pytest`. |
| `backend/app.py` | Backend API (FastAPI). |
| `frontend/` | Frontend web statis (HTML, CSS, JavaScript tanpa build step). |
| `docs/PRD_ITS-RegAssist.md` | PRD yang disesuaikan dengan cakupan akhir. |

## Persiapan

Dibutuhkan Python 3 dan Java (Pellet berjalan di atas Java). Pengecekan terakhir memakai Python 3.13, Owlready2 0.47, dan OpenJDK 21.

```powershell
python -m pip install -r requirements.txt
java -version
```

Untuk memakai Java tertentu, isi variabel lingkungan `REGASSIST_JAVA` dengan lokasi `java.exe`.

## Menjalankan aplikasi web

Backend dan frontend dijalankan terpisah di dua terminal.

```powershell
# Terminal 1 - backend (dari folder proyek)
uvicorn backend.app:app --reload --port 8000

# Terminal 2 - frontend
cd frontend
python -m http.server 5500
```

Buka `http://localhost:5500`. Jika backend berjalan di alamat lain, ubah `frontend/js/config.js`. Dokumentasi API otomatis tersedia di `http://localhost:8000/docs`.

Tampilan dapat disesuaikan dengan UI kampus melalui variabel warna di bagian atas `frontend/css/style.css`. Frontend tidak berisi logika aturan; semua keputusan berasal dari backend.

### Endpoint API

| Metode | Path | Isi |
| --- | --- | --- |
| GET | `/api/info` | Deskripsi, sumber, pasal, statistik, daftar CQ, batasan |
| GET | `/api/mahasiswa` | Daftar profil sintetis |
| GET | `/api/mahasiswa/{id}` | Profil: semester, IPS, riwayat nilai, cuti, rekap evaluasi |
| GET | `/api/mata-kuliah` | Katalog mata kuliah dan prasyarat |
| POST | `/api/periksa` | Body `{cq, mahasiswa, konteks?, asal?}`. Hasil, penjelasan, aturan, pasal, data kurang |
| POST | `/api/periksa-kustom` | Body `{cq, data, asal?}` berisi profil pengguna sendiri. Respons sama dengan `/api/periksa` |
| POST | `/api/saran-mata-kuliah` | Body `{mahasiswa}` atau `{data}`. Batas sks dan kelayakan setiap mata kuliah yang belum lulus |
| GET | `/api/validasi` | Hasil 22 test case, metrik, dan uji inkonsistensi |

### Dashboard

Pilih mahasiswa di kanan atas, buka fitur, lalu tekan tombol pemeriksaannya. Pengguna tidak memilih CQ; tiap tombol menjalankan CQ yang sesuai.

| Dashboard | Tombol | CQ |
| --- | --- | --- |
| Mata Kuliah | Saran Mata Kuliah | CQ2 untuk setiap mata kuliah yang belum lulus, ditambah batas sks CQ1 |
| Semester | Periksa Batas SKS | CQ1 |
| Pengajuan Cuti | Periksa Kelayakan Cuti | CQ3 |
| Evaluasi Akademik | Periksa Evaluasi Akademik | CQ4 dan CQ5 |

Data yang kurang (CQ6) ditampilkan langsung pada hasil setiap dashboard.

### Memeriksa data sendiri

Pilih **Data saya sendiri** di kanan atas, lalu isi satu formulir di menu **Data Mahasiswa**. Formulir dipakai oleh semua dashboard dan hanya disimpan di tab peramban (`sessionStorage`). Isian `data` untuk API (`semester_tujuan` selalu wajib):

| Bagian | Isian | Dipakai oleh |
| --- | --- | --- |
| Akademik | `semester_tujuan`, `ips_sebelumnya` (mis. `"3,25"`) | CQ1, saran |
| Riwayat nilai | `riwayat` = `{kode: "A".."E" \| "belum_diambil" \| ""}`, `riwayat_lengkap` | CQ2, saran |
| Tujuan | `mata_kuliah` | CQ2 |
| Cuti | `alasan`, `durasi`, `cuti_umum_terpakai`, `semester_awal_diikuti`, `tepat_tenggat`, `dokumen_ok`, `pihak_mengetahui`, `periode_studi_ok`, `periode_khusus_ok` (flag: `1`, `0`, atau kosong) | CQ3 |
| Evaluasi | `semester_evaluasi`, `transkrip_lengkap`, `sks_minimal_c` | CQ4, CQ5 |

Setiap permintaan membentuk ontologi sementara berisi skema, katalog, dan 21 aturan, menambah individu pengguna (`U_xxxxxxxx`), menjalankan Pellet (±1 detik), lalu membuangnya. Server tidak menyimpan data masukan. Isian kosong menghasilkan `data_belum_tersedia`; isian tidak valid menghasilkan HTTP 400.

## Menjalankan lewat CLI

```powershell
python regassist.py build                     # bentuk ulang OWL setelah mengubah data atau aturan
python regassist.py stats
python regassist.py demo
python regassist.py query CQ1 M02 --teks
python regassist.py query CQ2 M04 EF234405
python regassist.py query CQ3 M10 CT02
python regassist.py query CQ5 M07 --teks
python regassist.py query CQ6 M13 EF234405 --asal CQ2
python regassist.py evaluasi                  # bandingkan hasil dengan tests/ground_truth.csv
python regassist.py konsistensi               # uji data kontradiktif
```

## Competency questions

| ID | Pertanyaan | Pasal | Konteks |
| --- | --- | --- | --- |
| CQ1 | Batas maksimum sks semester berikutnya | 51 | - |
| CQ2 | Boleh mengambil mata kuliah K berdasarkan prasyarat? | 70 | kode mata kuliah |
| CQ3 | Pengajuan cuti diterima? Sisa jatah cuti umum? | 74 | ID pengajuan |
| CQ4 | Lolos evaluasi pertama Tahap Sarjana di akhir semester X? | 69 (1) b angka 1 | - |
| CQ5 | Ada dasar berhenti studi? Atas pasal apa? | 75 (1) d, 69 | - |
| CQ6 | Data apa yang masih kurang untuk CQ lain? | semua | CQ asal |

## Cara kerja

1. `build` membaca CSV, memvalidasi rentang dan duplikasi, membentuk TBox dan ABox, memuat aturan SWRL, lalu menyimpan OWL.
2. Saat query, ontologi dimuat dan Pellet dijalankan (`infer_property_values`, `infer_data_property_values`). Kelas `Memenuhi`, `TidakMemenuhi`, dan `DataBelumTersedia` dideklarasikan saling lepas, sehingga keputusan bertentangan membuat ontologi tidak konsisten.
3. Fakta dan hasil inferensi (kelas keputusan, `maks_sks`, `aturan_terpicu`, `dasar_hukum`, rincian prasyarat) dibaca dengan query SPARQL. Pencarian individu berdasarkan nama memakai API Owlready2.
4. Python menggabungkan hasil per prasyarat (SWRL tidak mendukung agregasi), menentukan data yang kurang, dan menyusun penjelasan kalimat.

Penanganan Open World Assumption: `TidakMemenuhi` hanya diturunkan dari fakta yang melanggar syarat. Ketiadaan nilai tidak dianggap gagal, kecuali riwayat secara eksplisit mencatat `belum_diambil` (closed-world lokal, aturan `R70_BelumDiambil`).

## Pengujian dan evaluasi

```powershell
python -m pytest -v
```

`tests/ground_truth.csv` berisi 22 kasus: 6 normal, 7 nilai batas, 2 pengecualian, 5 data tidak lengkap, dan 2 penalaran berantai. Setiap CQ diuji minimal satu kali. Metrik:

- Akurasi keputusan: status dan nilai kunci sama dengan ground truth.
- Ketepatan penjelasan: himpunan aturan dan pasal sama dengan ground truth, serta data kurang yang diharapkan disebut.
- Konsistensi: data valid tidak memicu inkonsistensi, dan keputusan yang sengaja dibuat bertentangan terdeteksi Pellet.

Hasil saat ini: 22/22 keputusan dan 22/22 penjelasan sesuai, inkonsistensi buatan terdeteksi. Ground truth masih draf yang diturunkan dari teks pasal; dua anggota wajib memeriksanya ulang secara independen sebelum angka ini dilaporkan.

## Batasan

- Hanya Program Sarjana reguler, dengan data mahasiswa sintetis.
- IPS semester sebelumnya dan total sks bernilai minimal C dimuat dari rekap; perhitungan dari transkrip penuh dan pemilihan nilai terakhir mata kuliah ulang belum diimplementasikan.
- Evaluasi terbatas pada evaluasi pertama Tahap Sarjana di akhir semester X.
- Prasyarat hanya untuk 82 mata kuliah yang sudah diverifikasi ke handbook; 27 mata kuliah lain berstatus `data_belum_tersedia`.
- Saran mata kuliah tidak memeriksa jadwal, kuota kelas, atau syarat sks khusus (mis. Kerja Praktik dan Tugas Akhir).
- Cuti memakai fakta administratif yang sudah dikodekan (tenggat, dokumen, periode).
- Penetapan berhenti studi dan persetujuan cuti tetap melalui pejabat berwenang.

## Sumber

- EF234505 RSBP, *Instruksi Proyek Akhir*, bagian Opsi A dan Timeline Pengerjaan.
- ITS. *Peraturan Rektor Nomor 33 Tahun 2025 tentang Peraturan Akademik ITS*, Pasal 51, 68, 69, 70, 74, dan 75. [JDIH ITS](https://jdih.its.ac.id/landing_page/detail/4DD1DD12-BFCA-48C4-AA2B-DBF23CCDCAF0).
- Departemen Teknik Informatika ITS. *Module Handbook Bachelor of Informatics Program*, daftar mata kuliah di halaman PDF 4–5 dan uraian prasyarat pada halaman yang tercatat di kolom `halaman_prasyarat`. [Handbook](https://www.its.ac.id/informatika/wp-content/uploads/sites/44/2023/11/Module-Handbook-Bachelor-of-Informatics-Program-ITS.pdf).
- Owlready2. *Reasoning*, *SWRL Rules*, dan *SPARQL*. [Dokumentasi](https://owlready2.readthedocs.io/).
