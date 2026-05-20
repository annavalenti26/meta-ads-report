(async function () {
  const uploadId = window.UPLOAD_ID;
  if (!uploadId) return;

  const res = await fetch(`/uploads/${uploadId}/companies`);
  if (!res.ok) { console.error("Failed to load companies"); return; }
  const data = await res.json();

  const state = {
    sortKey: "sessions",
    sortDesc: true,
    hospOnly: false,
    search: "",
  };

  const tbody = document.querySelector("#companies tbody");
  const searchInput = document.getElementById("search");
  const hospCheckbox = document.getElementById("hospOnly");
  const rowCount = document.getElementById("rowCount");

  const dialog = document.getElementById("editDialog");
  const editForm = document.getElementById("editForm");
  const editName = document.getElementById("editName");
  let editId = null;

  function escape(s) {
    return String(s).replace(/[&<>"']/g, c => (
      { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
    ));
  }

  function labelFor(c) {
    return c === "hospitality" ? "Hospitality"
         : c === "not_hospitality" ? "Not hospitality"
         : "Uncertain";
  }

  function render() {
    let rows = data;
    if (state.hospOnly) rows = rows.filter(r => r.category === "hospitality");
    if (state.search) {
      const q = state.search.toLowerCase();
      rows = rows.filter(r =>
        (r.company_name || "").toLowerCase().includes(q) ||
        (r.domain || "").toLowerCase().includes(q) ||
        (r.country || "").toLowerCase().includes(q) ||
        (r.industry || "").toLowerCase().includes(q)
      );
    }
    rows = rows.slice().sort((a, b) => {
      const av = a[state.sortKey];
      const bv = b[state.sortKey];
      if (av == null && bv == null) return 0;
      if (av == null) return 1;
      if (bv == null) return -1;
      if (typeof av === "number" && typeof bv === "number") {
        return state.sortDesc ? bv - av : av - bv;
      }
      const cmp = String(av).localeCompare(String(bv));
      return state.sortDesc ? -cmp : cmp;
    });

    rowCount.textContent = `${rows.length} of ${data.length} companies`;

    tbody.innerHTML = rows.map(r => `
      <tr>
        <td>
          <div>${escape(r.company_name || "—")}</div>
          ${r.url ? `<a class="muted small" href="${escape(r.url)}" target="_blank" rel="noopener">${escape(r.domain || r.url)}</a>` : ""}
        </td>
        <td>${escape(r.industry || "—")}</td>
        <td><span class="badge ${r.category}">${labelFor(r.category)}</span></td>
        <td class="num">${r.sessions ?? 0}</td>
        <td class="num">${r.pages ?? 0}</td>
        <td>${escape(r.country || "—")}</td>
        <td>${r.first_visit ? r.first_visit.slice(0, 10) : "—"}</td>
        <td>${r.last_visit ? r.last_visit.slice(0, 10) : "—"}</td>
        <td class="muted small">${escape(r.method || "")}</td>
        <td><button class="edit-btn" data-id="${r.id}">Edit</button></td>
      </tr>
    `).join("");
  }

  // Column header sort.
  document.querySelectorAll("#companies thead th[data-key]").forEach(th => {
    th.addEventListener("click", () => {
      const k = th.dataset.key;
      if (state.sortKey === k) {
        state.sortDesc = !state.sortDesc;
      } else {
        state.sortKey = k;
        state.sortDesc = (k === "sessions" || k === "pages" || k === "last_visit" || k === "first_visit");
      }
      render();
    });
  });

  searchInput.addEventListener("input", e => { state.search = e.target.value; render(); });
  hospCheckbox.addEventListener("change", e => { state.hospOnly = e.target.checked; render(); });

  tbody.addEventListener("click", e => {
    const btn = e.target.closest(".edit-btn");
    if (!btn) return;
    editId = btn.dataset.id;
    const row = data.find(r => String(r.id) === String(editId));
    editName.textContent = (row.company_name || "(no name)") + " — " + (row.domain || row.url || "");
    editForm.elements.category.value = row.category;
    editForm.elements.industry.value = row.industry || "";
    dialog.showModal();
  });

  dialog.addEventListener("close", async () => {
    if (dialog.returnValue !== "save" || !editId) return;
    const fd = new FormData();
    fd.append("category", editForm.elements.category.value);
    fd.append("industry", editForm.elements.industry.value);
    const r = await fetch(`/companies/${editId}/correct`, { method: "POST", body: fd });
    if (!r.ok) { alert("Save failed."); return; }
    const row = data.find(d => String(d.id) === String(editId));
    row.category = editForm.elements.category.value;
    row.industry = (editForm.elements.industry.value || "").trim() || null;
    row.method = "manual";
    render();
  });

  render();

  // Weekly stacked bar.
  const weekly = window.WEEKLY || [];
  new Chart(document.getElementById("weeklyChart"), {
    type: "bar",
    data: {
      labels: weekly.map(w => w.week),
      datasets: [
        { label: "Hospitality", data: weekly.map(w => w.hospitality), backgroundColor: "#16a34a", stack: "s" },
        { label: "Other",       data: weekly.map(w => w.other),       backgroundColor: "#94a3b8", stack: "s" },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { position: "bottom" } },
      scales: {
        x: { stacked: true, grid: { display: false } },
        y: { stacked: true, beginAtZero: true, ticks: { precision: 0 } },
      },
    },
  });

  // Top industries horizontal bar.
  const ind = window.INDUSTRIES || [];
  new Chart(document.getElementById("industryChart"), {
    type: "bar",
    data: {
      labels: ind.map(([n]) => n),
      datasets: [{ data: ind.map(([, c]) => c), backgroundColor: "#3b82f6" }],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { x: { beginAtZero: true, ticks: { precision: 0 } } },
    },
  });
})();
