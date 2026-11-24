"use strict";

const API = "/api/v1";
const PAGE_SIZE = 10;

const $ = (sel) => document.querySelector(sel);

// ---------------------------------------------------------------- helpers

function esc(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function formatDate(iso) {
  if (!iso) return "—";
  // Server stores UTC; a value without offset is treated as UTC.
  const hasZone = /[zZ]|[+-]\d\d:?\d\d$/.test(iso);
  const d = new Date(hasZone ? iso : iso + "Z");
  return d.toLocaleString("vi-VN", { dateStyle: "short", timeStyle: "short" });
}

const MESSAGES = {
  "Custom code already in use": "Mã tùy chỉnh này đã có người dùng.",
  "Link not found": "Không tìm thấy link.",
  "Item not found": "Không tìm thấy sản phẩm.",
  "URL must point to a public http(s) address":
    "Đường dẫn phải là địa chỉ http(s) công khai (không dùng localhost hay IP nội bộ).",
  "expires_at must be in the future": "Thời điểm hết hạn phải ở tương lai.",
  "Too many requests": "Bạn thao tác quá nhanh. Vui lòng đợi một lát rồi thử lại.",
};

function translate(msg) {
  const clean = String(msg).replace(/^Value error,\s*/, "");
  return MESSAGES[clean] || clean;
}

function errorMessage(body, status) {
  const err = body && body.error;
  if (!err) return `Có lỗi xảy ra (mã ${status}).`;
  if (Array.isArray(err.detail) && err.detail.length) {
    return err.detail.map((d) => translate(d.msg)).join(" · ");
  }
  return translate(err.message);
}

// ---------------------------------------------------------------- API key

const KEY_STORAGE = "shortener.apiKey";
const getApiKey = () => localStorage.getItem(KEY_STORAGE) || "";

function showAuth(message) {
  $("#auth-message").textContent =
    message ||
    "Server yêu cầu API key để quản lý link. Key được lưu trong trình duyệt này.";
  $("#auth-card").hidden = false;
  $("#api-key-input").focus();
}

$("#auth-form").addEventListener("submit", (event) => {
  event.preventDefault();
  localStorage.setItem(KEY_STORAGE, $("#api-key-input").value.trim());
  $("#api-key-input").value = "";
  $("#auth-card").hidden = true;
  toast("Đã lưu API key.");
  loadLinks();
});

$("#key-clear").addEventListener("click", () => {
  localStorage.removeItem(KEY_STORAGE);
  $("#api-key-input").value = "";
  toast("Đã xóa API key khỏi trình duyệt.");
});

$("#key-btn").addEventListener("click", () => {
  const card = $("#auth-card");
  if (card.hidden) showAuth();
  else card.hidden = true;
});

// ---------------------------------------------------------------- fetch

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json" };
  const key = getApiKey();
  if (key) headers["X-API-Key"] = key;
  const res = await fetch(path, { headers, ...options });
  if (res.status === 401) {
    showAuth(
      key
        ? "API key đã lưu không đúng. Hãy nhập lại."
        : "Server yêu cầu API key để quản lý link. Key được lưu trong trình duyệt này."
    );
    throw new Error("Cần API key hợp lệ để tiếp tục.");
  }
  if (res.status === 204) return null;
  let body = null;
  try {
    body = await res.json();
  } catch {
    /* empty or non-JSON body */
  }
  if (!res.ok) throw new Error(errorMessage(body, res.status));
  return body;
}

let toastTimer;
function toast(message, isError = false) {
  const el = $("#toast");
  el.textContent = message;
  el.classList.toggle("error", isError);
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (el.hidden = true), isError ? 5000 : 2500);
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const ta = document.createElement("textarea");
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    ta.remove();
  }
  toast("Đã sao chép: " + text);
}

// ---------------------------------------------------------------- health

async function checkHealth() {
  const el = $("#health");
  try {
    const res = await fetch("/readyz");
    if (res.ok) {
      el.textContent = "● Hệ thống ổn định";
      el.className = "pill pill-ok";
    } else {
      el.textContent = "● Mất kết nối database";
      el.className = "pill pill-danger";
    }
  } catch {
    el.textContent = "● Không kết nối được server";
    el.className = "pill pill-danger";
  }
}

// ---------------------------------------------------------------- links

let linksSkip = 0;

function linkStatus(link) {
  if (!link.is_active) return '<span class="pill pill-muted">Đã tắt</span>';
  if (link.is_expired) return '<span class="pill pill-warn">Hết hạn</span>';
  return '<span class="pill pill-ok">Hoạt động</span>';
}

function renderLinks(page) {
  const body = $("#links-body");
  body.innerHTML = page.items
    .map(
      (l) => `
      <tr>
        <td><a class="code" href="${esc(l.short_url)}" target="_blank" rel="noopener">/r/${esc(l.code)}</a></td>
        <td class="truncate" title="${esc(l.target_url)}">
          <a href="${esc(l.target_url)}" target="_blank" rel="noopener">${esc(l.target_url)}</a>
        </td>
        <td class="num">${l.clicks}</td>
        <td>${linkStatus(l)}</td>
        <td>${formatDate(l.expires_at)}</td>
        <td class="actions">
          <button class="btn btn-small" data-action="copy" data-url="${esc(l.short_url)}">Sao chép</button>
          <button class="btn btn-small" data-action="toggle" data-code="${esc(l.code)}" data-active="${l.is_active}">
            ${l.is_active ? "Tắt" : "Bật"}
          </button>
          <button class="btn btn-small btn-danger" data-action="delete" data-code="${esc(l.code)}">Xóa</button>
        </td>
      </tr>`
    )
    .join("");

  $("#links-empty").hidden = page.total > 0;

  const from = page.total === 0 ? 0 : page.skip + 1;
  const to = page.skip + page.items.length;
  $("#links-range").textContent = page.total
    ? `Hiển thị ${from}–${to} / ${page.total} link`
    : "";
  $("#links-prev").disabled = page.skip === 0;
  $("#links-next").disabled = to >= page.total;

  $("#stat-total").textContent = page.total;
  $("#stat-clicks").textContent = page.items.reduce((sum, l) => sum + l.clicks, 0);
  $("#stat-active").textContent = page.items.filter(
    (l) => l.is_active && !l.is_expired
  ).length;
}

async function loadLinks() {
  try {
    const page = await api(`${API}/links?skip=${linksSkip}&limit=${PAGE_SIZE}`);
    // If the current page became empty (e.g. after deleting), step back.
    if (page.items.length === 0 && linksSkip > 0) {
      linksSkip = Math.max(0, linksSkip - PAGE_SIZE);
      return loadLinks();
    }
    renderLinks(page);
  } catch (e) {
    toast(e.message, true);
  }
}

$("#link-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const submit = event.submitter;
  const payload = { target_url: $("#target_url").value.trim() };
  const code = $("#custom_code").value.trim();
  if (code) payload.custom_code = code;
  const expires = $("#expires_at").value;
  if (expires) payload.expires_at = new Date(expires).toISOString();

  submit.disabled = true;
  try {
    const link = await api(`${API}/links`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    const a = $("#result-url");
    a.href = link.short_url;
    a.textContent = link.short_url;
    $("#link-result").hidden = false;
    event.target.reset();
    linksSkip = 0;
    await loadLinks();
    toast("Đã tạo link rút gọn!");
  } catch (e) {
    toast(e.message, true);
  } finally {
    submit.disabled = false;
  }
});

$("#result-copy").addEventListener("click", () => copyText($("#result-url").textContent));

$("#links-body").addEventListener("click", async (event) => {
  const btn = event.target.closest("button[data-action]");
  if (!btn) return;
  const { action, code } = btn.dataset;
  try {
    if (action === "copy") {
      await copyText(btn.dataset.url);
    } else if (action === "toggle") {
      const nowActive = btn.dataset.active === "true";
      await api(`${API}/links/${encodeURIComponent(code)}`, {
        method: "PATCH",
        body: JSON.stringify({ is_active: !nowActive }),
      });
      toast(nowActive ? "Đã tắt link." : "Đã bật link.");
      await loadLinks();
    } else if (action === "delete") {
      if (!confirm(`Xóa link /r/${code}? Thao tác này không hoàn tác được.`)) return;
      await api(`${API}/links/${encodeURIComponent(code)}`, { method: "DELETE" });
      toast("Đã xóa link.");
      await loadLinks();
    }
  } catch (e) {
    toast(e.message, true);
  }
});

$("#links-refresh").addEventListener("click", loadLinks);
$("#links-prev").addEventListener("click", () => {
  linksSkip = Math.max(0, linksSkip - PAGE_SIZE);
  loadLinks();
});
$("#links-next").addEventListener("click", () => {
  linksSkip += PAGE_SIZE;
  loadLinks();
});

// Don't allow picking an expiry in the past.
function setMinExpiry() {
  const now = new Date();
  now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
  $("#expires_at").min = now.toISOString().slice(0, 16);
}

// ---------------------------------------------------------------- start

setMinExpiry();
checkHealth();
setInterval(checkHealth, 15000);
loadLinks();
