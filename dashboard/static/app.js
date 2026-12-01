/* AI Shopee Live — fungsi dashboard (fetch /api/*). */
async function api(path, metode, data) {
  const res = await fetch(path, {
    method: metode || "GET",
    headers: { "Content-Type": "application/json" },
    body: data ? JSON.stringify(data) : undefined,
  });
  return res.json();
}

async function aksiLive(aksi) {
  const el = document.getElementById("pesan-live");
  if (el) el.textContent = "Memproses...";
  try {
    const hasil = await api("/api/" + aksi, "POST", {});
    if (el) el.textContent = hasil.pesan || JSON.stringify(hasil);
    const st = document.getElementById("live-status");
    if (st) st.textContent = aksi === "stop" ? "⚪ Idle" : st.textContent;
  } catch (e) {
    if (el) el.textContent = "Gagal: " + e;
  }
}

async function nextProduct(pid) {
  const el = document.getElementById("pesan-live");
  try {
    const hasil = await api("/api/next", "POST", { produk_id: pid });
    if (el) el.textContent = hasil.pesan || JSON.stringify(hasil);
  } catch (e) {
    if (el) el.textContent = "Gagal: " + e;
  }
}

async function buatNaskah() {
  const pid = document.getElementById("cw-produk").value;
  const wadah = document.getElementById("hasil-naskah");
  wadah.innerHTML = "Membuat naskah...";
  try {
    const hasil = await api("/api/copywriter", "POST", { produk_id: parseInt(pid) });
    if (!hasil.ok) { wadah.innerHTML = hasil.pesan; return; }
    wadah.innerHTML = Object.entries(hasil.naskah)
      .map(([pola, teks]) => `<h4>${pola}</h4><p>${teks}</p>`).join("");
  } catch (e) {
    wadah.innerHTML = "Gagal: " + e;
  }
}

async function testVoice() {
  const gaya = document.getElementById("voice-gaya").value;
  const teks = document.getElementById("voice-teks").value;
  const el = document.getElementById("hasil-voice");
  el.textContent = "Membuat suara...";
  try {
    const hasil = await api("/api/voice_test", "POST", { gaya, teks });
    el.textContent = hasil.ok
      ? `Berhasil (metode: ${hasil.metode}, file: ${hasil.file})`
      : "Gagal: " + (hasil.pesan || "tidak diketahui");
  } catch (e) {
    el.textContent = "Gagal: " + e;
  }
}

async function kirimKomentar() {
  const user = document.getElementById("ar-user").value || "penonton";
  const teks = document.getElementById("ar-teks").value;
  const el = document.getElementById("hasil-ar");
  try {
    const hasil = await api("/api/comment", "POST", { username: user, teks });
    el.textContent = hasil.ok ? "Komentar masuk antrean." : "Gagal: " + hasil.pesan;
  } catch (e) {
    el.textContent = "Gagal: " + e;
  }
}

async function prosesBalasan() {
  const el = document.getElementById("hasil-ar");
  el.textContent = "Memproses...";
  try {
    const hasil = await api("/api/reply", "POST", {});
    if (hasil.hasil && hasil.hasil.jawaban) {
      el.textContent = `Balasan untuk ${hasil.hasil.username}: ${hasil.hasil.jawaban}`;
    } else if (hasil.hasil && hasil.hasil.dilewati) {
      el.textContent = "Komentar dilewati (" + hasil.hasil.dilewati + ").";
    } else {
      el.textContent = hasil.pesan || "Tidak ada komentar di antrean.";
    }
  } catch (e) {
    el.textContent = "Gagal: " + e;
  }
}

async function hapusProduk(pid) {
  if (!confirm("Hapus produk #" + pid + "?")) return;
  await api("/api/products/" + pid, "DELETE");
  location.reload();
}

async function tambahJadwal() {
  const jam = document.getElementById("jadwal-jam").value;
  const produk = document.getElementById("jadwal-produk").value;
  const el = document.getElementById("pesan-jadwal");
  try {
    const hasil = await api("/api/schedule", "POST", { jam, produk_ids: produk });
    el.textContent = hasil.ok ? "Jadwal ditambah." : "Gagal: " + hasil.pesan;
    if (hasil.ok) location.reload();
  } catch (e) {
    el.textContent = "Gagal: " + e;
  }
}

// Form tambah produk.
document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("form-produk");
  if (form) {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const data = Object.fromEntries(new FormData(form).entries());
      data.harga = parseInt(data.harga) || 0;
      const hasil = await api("/api/products", "POST", data);
      const el = document.getElementById("pesan-produk");
      if (hasil.ok) { el.textContent = "Produk ditambah (id " + hasil.id + ")."; location.reload(); }
      else el.textContent = "Gagal: " + (hasil.pesan || "tidak diketahui");
    });
  }
});
