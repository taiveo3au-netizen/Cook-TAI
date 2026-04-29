/* ====== Bếp Nhà - frontend logic (vanilla JS) ====== */

const API = ""; // cùng origin

// ----- Helpers -----
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

function toast(msg, ms = 2400) {
  const t = $("#toast");
  t.textContent = msg;
  t.classList.remove("hidden");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => t.classList.add("hidden"), ms);
}

function setStatus(el, type, msg) {
  el.className = "status show " + type;
  el.textContent = msg;
}
function clearStatus(el) {
  el.className = "status";
  el.textContent = "";
}

function escapeHtml(s) {
  if (s == null) return "";
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function confidenceClass(c) {
  if (c >= 0.7) return "high";
  if (c >= 0.4) return "med";
  return "low";
}
function confidenceLabel(c) {
  if (c >= 0.7) return "Tin cậy cao";
  if (c >= 0.4) return "Tin cậy TB";
  return "Tin cậy thấp";
}

async function api(path, opts = {}) {
  const res = await fetch(API + path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  if (!res.ok) {
    let msg;
    try {
      const j = await res.json();
      msg = j.detail || j.message || res.statusText;
    } catch {
      msg = res.statusText;
    }
    throw new Error(msg);
  }
  if (res.status === 204) return null;
  return res.json();
}

// ===== Tabs =====
$$(".tab").forEach((b) => {
  b.addEventListener("click", () => {
    $$(".tab").forEach((x) => x.classList.remove("active"));
    $$(".panel").forEach((x) => x.classList.remove("active"));
    b.classList.add("active");
    $("#panel-" + b.dataset.tab).classList.add("active");
    if (b.dataset.tab === "drafts") loadDrafts();
    if (b.dataset.tab === "recipes") loadRecipes();
  });
});

// ===== Health / provider =====
async function loadHealth() {
  try {
    const h = await api("/api/health");
    $("#providerPill").textContent = "AI: " + (h.ai_provider || "?");
  } catch {
    $("#providerPill").textContent = "AI: lỗi";
  }
}

// Tap vào provider pill để test AI provider
$("#providerPill").addEventListener("click", async () => {
  const pill = $("#providerPill");
  if (pill.classList.contains("testing")) return;
  pill.classList.add("testing");
  const orig = pill.textContent;
  pill.textContent = "Đang test...";
  try {
    const r = await api("/api/ai/test", { method: "POST", body: "{}" });
    // Log full response to console for debugging
    console.log("AI test response:", r);
    if (r.ok) {
      const name = (r.result && r.result.name) || "(không tên)";
      toast(`✅ ${r.provider}/${r.model || ""} OK — ${r.elapsed_ms}ms — "${name}"`, 4000);
    } else {
      // Hien thi modal voi raw response de debug
      showDebugModal(r);
    }
  } catch (e) {
    toast(`❌ Lỗi test AI: ${e.message}`, 5000);
  } finally {
    pill.classList.remove("testing");
    pill.textContent = orig;
  }
});

function showDebugModal(r) {
  const debug = r.debug || {};
  const raw = debug.raw_response;
  const rawErr = debug.raw_error;
  const result = r.result || {};
  const missing = result.missingInfo || [];

  let body = `<div class="field">
    <label>Provider / Model</label>
    <div><b>${escapeHtml(r.provider)}</b> / <code>${escapeHtml(r.model || "")}</code> — ${r.elapsed_ms}ms</div>
  </div>`;

  if (r.error) {
    body += `<div class="field">
      <label>Lỗi</label>
      <pre style="background:#ffebee;color:#c62828;padding:10px;border-radius:8px;white-space:pre-wrap;word-break:break-word;font-size:12px">${escapeHtml(r.error)}</pre>
    </div>`;
  }

  if (rawErr) {
    body += `<div class="field">
      <label>Lỗi gốc khi gọi API</label>
      <pre style="background:#ffebee;color:#c62828;padding:10px;border-radius:8px;white-space:pre-wrap;word-break:break-word;font-size:12px">${escapeHtml(rawErr)}</pre>
    </div>`;
  }

  if (raw) {
    body += `<div class="field">
      <label>Raw response từ AI (để xem AI thực sự trả lời gì)</label>
      <pre style="background:#f5f5f5;padding:10px;border-radius:8px;white-space:pre-wrap;word-break:break-word;font-size:12px;max-height:300px;overflow:auto">${escapeHtml(raw)}</pre>
    </div>`;
  }

  if (missing.length) {
    body += `<div class="field">
      <label>missingInfo</label>
      <div class="tag-list">${missing.map(m => `<span class="tag">${escapeHtml(m)}</span>`).join("")}</div>
    </div>`;
  }

  body += `<div class="field">
    <label>Gợi ý</label>
    <ul style="font-size:13px;color:#555;line-height:1.6">
      <li>Nếu lỗi <b>"token plan not support model"</b> → đổi <code>MINIMAX_MODEL</code> trong <code>.env</code> sang model khác (vd: <code>abab6.5-chat</code>, <code>abab5.5s-chat</code>) rồi restart.</li>
      <li>Nếu lỗi <b>"401"</b> → API key sai.</li>
      <li>Nếu lỗi <b>"429"</b> → quá rate limit, đợi vài phút.</li>
      <li>Nếu raw response rỗng hoặc không phải JSON → model không trả về JSON đúng format. Thử model khác hoặc switch sang Gemini.</li>
    </ul>
  </div>`;

  $("#editTitle").textContent = "Debug AI test";
  $("#editBody").innerHTML = body;
  $("#btnRejectFromEdit").style.display = "none";
  $("#btnSaveEdit").style.display = "none";
  $("#btnCancelEdit").textContent = "Đóng";
  showModal();
  // Reset btnSaveEdit cho lan sau
  setTimeout(() => {
    $("#btnSaveEdit").style.display = "inline-block";
    $("#btnCancelEdit").textContent = "Hủy";
  }, 100);
}

// ===== Import Instagram =====
$("#btnImport").addEventListener("click", async () => {
  const url = $("#igUrl").value.trim();
  const status = $("#importStatus");
  if (!url) {
    setStatus(status, "error", "Vui lòng nhập URL Instagram.");
    return;
  }
  const btn = $("#btnImport");
  btn.disabled = true;
  setStatus(status, "info", "⏳ Đang lấy dữ liệu Instagram và phân tích bằng AI...");
  try {
    const r = await api("/api/import/instagram", {
      method: "POST",
      body: JSON.stringify({ url }),
    });
    let msg = `✅ Đã tạo nháp #${r.draft_id}.`;
    if (r.warning) msg += " ⚠ " + r.warning;
    setStatus(status, r.warning ? "warn" : "success", msg);
    $("#igUrl").value = "";
    await loadDrafts();
    $$(".tab").forEach((x) => x.classList.remove("active"));
    $$(".panel").forEach((x) => x.classList.remove("active"));
    document.querySelector('.tab[data-tab="drafts"]').classList.add("active");
    $("#panel-drafts").classList.add("active");
    openDraftEdit(r.draft_id);
  } catch (e) {
    setStatus(status, "error", "❌ " + e.message);
  } finally {
    btn.disabled = false;
  }
});

// Manual analyze
$("#btnAnalyzeManual").addEventListener("click", async () => {
  const text = $("#manualText").value.trim();
  const url = $("#manualUrl").value.trim();
  const status = $("#manualStatus");
  if (!text) {
    setStatus(status, "error", "Vui lòng dán caption hoặc mô tả món ăn.");
    return;
  }
  const btn = $("#btnAnalyzeManual");
  btn.disabled = true;
  setStatus(status, "info", "⏳ Đang phân tích...");
  try {
    const r = await api("/api/ai/analyze-recipe", {
      method: "POST",
      body: JSON.stringify({ text, source_url: url || null }),
    });
    setStatus(status, "success", `✅ Đã tạo nháp #${r.draft_id}.`);
    $("#manualText").value = "";
    $("#manualUrl").value = "";
    await loadDrafts();
    $$(".tab").forEach((x) => x.classList.remove("active"));
    $$(".panel").forEach((x) => x.classList.remove("active"));
    document.querySelector('.tab[data-tab="drafts"]').classList.add("active");
    $("#panel-drafts").classList.add("active");
    openDraftEdit(r.draft_id);
  } catch (e) {
    setStatus(status, "error", "❌ " + e.message);
  } finally {
    btn.disabled = false;
  }
});

// ===== Drafts =====
let _drafts = [];

async function loadDrafts() {
  try {
    _drafts = await api("/api/recipes/drafts");
  } catch (e) {
    toast("Lỗi tải nháp: " + e.message);
    _drafts = [];
  }
  const list = $("#draftList");
  const badge = $("#draftBadge");
  badge.textContent = _drafts.length;
  badge.dataset.zero = _drafts.length === 0 ? "1" : "";
  if (_drafts.length === 0) {
    list.innerHTML = `<div class="empty">Không có nháp nào. Hãy nhập một URL Instagram!</div>`;
    return;
  }
  list.innerHTML = _drafts
    .map((d) => {
      const r = d.recipe || {};
      const title = r.name || "(Chưa có tên)";
      const conf = r.confidence ?? 0;
      const cls = confidenceClass(conf);
      const preview = (r.steps || []).slice(0, 2).join(" • ") || "(chưa có bước nấu)";
      const thumb = d.image_url
        ? `<img class="thumb" src="${escapeHtml(d.image_url)}" alt="" referrerpolicy="no-referrer" loading="lazy" onerror="this.style.display='none'" />`
        : "";
      return `
        <div class="list-item" data-id="${d.id}">
          ${thumb}
          <div class="list-item-body">
            <h3>${escapeHtml(title)}
              <span class="confidence ${cls}">${Math.round(conf * 100)}%</span>
            </h3>
            <div class="meta">Nguồn: ${escapeHtml(d.source_url)}</div>
            <div class="preview">${escapeHtml(preview)}</div>
            <div class="actions">
              <button class="primary" data-act="edit" data-id="${d.id}">✏️ Sửa & duyệt</button>
              <button class="ghost" data-act="approve" data-id="${d.id}">✅ Duyệt nguyên</button>
              <button class="danger" data-act="reject" data-id="${d.id}">🗑️ Bỏ</button>
            </div>
          </div>
        </div>`;
    })
    .join("");

  list.querySelectorAll("button[data-act]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = +btn.dataset.id;
      const act = btn.dataset.act;
      if (act === "edit") openDraftEdit(id);
      else if (act === "approve") approveDraft(id, null);
      else if (act === "reject") rejectDraft(id);
    });
  });
}

async function approveDraft(id, recipeOverride) {
  try {
    await api(`/api/recipes/drafts/${id}/approve`, {
      method: "POST",
      body: JSON.stringify(recipeOverride ? { recipe: recipeOverride } : {}),
    });
    toast("Đã duyệt và lưu vào sổ tay.");
    closeModal();
    await loadDrafts();
    await loadRecipes();
  } catch (e) {
    toast("Lỗi duyệt: " + e.message);
  }
}

async function rejectDraft(id) {
  if (!confirm("Xóa nháp này?")) return;
  try {
    await api(`/api/recipes/drafts/${id}/reject`, {
      method: "POST",
      body: JSON.stringify({}),
    });
    toast("Đã xóa nháp.");
    closeModal();
    await loadDrafts();
  } catch (e) {
    toast("Lỗi: " + e.message);
  }
}

$("#btnRefreshDrafts").addEventListener("click", loadDrafts);

// ===== Recipes =====
let _recipes = [];

async function loadRecipes() {
  try {
    _recipes = await api("/api/recipes");
  } catch (e) {
    toast("Lỗi tải công thức: " + e.message);
    _recipes = [];
  }
  renderRecipes();
}

function renderRecipes() {
  const q = $("#recipeSearch").value.trim().toLowerCase();
  const filtered = !q
    ? _recipes
    : _recipes.filter((r) => {
        const data = r.recipe || {};
        const blob = [data.name, data.category, data.cuisine].filter(Boolean).join(" ").toLowerCase();
        return blob.includes(q);
      });

  const list = $("#recipeList");
  if (filtered.length === 0) {
    list.innerHTML = `<div class="empty">Chưa có công thức nào.</div>`;
    return;
  }
  list.innerHTML = filtered
    .map((r) => {
      const d = r.recipe || {};
      const meta = [d.category, d.cuisine, d.servings ? `${d.servings} người` : null,
                    d.cookTimeMinutes ? `${d.cookTimeMinutes} phút` : null,
                    d.difficulty]
                   .filter(Boolean).join(" • ");
      const ings = (d.ingredients || []).slice(0, 3).map(i => i.name).join(", ");
      const thumb = r.image_url
        ? `<img class="thumb" src="${escapeHtml(r.image_url)}" alt="" referrerpolicy="no-referrer" loading="lazy" onerror="this.style.display='none'" />`
        : "";
      return `
        <div class="list-item" data-id="${r.id}">
          ${thumb}
          <div class="list-item-body">
            <h3>${escapeHtml(d.name || "(Không tên)")}</h3>
            <div class="meta">${escapeHtml(meta || "—")}</div>
            <div class="preview">${escapeHtml(ings)}</div>
            <div class="actions">
              <button class="primary" data-act="view" data-id="${r.id}">👁 Xem & sửa</button>
              <button class="danger" data-act="del" data-id="${r.id}">🗑️ Xóa</button>
            </div>
          </div>
        </div>`;
    })
    .join("");
  list.querySelectorAll("button[data-act]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = +btn.dataset.id;
      const act = btn.dataset.act;
      if (act === "view") openRecipeEdit(id);
      else if (act === "del") deleteRecipe(id);
    });
  });
}

async function deleteRecipe(id) {
  if (!confirm("Xóa công thức này?")) return;
  try {
    await api(`/api/recipes/${id}`, { method: "DELETE" });
    toast("Đã xóa.");
    await loadRecipes();
  } catch (e) {
    toast("Lỗi: " + e.message);
  }
}

$("#btnRefreshRecipes").addEventListener("click", loadRecipes);
$("#recipeSearch").addEventListener("input", renderRecipes);

// ===== Modal Edit =====
let _editCtx = null;

function buildEditForm(recipe) {
  const r = recipe || {};
  const ings = (r.ingredients && r.ingredients.length) ? r.ingredients : [{ name: "", amount: "" }];
  const steps = (r.steps && r.steps.length) ? r.steps : [""];
  const miss = r.missingInfo || [];

  return `
    <div class="field">
      <label>Tên món</label>
      <input type="text" id="f_name" value="${escapeHtml(r.name || "")}" />
    </div>

    <div class="row2">
      <div class="field">
        <label>Phân loại</label>
        <input type="text" id="f_category" value="${escapeHtml(r.category || "")}" placeholder="Món chính, Tráng miệng..." />
      </div>
      <div class="field">
        <label>Ẩm thực</label>
        <input type="text" id="f_cuisine" value="${escapeHtml(r.cuisine || "")}" placeholder="Việt, Hàn, Nhật..." />
      </div>
    </div>

    <div class="row2">
      <div class="field">
        <label>Khẩu phần</label>
        <input type="number" step="0.5" id="f_servings" value="${r.servings ?? ""}" />
      </div>
      <div class="field">
        <label>Thời gian (phút)</label>
        <input type="number" id="f_time" value="${r.cookTimeMinutes ?? ""}" />
      </div>
    </div>

    <div class="field">
      <label>Độ khó</label>
      <select id="f_difficulty">
        <option value="">—</option>
        <option value="Dễ" ${r.difficulty === "Dễ" ? "selected" : ""}>Dễ</option>
        <option value="Trung bình" ${r.difficulty === "Trung bình" ? "selected" : ""}>Trung bình</option>
        <option value="Khó" ${r.difficulty === "Khó" ? "selected" : ""}>Khó</option>
      </select>
    </div>

    <div class="field">
      <label>Nguyên liệu</label>
      <div id="ingList">
        ${ings.map((i, idx) => ingredientRow(i, idx)).join("")}
      </div>
      <button type="button" class="add-btn" id="btnAddIng">+ Thêm nguyên liệu</button>
    </div>

    <div class="field">
      <label>Các bước</label>
      <div id="stepList">
        ${steps.map((s, idx) => stepRow(s, idx)).join("")}
      </div>
      <button type="button" class="add-btn" id="btnAddStep">+ Thêm bước</button>
    </div>

    <div class="field">
      <label>Ghi chú</label>
      <textarea id="f_notes" rows="3">${escapeHtml(r.notes || "")}</textarea>
    </div>

    ${miss.length ? `
    <div class="field">
      <label>AI báo thiếu</label>
      <div class="tag-list">
        ${miss.map(m => `<span class="tag">${escapeHtml(m)}</span>`).join("")}
      </div>
    </div>` : ""}
  `;
}

function ingredientRow(i, idx) {
  return `
    <div class="ingredient-row" data-idx="${idx}">
      <input type="text" class="ing-name" placeholder="Tên" value="${escapeHtml(i.name || "")}" />
      <input type="text" class="ing-amount amount" placeholder="Định lượng" value="${escapeHtml(i.amount || "")}" />
      <button type="button" class="del-btn" data-del="ing">✕</button>
    </div>`;
}
function stepRow(s, idx) {
  return `
    <div class="step-row" data-idx="${idx}">
      <textarea class="step-text" rows="2" placeholder="Bước ${idx + 1}">${escapeHtml(s || "")}</textarea>
      <button type="button" class="del-btn" data-del="step">✕</button>
    </div>`;
}

function readEditForm() {
  const ingredients = [];
  $$("#ingList .ingredient-row").forEach((row) => {
    const name = row.querySelector(".ing-name").value.trim();
    const amount = row.querySelector(".ing-amount").value.trim();
    if (name) ingredients.push({ name, amount: amount || null });
  });
  const steps = [];
  $$("#stepList .step-row").forEach((row) => {
    const t = row.querySelector(".step-text").value.trim();
    if (t) steps.push(t);
  });
  const servings = parseFloat($("#f_servings").value);
  const time = parseInt($("#f_time").value, 10);
  return {
    name: $("#f_name").value.trim() || null,
    category: $("#f_category").value.trim() || null,
    cuisine: $("#f_cuisine").value.trim() || null,
    servings: isNaN(servings) ? null : servings,
    cookTimeMinutes: isNaN(time) ? null : time,
    difficulty: $("#f_difficulty").value || null,
    ingredients,
    steps,
    notes: $("#f_notes").value.trim() || null,
    confidence: _editCtx?.recipe?.confidence ?? 0,
    missingInfo: _editCtx?.recipe?.missingInfo ?? [],
  };
}

function bindEditFormEvents() {
  const addIng = $("#btnAddIng");
  const addStep = $("#btnAddStep");
  if (addIng) {
    addIng.addEventListener("click", () => {
      const wrap = $("#ingList");
      const idx = wrap.children.length;
      wrap.insertAdjacentHTML("beforeend", ingredientRow({ name: "", amount: "" }, idx));
      bindDeleteHandlers();
    });
  }
  if (addStep) {
    addStep.addEventListener("click", () => {
      const wrap = $("#stepList");
      const idx = wrap.children.length;
      wrap.insertAdjacentHTML("beforeend", stepRow("", idx));
      bindDeleteHandlers();
    });
  }
  bindDeleteHandlers();
}
function bindDeleteHandlers() {
  $$('button[data-del="ing"], button[data-del="step"]').forEach((b) => {
    b.onclick = () => b.closest(".ingredient-row, .step-row").remove();
  });
}

async function openDraftEdit(id) {
  try {
    const d = await api(`/api/recipes/drafts/${id}`);
    _editCtx = { kind: "draft", id, recipe: d.recipe, sourceUrl: d.source_url };
    $("#editTitle").innerHTML = `Nháp #${id} <span class="confidence ${confidenceClass(d.recipe.confidence||0)}">${confidenceLabel(d.recipe.confidence||0)}</span>`;
    let body = buildEditForm(d.recipe);
    if (d.source_url) {
      body += `<div class="source-link">Nguồn: <a href="${escapeHtml(d.source_url)}" target="_blank">${escapeHtml(d.source_url)}</a></div>`;
    }
    $("#editBody").innerHTML = body;
    $("#btnRejectFromEdit").style.display = "inline-block";
    $("#btnSaveEdit").style.display = "inline-block";
    $("#btnSaveEdit").textContent = "✅ Duyệt & lưu";
    bindEditFormEvents();
    showModal();
  } catch (e) {
    toast("Không mở được: " + e.message);
  }
}

async function openRecipeEdit(id) {
  try {
    const r = await api(`/api/recipes/${id}`);
    _editCtx = { kind: "recipe", id, recipe: r.recipe, sourceUrl: r.source_url };
    $("#editTitle").textContent = `Công thức #${id}`;
    let body = buildEditForm(r.recipe);
    if (r.source_url) {
      body += `<div class="source-link">Nguồn: <a href="${escapeHtml(r.source_url)}" target="_blank">${escapeHtml(r.source_url)}</a></div>`;
    }
    $("#editBody").innerHTML = body;
    $("#btnRejectFromEdit").style.display = "none";
    $("#btnSaveEdit").style.display = "inline-block";
    $("#btnSaveEdit").textContent = "💾 Lưu";
    bindEditFormEvents();
    showModal();
  } catch (e) {
    toast("Không mở được: " + e.message);
  }
}

function showModal() { $("#editModal").classList.remove("hidden"); }
function closeModal() { $("#editModal").classList.add("hidden"); _editCtx = null; }

$("#btnCloseModal").addEventListener("click", closeModal);
$("#btnCancelEdit").addEventListener("click", closeModal);

$("#btnSaveEdit").addEventListener("click", async () => {
  if (!_editCtx) return;
  const data = readEditForm();
  if (_editCtx.kind === "draft") {
    await approveDraft(_editCtx.id, data);
  } else {
    try {
      await api(`/api/recipes/${_editCtx.id}`, {
        method: "PUT",
        body: JSON.stringify({ recipe: data }),
      });
      toast("Đã lưu.");
      closeModal();
      await loadRecipes();
    } catch (e) {
      toast("Lỗi: " + e.message);
    }
  }
});

$("#btnRejectFromEdit").addEventListener("click", () => {
  if (_editCtx?.kind === "draft") rejectDraft(_editCtx.id);
});

// Đóng modal khi tap nền
$("#editModal").addEventListener("click", (e) => {
  if (e.target.id === "editModal") closeModal();
});

// ===== PWA: register service worker =====
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  });
}

// ===== Handle Web Share Target / URL params =====
function handleQueryParams() {
  const params = new URLSearchParams(window.location.search);
  const tab = params.get("tab");
  if (tab && ["import", "drafts", "recipes"].includes(tab)) {
    const tabBtn = document.querySelector(`.tab[data-tab="${tab}"]`);
    if (tabBtn) tabBtn.click();
  }

  const sharedRaw =
    params.get("url") ||
    params.get("text") ||
    params.get("title") ||
    "";

  const igMatch = sharedRaw.match(
    /https?:\/\/(?:www\.|m\.)?instagram\.com\/(?:p|reel|reels|tv)\/[A-Za-z0-9_-]+\/?/i
  );
  const url = igMatch ? igMatch[0] : (sharedRaw.trim().startsWith("http") ? sharedRaw.trim() : "");

  if (url) {
    document.querySelector('.tab[data-tab="import"]').click();
    $("#igUrl").value = url;
    setTimeout(() => $("#btnImport").click(), 200);
    history.replaceState({}, "", window.location.pathname);
  }
}

// ===== Boot =====
loadHealth();
loadDrafts();
handleQueryParams();
