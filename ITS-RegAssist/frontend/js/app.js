// Frontend ITS-RegAssist: hanya memanggil backend API, tanpa logika aturan di sini.
const API = window.REGASSIST_API;
const SENDIRI = "sendiri";          // nilai pilihan "Data saya sendiri"
const KUNCI = "regassist-profil";   // profil sendiri hanya disimpan di tab peramban ini
const $ = (id) => document.getElementById(id);
const state = { info: null, mahasiswa: [], mataKuliah: [], nama: {}, aktif: null, profil: null, saran: null, pilihan: new Set() };

const esc = (v) => String(v ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const isi = (v) => v !== null && v !== undefined && v !== "";
const kosong = (v, teks = "belum tersedia") => (isi(v) ? esc(v) : `<span class="kosong">${teks}</span>`);
const yaTidak = (v) => kosong({ 1: "Ya", 0: "Tidak" }[v]);
const ALASAN = { umum: "Umum", hamil: "Hamil", pengobatan_menghalangi_kuliah: "Pengobatan yang menghalangi kuliah" };
const NILAI = ["A", "AB", "B", "BC", "C", "D", "E"];

async function api(path, body) {
  const res = await fetch(API + path, body ? {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  } : undefined);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : `Permintaan gagal (${res.status})`);
  return data;
}

function tampilkanError(msg) {
  $("error").hidden = !msg;
  $("error").textContent = msg || "";
}

// ---------- Profil aktif ----------
const sendiri = () => state.aktif === SENDIRI;

function bacaSendiri() {
  try { return JSON.parse(sessionStorage.getItem(KUNCI)) || { riwayat: {} }; } catch { return { riwayat: {} }; }
}

// Profil sendiri disusun ke bentuk yang sama dengan GET /mahasiswa/{id} agar semua dashboard seragam.
function profilSendiri() {
  const d = bacaSendiri();
  const adaCuti = ["alasan", "durasi"].some((k) => isi(d[k]));
  return {
    id: "Data saya sendiri", data: d, semester_tujuan: d.semester_tujuan, ips_sebelumnya: d.ips_sebelumnya,
    riwayat: Object.entries(d.riwayat).filter(([, n]) => NILAI.includes(n))
      .map(([kode, nilai]) => ({ kode, nama: state.nama[kode], nilai, semester: null })),
    cuti: adaCuti ? [{ ...d, id: "Pengajuan saya" }] : [],
    evaluasi: isi(d.semester_evaluasi) ? d : null,
  };
}

let muatKe = 0;
async function gantiProfil(id) {
  const ke = ++muatKe;
  tampilkanError("");
  try {
    const profil = id === SENDIRI ? null : await api(`/mahasiswa/${id}`);
    if (ke !== muatKe) return;       // pengguna sudah memilih profil lain
    state.aktif = id;
    state.profil = profil || profilSendiri();
    state.saran = null;
    state.pilihan.clear();
    $("pilih-mahasiswa").value = id;
    tampilkan();
  } catch (e) { tampilkanError(e.message); }
}

const periksa = (cq, konteks) => (sendiri()
  ? api("/periksa-kustom", { cq, data: bacaSendiri() })
  : api("/periksa", { cq, mahasiswa: state.aktif, konteks }));

// Menjalankan satu pemeriksaan dari tombol dashboard. Hasil dibuang jika profil/halaman sudah berganti.
async function jalankan(tombol, tujuan, kerja) {
  const ke = muatKe;
  const teks = tombol.textContent;
  tampilkanError("");
  tombol.disabled = true;
  tombol.textContent = "Memeriksa…";
  try {
    const html = await kerja();
    if (ke !== muatKe || !tujuan.isConnected) return;
    tujuan.innerHTML = html;
    tujuan.hidden = false;
    tujuan.scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (e) {
    if (ke === muatKe) tampilkanError(e.message);
  } finally {
    tombol.disabled = false;
    tombol.textContent = teks;
  }
}

// ---------- Komponen bersama ----------
const barisKv = (pasangan) => `<dl class="kv">${pasangan.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${v}</dd>`).join("")}</dl>`;

function tabelRiwayat(p) {
  if (!p.riwayat.length) return '<p class="kosong">Belum ada riwayat nilai.</p>';
  return `<div class="gulir"><table><tr><th>Smt</th><th>Kode</th><th>Mata kuliah</th><th>Nilai</th></tr>${p.riwayat.map((r) => `
    <tr><td>${kosong(r.semester, "-")}</td><td>${esc(r.kode)}</td><td>${esc(r.nama)}</td><td>${esc(r.nilai)}</td></tr>`).join("")}</table></div>`;
}

const tabelPrasyarat = (daftar) => `<div class="gulir"><table><tr><th>Prasyarat</th><th>Nilai</th><th>Status</th><th>Aturan</th></tr>${daftar.map((p) => `
  <tr><td>${esc(p.prasyarat)} · ${esc(p.nama)}</td>
  <td>${p.nilai ? esc(p.nilai) : `<span class="kosong">${p.riwayat ? "belum diambil" : "belum tercatat"}</span>`}</td>
  <td>${esc(p.status.replace(/_/g, " "))}</td><td>${esc(p.aturan.join(", ") || "-")}</td></tr>`).join("")}</table></div>`;

function kartuHasil(judul, r) {
  const h = r.hasil;
  let angka = "";
  if (h.maks_sks != null) angka = `${h.maks_sks} sks`;
  if (h.cq === "CQ4" && h.kekurangan_sks != null) angka = `${h.sks_minimal_c} / 100 sks`;
  if (h.cq === "CQ3" && h.proyeksi_sisa_kuota_umum != null) angka = `Sisa cuti umum: ${h.proyeksi_sisa_kuota_umum} semester`;
  // Pada CQ5 "memenuhi" berarti dasar berhenti studi terpenuhi, jadi warnanya dibalik.
  const warna = h.cq === "CQ5" ? { memenuhi: "tidak_memenuhi", tidak_memenuhi: "memenuhi" }[r.status] || r.status : r.status;
  const catatan = r.catatan || (h.persetujuan_dosen_wali ? "Pengambilan tetap memerlukan persetujuan dosen wali (Pasal 51 ayat (2))." : "");
  return `<section class="card hasil">
    <h2>${esc(judul)}</h2>
    <span class="badge st-${esc(warna)}">${esc(r.label_status)}</span>
    ${angka ? `<p class="angka">${esc(angka)}</p>` : ""}
    <p class="penjelasan">${esc(labelData(r.penjelasan))}</p>
    ${r.data_kurang.length ? `<div class="kurang"><b>Data yang masih kurang</b><ul class="list">${r.data_kurang.map((d) => `<li>${esc(labelData(d))}</li>`).join("")}</ul>
      ${sendiri() ? '<a href="#data">Lengkapi data saya</a>' : ""}</div>` : ""}
    <h3>Aturan yang terpicu</h3>
    <div class="chips">${r.aturan.length ? r.aturan.map((a) => `<span class="chip">${esc(a)}</span>`).join("") : '<span class="kosong">tidak ada aturan yang terpicu</span>'}</div>
    <h3>Dasar hukum</h3>
    ${r.pasal.length ? `<ul class="list">${r.pasal.map((p) => `<li>${esc(p)} Peraturan Rektor ITS No. 33 Tahun 2025</li>`).join("")}</ul>` : '<p class="kosong">-</p>'}
    ${catatan ? `<p class="catatan">${esc(catatan)}</p>` : ""}
  </section>`;
}

// ---------- Beranda ----------
function beranda() {
  const p = state.profil;
  const fitur = [
    ["#mata-kuliah", "Mata Kuliah", "Lihat mata kuliah yang dapat diambil menurut prasyarat.", "Pasal 70"],
    ["#semester", "Semester", "Periksa batas maksimum sks semester berikutnya.", "Pasal 51"],
    ["#cuti", "Pengajuan Cuti", "Periksa kelayakan cuti dan sisa jatahnya.", "Pasal 74"],
    ["#evaluasi", "Evaluasi Akademik", "Periksa kelulusan evaluasi dan konsekuensinya.", "Pasal 69 dan 75"],
  ];
  return `<section class="hero">
      <h2>Layanan Pemeriksaan Akademik<br><span>Program Sarjana ITS</span></h2>
      <p class="hero-sub">Peraturan Rektor ITS No. 33 Tahun 2025</p>
      <div class="ringkas">
        <div><small>Mahasiswa</small><b>${esc(p.id)}</b></div>
        <div><small>Semester berikutnya</small><b>${kosong(p.semester_tujuan)}</b></div>
        <div><small>IPS sebelumnya</small><b>${kosong(p.ips_sebelumnya)}</b></div>
        <div><small>Mata kuliah bernilai</small><b>${p.riwayat.length}</b></div>
      </div>
    </section>
    <div class="fitur">${fitur.map(([href, judul, teks, pasal]) => `
      <a class="card" href="${href}"><h2>${judul}</h2><p>${teks}</p><small>${pasal}</small></a>`).join("")}</div>`;
}

// ---------- Dashboard Mata Kuliah ----------
function mataKuliah() {
  return `<section class="card">
      <h2>Saran Mata Kuliah</h2>
      <p class="muted">Memeriksa prasyarat setiap mata kuliah yang belum lulus, lalu menampilkan yang dapat diambil
        untuk semester ${kosong(state.profil.semester_tujuan)}.</p>
      <button class="btn" id="tombol-saran">Saran Mata Kuliah</button>
    </section>
    <div id="hasil-saran" hidden></div>
    <section class="card"><h2>Riwayat nilai</h2>${tabelRiwayat(state.profil)}</section>`;
}

function pasangMataKuliah() {
  $("tombol-saran").addEventListener("click", (e) => jalankan(e.target, $("hasil-saran"), async () => {
    state.saran = await api("/saran-mata-kuliah", sendiri() ? { data: bacaSendiri() } : { mahasiswa: state.aktif });
    state.pilihan.clear();
    return `<section class="card">
      <h2>Hasil saran</h2>
      <div class="saring">
        <input type="search" id="cari-mk" placeholder="Cari kode atau nama" aria-label="Cari mata kuliah">
        <select id="status-mk" aria-label="Saring status">
          <option value="memenuhi">Dapat diambil</option>
          <option value="tidak_memenuhi">Prasyarat belum terpenuhi</option>
          <option value="data_belum_tersedia">Data belum tersedia</option>
        </select>
        <label><input type="checkbox" id="sesuai-mk" checked> Sesuai semester kurikulum</label>
      </div>
      <div id="total-sks" class="total" aria-live="polite"></div>
      <div id="daftar-mk"></div>
      <p class="catatan">Yang diperiksa hanya prasyarat dan batas sks. Jadwal, kuota kelas, dan persetujuan dosen wali tetap perlu dicek.</p>
    </section>`;
  }).then(() => {
    if (!$("daftar-mk")) return;
    ["cari-mk", "status-mk", "sesuai-mk"].forEach((id) => $(id).addEventListener("input", daftarSaran));
    $("daftar-mk").addEventListener("change", (ev) => {
      const kode = ev.target.dataset.pilih;
      if (!kode) return;
      state.pilihan[ev.target.checked ? "add" : "delete"](kode);
      totalSks();
    });
    daftarSaran();
    totalSks();
  }));
}

function daftarSaran() {
  const cari = $("cari-mk").value.trim().toLowerCase();
  const status = $("status-mk").value;
  const daftar = state.saran.mata_kuliah.filter((m) => m.status === status
    && (!$("sesuai-mk").checked || m.sesuai_semester)
    && `${m.mata_kuliah} ${m.nama_mata_kuliah}`.toLowerCase().includes(cari));
  $("daftar-mk").innerHTML = daftar.length ? daftar.map((m) => `
    <div class="mk">
      ${status === "memenuhi" ? `<input type="checkbox" data-pilih="${esc(m.mata_kuliah)}" aria-label="Pilih ${esc(m.nama_mata_kuliah)}" ${state.pilihan.has(m.mata_kuliah) ? "checked" : ""}>` : ""}
      <div class="mk-isi">
        <b>${esc(m.nama_mata_kuliah)}</b>${m.mengulang ? ' <span class="badge kecil st-data_belum_tersedia">Mengulang</span>' : ""}
        <small>${esc(m.mata_kuliah)} · ${esc(m.sks)} sks · semester ${esc(m.semester_kurikulum)}</small>
        ${m.prasyarat?.length ? `<details><summary>Lihat alasan</summary>${tabelPrasyarat(m.prasyarat)}<small>${esc(m.pasal_rujukan)}</small></details>`
      : `<small>${m.data_kurang.length ? "Prasyarat belum terverifikasi di handbook" : "Tanpa prasyarat"}</small>`}
      </div>
      <span class="badge st-${esc(m.status)}">${esc(m.label_status)}</span>
    </div>`).join("") : '<p class="kosong">Tidak ada mata kuliah pada saringan ini.</p>';
}

function totalSks() {
  const b = state.saran.beban;
  const total = state.saran.mata_kuliah.filter((m) => state.pilihan.has(m.mata_kuliah)).reduce((n, m) => n + m.sks, 0);
  const lebih = b.maks_sks != null && total > b.maks_sks;
  $("total-sks").classList.toggle("lebih", lebih);
  $("total-sks").innerHTML = `<b>${total}${b.maks_sks != null ? ` / ${b.maks_sks}` : ""} sks</b> `
    + (b.maks_sks == null ? `Batas sks belum dapat ditentukan (kurang: ${esc(b.data_kurang.join(", "))}).`
      : lebih ? `Pilihan melebihi batas ${b.maks_sks} sks (${esc(b.pasal.join(", "))}).`
        : `Centang mata kuliah untuk menyusun rencana studi. Batas menurut ${esc(b.pasal.join(", "))}.`);
}

// ---------- Dashboard Semester ----------
function semester() {
  const p = state.profil;
  return `<section class="card">
      <h2>Batas sks semester berikutnya</h2>
      ${barisKv([["Semester yang ditempuh", kosong(p.semester_tujuan)], ["IPS semester sebelumnya", kosong(p.ips_sebelumnya)]])}
      <button class="btn" data-periksa="CQ1" data-judul="Batas maksimum sks" data-hasil="hasil-semester">Periksa Batas SKS</button>
    </section>
    <div id="hasil-semester" hidden></div>
    <section class="card"><h2>Riwayat nilai</h2>${tabelRiwayat(p)}</section>`;
}

// ---------- Dashboard Cuti ----------
function cuti() {
  const daftar = state.profil.cuti;
  if (!daftar.length) return `<section class="card"><h2>Pengajuan cuti</h2><p>Belum ada pengajuan cuti.</p>
    ${sendiri() ? '<a class="btn" href="#data">Isi pengajuan cuti</a>' : ""}</section>`;
  return daftar.map((c, i) => `<section class="card">
      <h2>${esc(c.id)}</h2>
      ${barisKv([
    ["Alasan", kosong(ALASAN[c.alasan])], ["Durasi (semester)", kosong(c.durasi)],
    ["Cuti umum terpakai", kosong(c.cuti_umum_terpakai)], ["Semester sudah diikuti", kosong(c.semester_awal_diikuti)],
    ["Sebelum tenggat", yaTidak(c.tepat_tenggat)], ["Dokumen lengkap", yaTidak(c.dokumen_ok)],
    ["Diketahui pihak terkait", yaTidak(c.pihak_mengetahui)], ["Dalam masa studi", yaTidak(c.periode_studi_ok)],
    ...(c.alasan === "umum" ? [] : [["Periode alasan khusus sesuai", yaTidak(c.periode_khusus_ok)]]),
  ])}
      <button class="btn" data-periksa="CQ3" data-konteks="${esc(c.id)}" data-judul="Kelayakan pengajuan cuti" data-hasil="hasil-cuti-${i}">Periksa Kelayakan Cuti</button>
    </section><div id="hasil-cuti-${i}" hidden></div>`).join("");
}

// ---------- Dashboard Evaluasi ----------
function evaluasi() {
  const ev = state.profil.evaluasi;
  return `<section class="card">
      <h2>Evaluasi pertama Tahap Sarjana</h2>
      <p class="muted">Dilakukan pada akhir semester X dengan syarat 100 sks bernilai minimal C.</p>
      ${barisKv([["Rekap sampai semester", kosong(ev?.semester_evaluasi)], ["Rekap lengkap", yaTidak(ev?.transkrip_lengkap)],
    ["Sks bernilai minimal C", kosong(ev?.sks_minimal_c)]])}
      <button class="btn" id="tombol-evaluasi">Periksa Evaluasi Akademik</button>
    </section>
    <div id="hasil-evaluasi" class="dua" hidden></div>`;
}

// ---------- Halaman Data Mahasiswa ----------
const YA_TIDAK = [["", "Belum diketahui"], ["1", "Ya"], ["0", "Tidak"]];
const opsi = (daftar, pilih) => daftar.map(([v, t]) => `<option value="${esc(v)}" ${v === String(pilih ?? "") ? "selected" : ""}>${esc(t)}</option>`).join("");

// Satu sumber untuk label isian formulir dan nama data yang kurang.
const LABEL = {
  alasan: "Alasan cuti", durasi: "Durasi cuti (semester)", cuti_umum_terpakai: "Cuti umum yang sudah terpakai (semester)",
  semester_awal_diikuti: "Jumlah semester yang sudah diikuti", tepat_tenggat: "Diajukan sebelum tenggat?",
  dokumen_ok: "Dokumen pengajuan lengkap?", pihak_mengetahui: "Diketahui pihak yang disyaratkan?",
  periode_studi_ok: "Masih dalam batas masa studi?", periode_khusus_ok: "Periode alasan khusus sesuai ketentuan?",
};
const labelData = (teks) => Object.entries(LABEL).filter(([k]) => k.includes("_")).reduce((t, [k, v]) => t.replaceAll(k, v.replace("?", "")), LABEL[teks] || teks);

function formulir() {
  const d = bacaSendiri();
  const pilihan = (k, daftar, label = LABEL[k]) => `<div><label class="field" for="f-${k}">${label}</label>
    <select id="f-${k}" name="${k}">${opsi(daftar, d[k])}</select></div>`;
  const angka = (k, min, max, label = LABEL[k], wajib = false) => `<div><label class="field" for="f-${k}">${label}</label>
    <input type="number" id="f-${k}" name="${k}" min="${min}" max="${max}" value="${esc(d[k])}" ${wajib ? "required" : 'placeholder="Kosongkan jika belum tahu"'}></div>`;
  const nilai = [["", "Belum diisi"], ...NILAI.map((n) => [n, `Nilai ${n}`]), ["belum_diambil", "Belum diambil"]];
  const perSemester = Object.groupBy ? Object.groupBy(state.mataKuliah, (m) => m.semester)
    : state.mataKuliah.reduce((o, m) => { (o[m.semester] ||= []).push(m); return o; }, {});
  return `<form id="form-data" class="card">
      <h2>Data saya sendiri</h2>
      <p class="muted">Isi sekali, lalu dipakai di semua dashboard. Data disimpan di tab peramban ini saja dan hilang saat tab ditutup.
        Isian yang dikosongkan dianggap belum tersedia, bukan gagal.</p>
      <fieldset><legend>Akademik</legend><div class="isian">
        ${angka("semester_tujuan", 1, 14, "Semester yang akan ditempuh (wajib)", true)}
        <div><label class="field" for="f-ips">IPS semester sebelumnya</label>
          <input type="text" id="f-ips" name="ips_sebelumnya" inputmode="decimal" pattern="[0-3]([.,][0-9]{1,2})?|4([.,]0{1,2})?"
            title="Angka 0 sampai 4, maksimal dua desimal, mis. 3,25" placeholder="mis. 3,25" value="${esc(d.ips_sebelumnya)}"></div>
      </div></fieldset>
      <fieldset><legend>Riwayat nilai</legend>
        <p class="muted">Dipakai untuk memeriksa prasyarat. Buka tiap semester kurikulum dan isi nilai terakhir.</p>
        <label class="cek"><input type="checkbox" name="riwayat_lengkap" value="1" ${d.riwayat_lengkap === "1" ? "checked" : ""}>
          Riwayat sudah lengkap: mata kuliah yang tidak diisi memang belum pernah saya ambil</label>
        ${Object.entries(perSemester).map(([s, daftar]) => `<details class="smt"><summary>Semester ${esc(s)} (${daftar.length} mata kuliah)</summary>
          <div class="isian">${daftar.map((m) => `<div><label class="field" for="n-${esc(m.kode)}">${esc(m.nama)} · ${esc(m.kode)}</label>
            <select id="n-${esc(m.kode)}" data-nilai="${esc(m.kode)}">${opsi(nilai, d.riwayat[m.kode])}</select></div>`).join("")}</div></details>`).join("")}
      </fieldset>
      <fieldset><legend>Pengajuan cuti</legend><div class="isian">
        ${pilihan("alasan", [["", "Belum diisi"], ...Object.entries(ALASAN)])}
        ${angka("durasi", 1, 14)}${angka("cuti_umum_terpakai", 0, 4)}${angka("semester_awal_diikuti", 0, 14)}
        ${["tepat_tenggat", "dokumen_ok", "pihak_mengetahui", "periode_studi_ok", "periode_khusus_ok"].map((k) => pilihan(k, YA_TIDAK)).join("")}
      </div></fieldset>
      <fieldset><legend>Rekap evaluasi Tahap Sarjana</legend><div class="isian">
        ${angka("semester_evaluasi", 1, 13, "Rekap nilai sampai akhir semester ke-")}
        ${pilihan("transkrip_lengkap", YA_TIDAK, "Rekap nilai sudah lengkap?")}
        ${angka("sks_minimal_c", 0, 200, "Total sks bernilai minimal C")}
      </div></fieldset>
      <div class="aksi"><button class="btn" type="submit">Simpan dan Pakai Data Ini</button>
        <button class="btn garis" type="button" id="hapus-data">Kosongkan</button></div>
    </form>`;
}

function dataMahasiswa() {
  if (sendiri()) return formulir();
  const p = state.profil;
  return `<section class="card">
      <h2>Profil ${esc(p.id)}</h2>
      ${barisKv([["Semester berikutnya", kosong(p.semester_tujuan)], ["IPS sebelumnya", kosong(p.ips_sebelumnya)],
    ["Pengajuan cuti", p.cuti.length || kosong("", "tidak ada")], ["Sks bernilai minimal C", kosong(p.evaluasi?.sks_minimal_c)]])}
      <p class="muted">Ini profil sintetis. Untuk memeriksa data Anda, isi formulir data sendiri.</p>
      <button class="btn" id="isi-sendiri">Isi Data Sendiri</button>
    </section>
    <section class="card"><h2>Riwayat nilai</h2>${tabelRiwayat(p)}</section>`;
}

function pasangData() {
  $("isi-sendiri")?.addEventListener("click", () => gantiProfil(SENDIRI));
  const form = $("form-data");
  if (!form) return;
  // Isian tidak valid di dalam <details> tertutup tidak dapat difokus peramban, jadi hanya select yang ada di sana.
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const data = { ...Object.fromEntries(new FormData(form)), riwayat: {} };
    form.querySelectorAll("[data-nilai]").forEach((el) => { if (el.value) data.riwayat[el.dataset.nilai] = el.value; });
    if (data.semester_evaluasi && Number(data.semester_evaluasi) >= Number(data.semester_tujuan)) {
      tampilkanError("Rekap evaluasi harus dari semester sebelum semester yang akan ditempuh.");
      $("error").scrollIntoView({ block: "center" });
      return;
    }
    sessionStorage.setItem(KUNCI, JSON.stringify(data));
    gantiProfil(SENDIRI);
    location.hash = "#beranda";
  });
  $("hapus-data").addEventListener("click", () => { sessionStorage.removeItem(KUNCI); gantiProfil(SENDIRI); });
}

// ---------- Tentang & validasi ----------
function tentang() {
  const i = state.info;
  const s = i.statistik;
  return `<section class="card">
    <h2>Tentang ${esc(i.nama)}</h2>
    <p>${esc(i.deskripsi)}</p>
    <h3>Sumber pengetahuan</h3>
    <ul class="list">${i.sumber.map((x) => `<li><a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.judul)}</a></li>`).join("")}</ul>
    <h3>Pasal yang dimodelkan</h3>
    <div class="chips">${i.pasal.map((p) => `<span class="chip">${esc(p)}</span>`).join("")}</div>
    <h3>Isi basis pengetahuan</h3>
    <div class="metrik">
      <div><b>${s.individu_dasar.MataKuliah}</b>mata kuliah</div>
      <div><b>${s.individu_dasar.Mahasiswa}</b>mahasiswa sintetis</div>
      <div><b>${s.individu_dasar.Pengambilan}</b>rekaman nilai</div>
      <div><b>${s.aturan_swrl}</b>aturan SWRL</div>
    </div>
    <h3>Batasan sistem</h3>
    <ul class="list">${i.batasan.map((b) => `<li>${esc(b)}</li>`).join("")}</ul></section>
    <section class="card"><h2>Hasil validasi test case</h2><div id="validasi-isi"><p class="muted">Memuat…</p></div></section>`;
}

async function pasangTentang() {
  const wadah = $("validasi-isi");
  try {
    const v = await api("/validasi");
    const pct = (x) => `${Math.round(x * 100)}%`;
    const tanda = (b) => `<td class="${b ? "ya" : "tidak"}">${b ? "✓" : "✗"}</td>`;
    wadah.innerHTML = `
      <div class="metrik">
        <div><b>${v.jumlah_kasus}</b>test case</div>
        <div><b>${pct(v.akurasi_keputusan)}</b>akurasi keputusan</div>
        <div><b>${pct(v.ketepatan_penjelasan)}</b>ketepatan penjelasan</div>
        <div><b>${v.konsistensi.uji_kontradiksi.terdeteksi ? "Terdeteksi" : "Tidak"}</b>uji data kontradiktif</div>
      </div>
      <p class="muted">Ground truth adalah draf dan harus diperiksa ulang oleh dua anggota tim.</p>
      <div class="gulir"><table><tr><th>ID</th><th>Kategori</th><th>CQ</th><th>Masukan</th><th>Harapan</th><th>Hasil</th><th>Keputusan</th><th>Penjelasan</th></tr>
      ${v.kasus.map((c) => `<tr><td>${esc(c.id)}</td><td>${esc(c.kategori.replace(/_/g, " "))}</td><td>${esc(c.cq)}</td>
        <td>${esc(c.mahasiswa)} ${esc(c.konteks)}</td><td>${esc(c.harapan)}</td><td>${esc(c.hasil)}</td>
        ${tanda(c.keputusan_benar)}${tanda(c.penjelasan_benar)}</tr>`).join("")}
      </table></div>`;
  } catch (e) { wadah.innerHTML = `<p class="tidak">${esc(e.message)}</p>`; }
}

// ---------- Navigasi ----------
const HALAMAN = {
  beranda: ["Beranda", beranda], data: ["Data Mahasiswa", dataMahasiswa, pasangData],
  "mata-kuliah": ["Mata Kuliah", mataKuliah, pasangMataKuliah], semester: ["Semester", semester],
  cuti: ["Pengajuan Cuti", cuti], evaluasi: ["Evaluasi Akademik", evaluasi, pasangEvaluasi],
  tentang: ["Tentang & Validasi", tentang, pasangTentang],
};

function pasangEvaluasi() {
  $("tombol-evaluasi").addEventListener("click", (e) => jalankan(e.target, $("hasil-evaluasi"), async () => {
    const [lulus, dampak] = await Promise.all([periksa("CQ4"), periksa("CQ5")]);
    return kartuHasil("Kelulusan evaluasi", lulus) + kartuHasil("Konsekuensi akademik", dampak);
  }));
}

function tampilkan() {
  if (!state.profil) return;
  const kunci = location.hash.slice(1) in HALAMAN ? location.hash.slice(1) : "beranda";
  const [judul, isiHalaman, pasang] = HALAMAN[kunci];
  const perluSemester = sendiri() && !isi(state.profil.semester_tujuan) && !["data", "tentang"].includes(kunci);
  tampilkanError("");
  $("judul").textContent = judul;
  document.title = `${judul} · ITS-RegAssist`;
  document.querySelectorAll(".tabs a").forEach((a) => {
    const aktif = a.hash === `#${kunci}`;
    a.classList.toggle("active", aktif);
    if (aktif) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  });
  if (perluSemester) {
    $("halaman").innerHTML = `<section class="card"><h2>Data Anda belum diisi</h2>
      <p>Isi data mahasiswa sekali, lalu semua dashboard dapat dipakai.</p><a class="btn" href="#data">Isi Data Sendiri</a></section>`;
    return;
  }
  $("halaman").innerHTML = isiHalaman();
  pasang?.();
  document.querySelectorAll("[data-periksa]").forEach((b) => b.addEventListener("click", () => jalankan(b, $(b.dataset.hasil),
    async () => kartuHasil(b.dataset.judul, await periksa(b.dataset.periksa, b.dataset.konteks)))));
}
window.addEventListener("hashchange", () => { tampilkan(); window.scrollTo(0, 0); });

// ---------- Mulai ----------
async function init() {
  try {
    [state.info, state.mahasiswa, state.mataKuliah] = await Promise.all([api("/info"), api("/mahasiswa"), api("/mata-kuliah")]);
    state.nama = Object.fromEntries(state.mataKuliah.map((m) => [m.kode, m.nama]));
    $("advisory").textContent = state.info.advisory;
    $("pilih-mahasiswa").innerHTML = `<option value="${SENDIRI}">Data saya sendiri</option>
      <optgroup label="Profil sintetis">${state.mahasiswa.map((m) =>
    `<option value="${esc(m.id)}">${esc(m.id)} · semester ${esc(m.semester_tujuan)}</option>`).join("")}</optgroup>`;
    $("pilih-mahasiswa").addEventListener("change", (e) => gantiProfil(e.target.value));
    await gantiProfil(sessionStorage.getItem(KUNCI) ? SENDIRI : state.mahasiswa[0].id);
  } catch (e) {
    $("halaman").innerHTML = "";
    tampilkanError(`Tidak dapat terhubung ke backend di ${API}. Pastikan backend sudah berjalan. (${e.message})`);
  }
}
init();
