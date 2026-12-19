# Product Requirements Document (PRD)
## ITS-RegAssist
### Sistem Berbasis Pengetahuan untuk Penalaran Peraturan Akademik Program Sarjana ITS

**Versi:** 1.2  
**Tanggal:** 20 Desember 2026  
**Status:** Disesuaikan dengan cakupan proposal (6 CQ) dan implementasi akhir

**Perubahan dari versi 1.1:** daftar CQ di antarmuka diganti dashboard per fitur dengan inference di balik tombolnya; formulir per CQ diganti satu formulir profil; data dummy M01–M12 dilengkapi; prasyarat terverifikasi bertambah menjadi 82 mata kuliah.

**Perubahan dari versi 1.0:** cakupan dikembalikan ke 6 competency question sesuai proposal; pasal di luar Pasal 51, 68, 69, 70, 74, dan 75 dikeluarkan; antarmuka berubah dari Streamlit menjadi backend API dan frontend web terpisah; jumlah test case menjadi 22; perhitungan agregat dari transkrip dipindahkan ke pengembangan lanjutan; materi Sosialisasi dan Peraturan Rektor 18/2023 tidak dipakai sebagai sumber.

---

## 1. Ringkasan Produk

ITS-RegAssist adalah aplikasi web demonstrasi yang membantu memeriksa ketentuan akademik Program Sarjana ITS berdasarkan Peraturan Rektor ITS Nomor 33 Tahun 2025. Pengguna memilih profil akademik sintetis atau mengisi datanya sendiri, membuka fitur akademik, lalu menerima hasil penalaran beserta fakta yang digunakan, aturan yang terpicu, dan pasal sumber.

Sistem menggunakan ontologi OWL 2, aturan SWRL, reasoner Pellet melalui `owlready2`, query SPARQL untuk membaca fakta dan hasil inferensi, serta lapisan Python untuk validasi data, penggabungan hasil, dan penyusunan penjelasan. Aplikasi bersifat advisory; keputusan resmi tetap menjadi kewenangan dosen wali, departemen, dan pimpinan ITS.

## 2. Latar Belakang dan Masalah

Ketentuan akademik tersebar di beberapa pasal dan dapat saling merujuk. Hasilnya bergantung pada nilai batas, pengecualian, serta riwayat mahasiswa. Pencarian kata kunci tidak menjamin semua kondisi diperiksa secara konsisten, dan jawaban tanpa rujukan pasal sulit diverifikasi.

ITS-RegAssist menjawab dengan tiga status: **Memenuhi**, **Tidak Memenuhi**, dan **Data Belum Tersedia**. Status ketiga diperlukan karena ketiadaan fakta dalam knowledge base tidak otomatis berarti suatu syarat gagal (Open World Assumption).

## 3. Tujuan dan Ukuran Keberhasilan

### Tujuan

1. Membantu pengguna memeriksa aturan akademik terpilih untuk mahasiswa Sarjana ITS.
2. Menyajikan jawaban yang dapat ditelusuri ke fakta, aturan, dan pasal sumber.
3. Membedakan pelanggaran syarat dari data yang belum lengkap.
4. Mendemonstrasikan penerapan OWL 2, SWRL, SPARQL, dan reasoning pada regulasi akademik.

### Kriteria keberhasilan produk

- Pengguna dapat menjalankan keenam competency question (CQ).
- Setiap jawaban menampilkan status, fakta relevan, ID aturan, dan rujukan pasal.
- Data wajib yang tidak tersedia menghasilkan **Data Belum Tersedia** dan daftar data yang kurang.
- Minimal 15 test case (saat ini 22) sesuai dengan ground truth yang disusun manual.
- Pengujian mencakup kasus normal, nilai batas, pengecualian, data tidak lengkap, dan penalaran berantai.
- Reasoner tidak menemukan inkonsistensi pada data valid dan mendeteksi kasus kontradiktif yang sengaja disiapkan.

## 4. Pengguna dan Kebutuhan

| Pengguna | Kebutuhan |
|---|---|
| Mahasiswa Sarjana ITS (pengguna utama demo) | Memeriksa status persyaratan dengan hasil yang mudah dipahami dan sumber aturan yang jelas. |
| Dosen wali (pengguna pendukung) | Melihat pemeriksaan konsisten dan alasan yang dapat ditinjau. |
| Tim pengembang/penguji | Memuat data sintetis, menjalankan test case, dan memeriksa hasil penalaran serta konsistensi. |

Tidak ada autentikasi atau data akademik riil. Data yang digunakan adalah data sintetis.

## 5. Ruang Lingkup

### Termasuk dalam MVP

- Antarmuka web dengan dashboard Mata Kuliah, Semester, Pengajuan Cuti, dan Evaluasi Akademik.
- Saran mata kuliah berdasarkan prasyarat dan batas sks.
- Pemeriksaan batas sks semester berikutnya (Pasal 51).
- Pemeriksaan prasyarat mata kuliah berdasarkan nilai prasyarat (Pasal 70).
- Pemeriksaan pengajuan cuti, termasuk pengecualian cuti alasan khusus (Pasal 74).
- Pemeriksaan evaluasi pertama Tahap Sarjana di akhir semester X (Pasal 69 ayat (1) huruf b angka 1).
- Pemeriksaan dasar berhenti studi dari hasil evaluasi tersebut (Pasal 75 ayat (1) huruf d).
- Identifikasi data yang masih kurang untuk CQ lain.
- Tampilan explanation: fakta, aturan, pasal/ayat, dan catatan batas kewenangan.
- Halaman tentang dan hasil validasi test case.
- 22 test case dengan ground truth.

### Di luar MVP

- Evaluasi tahap persiapan, semester antara, sisa masa studi, syarat ujian Tugas Akhir, syarat lulus dan predikat (Pasal 33, 49–50, 71–73, 76–77).
- Perhitungan IPS, IPK, dan total sks dari transkrip penuh serta pemilihan nilai terakhir mata kuliah ulang; MVP memakai rekap sintetis.
- Program magister, doktor, profesi, vokasi, kelas internasional, dan konversi MBKM.
- Program studi selain S1 Teknik Informatika ITS.
- Integrasi SIAKAD, data riil, login, atau penyimpanan profil pribadi.

## 6. Sumber Pengetahuan

| Sumber | Penggunaan |
|---|---|
| Peraturan Rektor ITS Nomor 33 Tahun 2025 | Sumber primer aturan akademik. |
| Module Handbook Bachelor of Informatics Program ITS | Data mata kuliah, sks, dan prasyarat (prasyarat terverifikasi untuk 82 dari 109 mata kuliah). |

Pasal yang dimodelkan: Pasal 51 ayat (1)–(2), Pasal 68 ayat (3), Pasal 69 ayat (1) huruf b angka 1, Pasal 70 ayat (1), Pasal 74 ayat (1)–(6) dan (9), serta Pasal 75 ayat (1) huruf d dan ayat (2). Setiap aturan memiliki ID dan anotasi rujukan pasal/ayat.

## 7. Competency Questions dan Keluaran

| ID | Pertanyaan | Bentuk keluaran minimum |
|---|---|---|
| CQ1 | Berapa batas maksimum sks semester berikutnya? | Jumlah sks, semester dan IPS, aturan, pasal, catatan persetujuan dosen wali. |
| CQ2 | Apakah mahasiswa boleh mengambil mata kuliah berdasarkan prasyarat? | Tiga status, nilai tiap prasyarat, aturan, pasal. |
| CQ3 | Apakah pengajuan cuti dapat diterima dan berapa sisa jatah cuti? | Status, alasan, durasi, sisa jatah cuti umum, aturan pengecualian bila berlaku. |
| CQ4 | Apakah mahasiswa lolos evaluasi pertama Tahap Sarjana pada akhir semester X? | Status dan kekurangan sks terhadap syarat 100 sks bernilai minimal C. |
| CQ5 | Apakah mahasiswa memiliki dasar berhenti studi dan berdasarkan pasal apa? | Status dan rantai aturan/pasal (Pasal 69 → Pasal 75). |
| CQ6 | Data apa yang masih kurang untuk menjawab pertanyaan? | Daftar data wajib yang belum tersedia untuk CQ asal. |

## 8. Alur Pengguna Utama

1. Pengguna membuka halaman ITS-RegAssist.
2. Pengguna memilih profil mahasiswa sintetis; profil (semester, IPS, riwayat, cuti, rekap) ditampilkan dengan penanda data yang belum tersedia.
3. Pengguna membuka dashboard fitur dan menekan tombol pemeriksaannya, tanpa memilih CQ.
4. Backend membaca fakta dan hasil inferensi Pellet dengan SPARQL.
5. Jika data wajib belum tersedia, aplikasi menampilkan **Data Belum Tersedia** dan nama data yang kurang.
6. Aplikasi menampilkan hasil dan explanation: fakta, aturan, pasal sumber, serta catatan advisory.

## 9. Kebutuhan Fungsional

| ID | Kebutuhan | Prioritas | Status |
|---|---|---|---|
| F-01 | Halaman utama menjelaskan fungsi dan status advisory. | Must | Selesai |
| F-02 | Pemilihan profil mahasiswa sintetis. | Must | Selesai |
| F-03 | Dashboard per fitur yang menjalankan 6 CQ di balik tombolnya. | Must | Selesai |
| F-04 | Pemeriksaan kelengkapan data wajib. | Must | Selesai |
| F-05 | Membedakan Memenuhi, Tidak Memenuhi, dan Data Belum Tersedia. | Must | Selesai |
| F-06 | Reasoning OWL 2/SWRL dengan Pellet melalui `owlready2`. | Must | Selesai |
| F-07 | Penggabungan hasil per prasyarat di Python karena SWRL tidak mendukung agregasi. | Must | Selesai |
| F-08 | Membaca fakta dan hasil inferensi dengan SPARQL, termasuk closed-world lokal untuk riwayat `belum_diambil`. | Must | Selesai |
| F-09 | Explanation berupa fakta, ID aturan, rujukan pasal/ayat, dan kalimat alasan. | Must | Selesai |
| F-10 | Menampilkan data yang kurang. | Must | Selesai |
| F-11 | Menampilkan nilai turunan (batas sks, sisa jatah cuti, kekurangan sks). | Must | Selesai |
| F-12 | Catatan persetujuan dosen wali/keputusan resmi bila relevan. | Must | Selesai |
| F-13 | Mendeteksi dan melaporkan inkonsistensi. | Should | Selesai |
| F-14 | Menjalankan test case terhadap ground truth (`pytest` dan `regassist.py evaluasi`). | Must | Selesai |
| F-15 | Pesan yang dapat dipahami bila input tidak valid atau backend tidak tersedia. | Should | Selesai |
| F-16 | Perhitungan IPS, IPK, dan total sks dari transkrip penuh. | Could | Pengembangan lanjutan |
| F-17 | Pemeriksaan data pengguna sendiri lewat satu formulir profil, dinalar Pellet di ontologi sementara. | Should | Selesai |
| F-18 | Saran mata kuliah dengan alasan per prasyarat dan total sks terhadap batas. | Should | Selesai |

## 10. Kebutuhan Nonfungsional

- **Keterlacakan:** setiap kesimpulan dari aturan tertaut ke ID aturan dan pasal/ayat sumber.
- **Kebenaran:** nilai ambang dan pengecualian konsisten dengan naskah resmi yang telah diperiksa.
- **Keterpahaman:** antarmuka berbahasa Indonesia sederhana.
- **Privasi:** profil bawaan hanya data sintetis. Data yang diisi pengguna sendiri hanya disimpan di tab peramban, diproses sementara di server, dan tidak disimpan di sana.
- **Keandalan:** input yang sama menghasilkan jawaban yang sama.
- **Konsistensi:** kelas keputusan saling lepas; konflik aturan dilaporkan, bukan disembunyikan.
- **Kemudahan demo:** dijalankan lokal mengikuti README.
- **Keterpeliharaan:** ontologi, aturan, data, query, backend, dan frontend dipisahkan.

## 11. Rancangan Antarmuka

- **Beranda:** ringkasan profil aktif dan pintasan fitur. Pemilih mahasiswa aktif tampil di semua halaman.
- **Data Mahasiswa:** profil sintetis, atau satu formulir data sendiri (akademik, riwayat nilai, cuti, evaluasi).
- **Mata Kuliah:** tombol Saran Mata Kuliah, saringan, alasan per prasyarat, dan total sks pilihan terhadap batas.
- **Semester:** pemeriksaan batas sks semester berikutnya.
- **Pengajuan Cuti:** pemeriksaan kelayakan dan sisa jatah cuti.
- **Evaluasi Akademik:** kelulusan evaluasi dan konsekuensi akademik dalam satu pemeriksaan.
- Setiap hasil menampilkan status, penjelasan, data yang kurang, aturan, dan dasar hukum.
- **Tentang & Validasi:** deskripsi, sumber, pasal, isi basis pengetahuan, batasan, metrik dan tabel hasil test case.

Tampilan dapat disesuaikan dengan UI kampus melalui variabel CSS tanpa mengubah logika.

## 12. Model Data Konseptual

- Kelas: `Mahasiswa`, `MataKuliah`, `Pengambilan`, `NilaiHuruf`, `Pasal`, `Aturan`, `Keputusan` dengan subkelas `Memenuhi`, `TidakMemenuhi`, `DataBelumTersedia`, `PeriksaBeban`, `PeriksaMataKuliah`, `PeriksaPrasyarat`, `PengajuanCuti`, `EvaluasiSarjana`, `PeriksaDasarBerhenti`.
- Relasi utama: `memiliki_prasyarat`, `pemilik_rekaman`, `mata_kuliah_rekaman`, `bernilai`, `untuk_mahasiswa`, `mata_kuliah_tujuan`, `item_prasyarat`, `kode_prasyarat`, `memakai_rekaman`, `merujuk_evaluasi`, `aturan_terpicu`, `rujukan_aturan`, `dasar_hukum`.
- Atribut data: sks, semester kurikulum, bobot nilai, semester tujuan, IPS (perseratus), batas sks, data cuti, semester evaluasi, kelengkapan rekap, sks minimal C.

## 13. Arsitektur Produk

1. **Frontend web:** HTML, CSS, dan JavaScript statis tanpa build step; hanya memanggil API.
2. **Backend API:** FastAPI; memuat ontologi dan menjalankan Pellet sekali saat start.
3. **Lapisan Python (`regassist.py`):** validasi data, pembentukan ontologi, query SPARQL, penggabungan hasil, explanation, evaluasi.
4. **Knowledge base:** ontologi OWL 2 DL RDF/XML berisi TBox, ABox, anotasi pasal, dan 21 aturan SWRL.
5. **Reasoner:** Pellet melalui `owlready2`.
6. **Dataset dan validasi:** CSV sintetis, `tests/ground_truth.csv`, dan `pytest`.

## 14. Aturan Penanganan Hasil dan Data

- **Memenuhi:** fakta yang diperlukan tersedia dan kondisi aturan terpenuhi.
- **Tidak Memenuhi:** ada fakta eksplisit yang melanggar syarat, atau riwayat mencatat prasyarat belum diambil (closed-world lokal).
- **Data Belum Tersedia:** data wajib belum tersedia atau belum dapat diverifikasi.
- Data hilang tidak otomatis ditafsirkan sebagai gagal.
- Hasil yang bergantung pada keputusan pejabat diberi catatan advisory.

## 15. Validasi dan Pengujian

22 test case disusun dari teks pasal (draf) dan wajib diperiksa ulang oleh dua anggota secara independen.

| Kategori | Jumlah |
|---|---:|
| Kasus normal | 6 |
| Nilai batas | 7 |
| Pengecualian | 2 |
| Data tidak lengkap | 5 |
| Penalaran berantai | 2 |
| **Total** | **22** |

Metrik: akurasi keputusan, ketepatan explanation, cakupan CQ (setiap CQ minimal satu kasus), dan konsistensi (data valid konsisten; data kontradiktif terdeteksi).

## 16. Asumsi, Ketergantungan, dan Risiko

### Asumsi

- Demo memakai profil sintetis yang sudah disiapkan.
- IPS semester sebelumnya dan total sks minimal C berasal dari rekap sintetis.

### Ketergantungan

- Peraturan Rektor ITS Nomor 33 Tahun 2025 dan Module Handbook S1 Teknik Informatika ITS.
- Python 3, Java, `owlready2`, FastAPI, Uvicorn, `pytest`; Protégé untuk inspeksi ontologi.

### Risiko dan penanganan

| Risiko | Penanganan |
|---|---|
| Perbedaan versi peraturan | Tampilkan sumber dan tahun regulasi. |
| Data tidak lengkap disalahartikan sebagai gagal | Status Data Belum Tersedia dan daftar data kurang. |
| Keputusan administratif membutuhkan persetujuan manusia | Catatan advisory dan batas kewenangan. |
| Inkonsistensi aturan atau data | Kelas keputusan disjoint; uji kontradiksi. |
| Ground truth bias karena disusun bersamaan dengan sistem | Pemeriksaan ulang independen oleh dua anggota. |

## 17. Kriteria Penerimaan MVP

1. Aplikasi dapat dijalankan lokal mengikuti README.
2. Pengguna dapat memilih profil sintetis dan menjalankan setiap pemeriksaan dari dashboard terkait.
3. Jawaban mencakup tiga status dengan perilaku data tidak lengkap yang benar.
4. Jawaban yang dapat diputuskan menampilkan fakta, aturan, dan pasal/ayat sumber.
5. Minimal 15 test case dievaluasi terhadap ground truth, termasuk nilai batas dan penalaran berantai.
6. Batasan ruang lingkup dan sifat advisory terlihat oleh pengguna.

## 18. Hal yang Perlu Dipastikan Tim

- Pemeriksaan ulang ground truth oleh dua anggota secara independen.
- Apakah aturan masa studi dan periode cuti cukup direpresentasikan sebagai fakta administratif terkode.
- Penyesuaian tampilan frontend dengan UI kampus.
