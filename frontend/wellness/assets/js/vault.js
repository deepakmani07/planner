/**
 * Document Vault - frontend logic
 * Talks to /api/vault/* endpoints (see backend/routes/vault_routes.py)
 * Uses multipart/form-data uploads (not JSON) since files are involved.
 */

const vaultForm = document.getElementById("vaultForm");
const dropZone = document.getElementById("dropZone");
const dropZoneText = document.getElementById("dropZoneText");
const fileInput = document.getElementById("fileInput");
const docsList = document.getElementById("docsList");
const emptyState = document.getElementById("emptyState");
const filterCategoryEl = document.getElementById("filterCategory");

const CATEGORY_LABELS = {
  id_proof: "ID Proof", certificate: "Certificate", medical: "Medical",
  finance: "Finance", education: "Education", other: "Other",
};

function formatBytes(bytes) {
  if (!bytes) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  let i = 0, val = bytes;
  while (val >= 1024 && i < units.length - 1) { val /= 1024; i++; }
  return `${val.toFixed(1)} ${units[i]}`;
}

fileInput.addEventListener("change", () => {
  if (fileInput.files.length) {
    dropZoneText.innerHTML = `Selected: <strong>${RX.escapeHtml(fileInput.files[0].name)}</strong>`;
  }
});

["dragover", "dragenter"].forEach((evt) =>
  dropZone.addEventListener(evt, (e) => { e.preventDefault(); dropZone.classList.add("rx-dragover"); })
);
["dragleave", "drop"].forEach((evt) =>
  dropZone.addEventListener(evt, (e) => { e.preventDefault(); dropZone.classList.remove("rx-dragover"); })
);
dropZone.addEventListener("drop", (e) => {
  if (e.dataTransfer.files.length) {
    fileInput.files = e.dataTransfer.files;
    dropZoneText.innerHTML = `Selected: <strong>${RX.escapeHtml(e.dataTransfer.files[0].name)}</strong>`;
  }
});

async function loadDocs() {
  try {
    const params = filterCategoryEl.value ? { category: filterCategoryEl.value } : {};
    const res = await RX.get(RX.withUserQuery("/api/vault", params));
    renderDocs(res.data);
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

function renderDocs(docs) {
  docsList.innerHTML = "";
  emptyState.style.display = docs.length ? "none" : "block";
  docs.forEach((d) => {
    const div = document.createElement("div");
    div.className = "rx-list-item";
    div.innerHTML = `
      <div class="rx-list-main">
        <span class="rx-list-title">${RX.escapeHtml(d.title)} <span class="rx-badge">${CATEGORY_LABELS[d.category] || d.category}</span></span>
        <span class="rx-list-meta">${RX.escapeHtml(d.original_filename)} · ${formatBytes(d.file_size_bytes)} · uploaded ${RX.formatDate(d.uploaded_at.slice(0,10))}${d.notes ? " · " + RX.escapeHtml(d.notes) : ""}</span>
      </div>
      <div class="rx-row-actions">
        <a class="rx-btn rx-btn-secondary rx-btn-sm" href="${RX.API_BASE_URL}${d.download_url}" target="_blank" rel="noopener">Download</a>
        <button class="rx-btn rx-btn-danger rx-btn-sm" data-id="${d.id}">Delete</button>
      </div>
    `;
    div.querySelector("button").addEventListener("click", () => deleteDoc(d.id));
    docsList.appendChild(div);
  });
}

async function deleteDoc(id) {
  if (!confirm("Delete this document permanently?")) return;
  try {
    await RX.del(`/api/vault/${id}?user_id=${RX.getUserId()}`);
    RX.showToast("Document deleted.", "success");
    loadDocs();
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

vaultForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  document.getElementById("err_file").textContent = "";
  document.getElementById("err_title").textContent = "";

  if (!fileInput.files.length) {
    document.getElementById("err_file").textContent = "Please choose a file to upload.";
    return;
  }

  const formData = new FormData(vaultForm);
  formData.set("user_id", RX.getUserId());

  const submitBtn = vaultForm.querySelector('button[type="submit"]');
  submitBtn.disabled = true;
  try {
    await RX.postForm("/api/vault", formData);
    RX.showToast("Document uploaded!", "success");
    vaultForm.reset();
    dropZoneText.innerHTML = "Click to choose a file or drag it here<br/><small>PDF, DOC, DOCX, JPG, PNG, TXT, XLSX, CSV — up to 10 MB</small>";
    loadDocs();
  } catch (err) {
    RX.showToast(err.message, "error");
  } finally {
    submitBtn.disabled = false;
  }
});

filterCategoryEl.addEventListener("change", loadDocs);

loadDocs();
