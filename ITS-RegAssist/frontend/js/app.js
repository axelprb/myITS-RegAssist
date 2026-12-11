// Frontend ITS-RegAssist: hanya memanggil backend API, tanpa logika aturan di sini.
const API = window.REGASSIST_API;
const $ = (id) => document.getElementById(id);
const state = { info: null, mataKuliah: [], profil: null };

const esc = (v) => String(v ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const kosong = (v, teks = "belum tersedia") => (v === null || v === undefined || v === "" ? `<span class="kosong">${teks}</span>` : esc(v));

async function api(path, body) {
  const res = await fetch(API + path, body ? {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  } : undefined);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Permintaan gagal (${res.status})`);
  return data;
}

function tampilkanError(msg) {
  $("error").hidden = !msg;
  $("error").textContent = msg || "";
}

// ---------- Navigasi ----------
function route() {
  const view = location.hash === "#tentang" ? "tentang" : "periksa";
  document.querySelectorAll(".view").forEach((el) => { el.hidden = el.id !== `view-${view}`; });
  document.querySelectorAll(".tabs a").forEach((a) => a.classList.toggle("active", a.dataset.view === view));
  if (view === "tentang") muatValidasi();
}
window.addEventListener("hashchange", route);

// ---------- Profil mahasiswa ----------
async function muatProfil(id) {
  try {
    state.profil = await api(`/mahasiswa/${id}`);
    const p = state.profil;
    const riwayat = p.riwayat.length
      ? `<table><tr><th>Kode</th><th>Mata kuliah</th><th>Smt</th><th>Nilai</th></tr>${p.riwayat.map((r) => `
          <tr><td>${esc(r.kode)}</td><td>${esc(r.nama)}</td><td>${kosong(r.semester, "-")}</td>
          <td>${r.status === "belum_diambil" ? '<span class="kosong">belum diambil</span>' : esc(r.nilai)}</td></tr>`).join("")}</table>`
      : '<p class="kosong">Belum ada riwayat nilai.</p>';
    const cuti = p.cuti.length
      ? `<table><tr><th>ID</th><th>Alasan</th><th>Durasi</th><th>Cuti umum terpakai</th></tr>${p.cuti.map((c) => `
          <tr><td>${esc(c.id)}</td><td>${kosong(c.alasan)}</td><td>${kosong(c.durasi)}</td><td>${kosong(c.cuti_umum_terpakai)}</td></tr>`).join("")}</table>`
      : '<p class="kosong">Tidak ada pengajuan cuti.</p>';
    const ev = p.evaluasi;
    const evaluasi = ev
      ? `<dl class="kv"><dt>Semester evaluasi</dt><dd>${esc(ev.semester_evaluasi)}</dd>
         <dt>Rekap lengkap</dt><dd>${ev.transkrip_lengkap === 1 ? "Ya" : '<span class="kosong">Tidak</span>'}</dd>
         <dt>Sks nilai ≥ C</dt><dd>${kosong(ev.sks_minimal_c)}</dd></dl>`
      : '<p class="kosong">Belum ada rekap evaluasi.</p>';
    $("profil").innerHTML = `
      <dl class="kv"><dt>Semester tujuan</dt><dd>${esc(p.semester_tujuan)}</dd>
      <dt>IPS sebelumnya</dt><dd>${kosong(p.ips_sebelumnya)}</dd></dl>
      <h3>Riwayat nilai</h3>${riwayat}
      <h3>Pengajuan cuti</h3>${cuti}
      <h3>Rekap evaluasi Tahap Sarjana</h3>${evaluasi}`;
    tampilkanKonteks();
  } catch (e) { tampilkanError(e.message); }
}

// ---------- Pilihan CQ dan konteks ----------
const cqTerpilih = () => document.querySelector('input[name="cq"]:checked')?.value;

function pilihanMataKuliah() {
  return `<label class="field" for="konteks-mk">Mata kuliah tujuan</label>
    <select id="konteks-mk">${state.mataKuliah.map((m) => `
      <option value="${esc(m.kode)}" ${m.kode === "EF234405" ? "selected" : ""}>${esc(m.kode)} · ${esc(m.nama)}${m.prasyarat_terverifikasi ? "" : " (prasyarat belum diverifikasi)"}</option>`).join("")}
    </select>`;
}

function pilihanCuti() {
  const list = state.profil?.cuti || [];
  if (!list.length) return '<p class="kosong">Mahasiswa ini tidak memiliki pengajuan cuti.</p>';
  return `<label class="field" for="konteks-cuti">Pengajuan cuti</label>
    <select id="konteks-cuti">${list.map((c) => `<option value="${esc(c.id)}">${esc(c.id)} · ${esc(c.alasan || "alasan belum diisi")}</option>`).join("")}</select>`;
}

// ---------- Formulir data sendiri (hanya mengumpulkan isian; keputusan tetap di backend) ----------
const kustom = () => document.querySelector('input[name="mode"]:checked').value === "kustom";
const YA_TIDAK = [["", "Belum diketahui"], ["1", "Ya"], ["0", "Tidak"]];
const pilihan = (key, label, opsi) => `<label class="field" for="k-${key}">${esc(label)}</label>
  <select id="k-${key}" data-k="${key}">${opsi.map(([v, t]) => `<option value="${esc(v)}">${esc(t)}</option>`).join("")}</select>`;
const angka = (key, label, min, max) => `<label class="field" for="k-${key}">${esc(label)}</label>
  <input type="number" id="k-${key}" data-k="${key}" min="${min}" ${max != null ? `max="${max}"` : ""} placeholder="Kosongkan jika belum tersedia">`;

function formKustom(cq) {
  if (cq === "CQ1") return `<label class="field" for="k-ips">IPS semester sebelumnya</label>
    <input type="text" id="k-ips" data-k="ips_sebelumnya" inputmode="decimal" placeholder="mis. 3,25 · kosongkan jika belum ada">`;
  if (cq === "CQ2") return `<label class="field" for="k-mk">Mata kuliah tujuan</label>
    <select id="k-mk" data-k="mata_kuliah">${state.mataKuliah.filter((m) => m.prasyarat_terverifikasi).map((m) => `
      <option value="${esc(m.kode)}">${esc(m.kode)} · ${esc(m.nama)}</option>`).join("")}</select>
    <div id="k-prasyarat"></div>`;
  if (cq === "CQ3") return pilihan("alasan", "Alasan cuti", [["", "Belum diketahui"], ["umum", "Umum"], ["hamil", "Hamil"],
      ["pengobatan_menghalangi_kuliah", "Pengobatan yang menghalangi kuliah"]])
    + angka("durasi", "Durasi cuti (semester)", 1)
    + angka("cuti_umum_terpakai", "Cuti umum yang sudah terpakai (semester)", 0, 4)
    + angka("semester_awal_diikuti", "Jumlah semester yang sudah diikuti", 0, 14)
    + pilihan("tepat_tenggat", "Diajukan sebelum tenggat?", YA_TIDAK)
    + pilihan("dokumen_ok", "Dokumen pengajuan lengkap?", YA_TIDAK)
    + pilihan("pihak_mengetahui", "Diketahui pihak yang disyaratkan?", YA_TIDAK)
    + pilihan("periode_studi_ok", "Masih dalam batas masa studi?", YA_TIDAK)
    + pilihan("periode_khusus_ok", "Periode cuti alasan khusus sesuai ketentuan?", YA_TIDAK);
  if (cq === "CQ4" || cq === "CQ5") return angka("semester_evaluasi", "Rekap nilai sampai akhir semester ke-", 1, 14)
    + pilihan("transkrip_lengkap", "Rekap nilai sudah lengkap?", YA_TIDAK)
    + angka("sks_minimal_c", "Total sks bernilai minimal C", 0);
  return "";
}

function tampilkanPrasyarat() {
  const mk = state.mataKuliah.find((m) => m.kode === $("k-mk")?.value);
  if (!mk) return;
  const nama = Object.fromEntries(state.mataKuliah.map((m) => [m.kode, m.nama]));
  const opsi = [["", "Belum tersedia"], ...["A", "AB", "B", "BC", "C", "D", "E"].map((n) => [n, `Nilai ${n}`]), ["belum_diambil", "Belum diambil"]];
  $("k-prasyarat").innerHTML = mk.prasyarat.length
    ? mk.prasyarat.map((p) => `<label class="field" for="k-pr-${esc(p)}">Prasyarat ${esc(p)} · ${esc(nama[p])}</label>
        <select id="k-pr-${esc(p)}" data-pr="${esc(p)}">${opsi.map(([v, t]) => `<option value="${v}">${t}</option>`).join("")}</select>`).join("")
    : '<p class="kosong">Mata kuliah ini tidak memiliki prasyarat.</p>';
}

function dataKustom() {
  const data = { semester_tujuan: $("k-semester").value, prasyarat: {} };
  $("konteks").querySelectorAll("[data-k]").forEach((el) => { data[el.dataset.k] = el.value; });
  $("konteks").querySelectorAll("[data-pr]").forEach((el) => { data.prasyarat[el.dataset.pr] = el.value; });
  return data;
}

function gantiMode() {
  $("panel-sintetis").hidden = kustom();
  $("panel-kustom").hidden = !kustom();
  tampilkanKonteks();
}

function tampilkanKonteks() {
  const cq = cqTerpilih();
  const asal = cq === "CQ6" ? ($("konteks-asal")?.value || "CQ2") : cq;
  let html = "";
  if (cq === "CQ6") {
    html = `<label class="field" for="konteks-asal">Periksa kelengkapan data untuk</label>
      <select id="konteks-asal">${state.info.cq.filter((c) => c.id !== "CQ6").map((c) => `
        <option value="${c.id}" ${c.id === asal ? "selected" : ""}>${c.id} · ${esc(c.judul)}</option>`).join("")}</select>`;
  }
  if (kustom()) html += formKustom(asal);
  else if (asal === "CQ2") html += pilihanMataKuliah();
  else if (asal === "CQ3") html += pilihanCuti();
  $("konteks").innerHTML = html;
  $("konteks-asal")?.addEventListener("change", tampilkanKonteks);
  $("k-mk")?.addEventListener("change", tampilkanPrasyarat);
  tampilkanPrasyarat();
}

// ---------- Pemeriksaan ----------
async function periksa() {
  const cq = cqTerpilih();
  const asal = cq === "CQ6" ? $("konteks-asal").value : cq;
  let path = "/periksa";
  let body;
  if (kustom()) {
    path = "/periksa-kustom";
    body = { cq, data: dataKustom() };
  } else {
    body = { cq, mahasiswa: $("pilih-mahasiswa").value };
    if (asal === "CQ2") body.konteks = $("konteks-mk")?.value;
    if (asal === "CQ3") body.konteks = $("konteks-cuti")?.value;
  }
  if (cq === "CQ6") body.asal = asal;
  tampilkanError("");
  $("tombol-periksa").disabled = true;
  try {
    tampilkanHasil(await api(path, body));
  } catch (e) {
    tampilkanError(e.message);
  } finally {
    $("tombol-periksa").disabled = false;
  }
}

function tampilkanHasil(r) {
  const h = r.hasil;
  let angka = "";
  if (h.maks_sks != null) angka = `<p class="angka">${h.maks_sks} sks</p>`;
  if (h.cq === "CQ4" && h.kekurangan_sks != null) angka = `<p class="angka">${h.sks_minimal_c} / 100 sks</p>`;
  if (h.cq === "CQ3" && h.proyeksi_sisa_kuota_umum != null) angka = `<p class="angka">Sisa cuti umum: ${h.proyeksi_sisa_kuota_umum} semester</p>`;

  let rinci = "";
  if (h.prasyarat?.length) {
    rinci = `<h3>Fakta prasyarat</h3><table><tr><th>Prasyarat</th><th>Nilai</th><th>Status</th><th>Aturan</th></tr>${h.prasyarat.map((p) => `
      <tr><td>${esc(p.prasyarat)} · ${esc(p.nama)}</td>
      <td>${p.nilai ? esc(p.nilai) : p.riwayat ? '<span class="kosong">belum diambil</span>' : '<span class="kosong">belum tercatat</span>'}</td>
      <td><span class="badge st-${esc(p.status)}">${esc(p.status.replace(/_/g, " "))}</span></td>
      <td>${esc(p.aturan.join(", ") || "-")}</td></tr>`).join("")}</table>`;
  }
  if (h.evaluasi_dasar) {
    const e = h.evaluasi_dasar;
    rinci = `<h3>Rantai penalaran</h3><ol class="list">
      <li>Evaluasi Pasal 69: <b>${esc((e.status || "").replace(/_/g, " "))}</b> ${e.aturan?.length ? `(${esc(e.aturan.join(", "))})` : ""}</li>
      <li>Dasar berhenti studi Pasal 75: <b>${esc(r.label_status)}</b> ${h.aturan?.length ? `(${esc(h.aturan.join(", "))})` : ""}</li></ol>`;
  }
  const kurang = r.data_kurang.length ? `<h3>Data yang belum tersedia</h3><ul class="list">${r.data_kurang.map((d) => `<li>${esc(d)}</li>`).join("")}</ul>` : "";
  const catatan = r.catatan || (h.persetujuan_dosen_wali ? "Pengambilan tetap memerlukan persetujuan dosen wali (Pasal 51 ayat (2))." : "");

  $("hasil-isi").innerHTML = `
    <span class="badge st-${esc(r.status)}">${esc(r.label_status)}</span>
    ${angka}
    <p class="penjelasan">${esc(r.penjelasan)}</p>
    ${rinci}
    ${kurang}
    <h3>Aturan yang terpicu</h3>
    <div class="chips">${r.aturan.length ? r.aturan.map((a) => `<span class="chip">${esc(a)}</span>`).join("") : '<span class="kosong">tidak ada aturan yang terpicu</span>'}</div>
    <h3>Dasar hukum</h3>
    ${r.pasal.length ? `<ul class="list">${r.pasal.map((p) => `<li>${esc(p)} Peraturan Rektor ITS No. 33 Tahun 2025</li>`).join("")}</ul>` : '<p class="kosong">-</p>'}
    ${catatan ? `<p class="catatan">${esc(catatan)}</p>` : ""}
    <details><summary>Lihat data mentah (JSON)</summary><pre>${esc(JSON.stringify(h, null, 2))}</pre></details>`;
  $("hasil").hidden = false;
  $("hasil").scrollIntoView({ behavior: "smooth", block: "start" });
}

// ---------- Tentang & validasi ----------
function tampilkanTentang() {
  const i = state.info;
  const s = i.statistik;
  $("tentang-isi").innerHTML = `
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
    <ul class="list">${i.batasan.map((b) => `<li>${esc(b)}</li>`).join("")}</ul>`;
}

let validasiDimuat = false;
async function muatValidasi() {
  if (validasiDimuat) return;
  try {
    const v = await api("/validasi");
    validasiDimuat = true;
    const pct = (x) => `${Math.round(x * 100)}%`;
    const k = v.konsistensi;
    $("validasi-isi").innerHTML = `
      <div class="metrik">
        <div><b>${v.jumlah_kasus}</b>test case</div>
        <div><b>${pct(v.akurasi_keputusan)}</b>akurasi keputusan</div>
        <div><b>${pct(v.ketepatan_penjelasan)}</b>ketepatan penjelasan</div>
        <div><b>${k.uji_kontradiksi.terdeteksi ? "Terdeteksi" : "Tidak"}</b>uji data kontradiktif</div>
      </div>
      <p class="muted">Ground truth adalah draf dan harus diperiksa ulang oleh dua anggota tim.</p>
      <table><tr><th>ID</th><th>Kategori</th><th>CQ</th><th>Masukan</th><th>Harapan</th><th>Hasil</th><th>Keputusan</th><th>Penjelasan</th></tr>
      ${v.kasus.map((c) => `<tr><td>${esc(c.id)}</td><td>${esc(c.kategori.replace(/_/g, " "))}</td><td>${esc(c.cq)}</td>
        <td>${esc(c.mahasiswa)} ${esc(c.konteks)}</td><td>${esc(c.harapan)}</td><td>${esc(c.hasil)}</td>
        <td class="${c.keputusan_benar ? "ya" : "tidak"}">${c.keputusan_benar ? "✓" : "✗"}</td>
        <td class="${c.penjelasan_benar ? "ya" : "tidak"}">${c.penjelasan_benar ? "✓" : "✗"}</td></tr>`).join("")}
      </table>`;
  } catch (e) { $("validasi-isi").innerHTML = `<p class="tidak">${esc(e.message)}</p>`; }
}

// ---------- Mulai ----------
async function init() {
  try {
    const [info, mahasiswa, mk] = await Promise.all([api("/info"), api("/mahasiswa"), api("/mata-kuliah")]);
    state.info = info;
    state.mataKuliah = mk;
    $("advisory").textContent = info.advisory;
    $("pilih-mahasiswa").innerHTML = mahasiswa.map((m) =>
      `<option value="${esc(m.id)}">${esc(m.id)} · semester tujuan ${esc(m.semester_tujuan)} · IPS ${esc(m.ips_sebelumnya ?? "-")}</option>`).join("");
    $("daftar-cq").innerHTML = info.cq.map((c, i) => `
      <label class="cq-item"><input type="radio" name="cq" value="${c.id}" ${i === 0 ? "checked" : ""}>
      <span><b>${c.id}</b> ${esc(c.judul)}<small>${esc(c.pasal)}</small></span></label>`).join("");
    document.querySelectorAll('input[name="cq"]').forEach((el) => el.addEventListener("change", tampilkanKonteks));
    $("pilih-mahasiswa").addEventListener("change", (e) => muatProfil(e.target.value));
    document.querySelectorAll('input[name="mode"]').forEach((el) => el.addEventListener("change", gantiMode));
    $("tombol-periksa").addEventListener("click", periksa);
    tampilkanTentang();
    await muatProfil(mahasiswa[0].id);
    route();
  } catch (e) {
    $("advisory").hidden = true;
    tampilkanError(`Tidak dapat terhubung ke backend di ${API}. Pastikan backend sudah berjalan. (${e.message})`);
  }
}
init();
