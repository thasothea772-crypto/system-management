const API_BASE = "http://127.0.0.1:8000/api";
let allCars = [];

const statusEl = document.getElementById("status");
const tbody = document.getElementById("carsTableBody");
const chartImg = document.getElementById("chartImg");

function setStatus(msg, isError = false) {
  statusEl.textContent = msg;
  statusEl.style.color = isError ? "#dc2626" : "#0f766e";
}

function refreshChart() {
  chartImg.src = `${API_BASE}/chart/total-price?t=${Date.now()}`;
}

async function fetchCars() {
  const res = await fetch(`${API_BASE}/cars`);
  allCars = await res.json();
  renderTable();
  refreshChart();
}

function renderTable() {
  const q = document.getElementById("searchInput").value.trim().toLowerCase();
  const filtered = allCars.filter(
    (c) => String(c.ID).includes(q) || c.Brand.toLowerCase().includes(q)
  );

  tbody.innerHTML = filtered
    .map(
      (c) => `
      <tr>
        <td>${c.ID}</td>
        <td>${c.Brand}</td>
        <td>${c.Quty}</td>
        <td>${c.Exported}</td>
        <td>${c.Remain}</td>
        <td>${c.Price.toLocaleString()}</td>
        <td>${c.Total_Price.toLocaleString()}</td>
        <td class="actions">
          <button class="secondary" onclick="editCar(${c.ID}, '${c.Brand}', ${c.Quty})">Edit</button>
          <button class="danger" onclick="deleteCar(${c.ID})">Delete</button>
        </td>
      </tr>
    `
    )
    .join("");
}

document.getElementById("addForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    id: Number(document.getElementById("addId").value),
    brand: document.getElementById("addBrand").value.trim(),
    quty: Number(document.getElementById("addQuty").value),
    price: Number(document.getElementById("addPrice").value),
  };

  const res = await fetch(`${API_BASE}/cars`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) return setStatus(data.detail || "Error adding car", true);

  e.target.reset();
  setStatus(data.message);
  await fetchCars();
});

document.getElementById("exportForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    car_id: Number(document.getElementById("expId").value),
    add_qty: Number(document.getElementById("expQty").value),
  };

  const res = await fetch(`${API_BASE}/exports`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) return setStatus(data.detail || "Error recording export", true);

  e.target.reset();
  setStatus(data.message);
  await fetchCars();
});

async function editCar(id, currentBrand, currentQuty) {
  const brand = prompt("New Brand:", currentBrand);
  if (!brand) return;
  const qutyRaw = prompt("New Quantity:", currentQuty);
  if (qutyRaw === null) return;

  const res = await fetch(`${API_BASE}/cars/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ brand: brand.trim(), quty: Number(qutyRaw) }),
  });
  const data = await res.json();
  if (!res.ok) return setStatus(data.detail || "Update failed", true);

  setStatus(data.message);
  await fetchCars();
}

async function deleteCar(id) {
  if (!confirm(`Delete Car ID ${id}?`)) return;
  const res = await fetch(`${API_BASE}/cars/${id}`, { method: "DELETE" });
  const data = await res.json();
  if (!res.ok) return setStatus(data.detail || "Delete failed", true);

  setStatus(data.message);
  await fetchCars();
}

document.getElementById("searchInput").addEventListener("input", renderTable);
document.getElementById("refreshChartBtn").addEventListener("click", refreshChart);

fetchCars();