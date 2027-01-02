/** Popup: read the page, send its image to TRUSTLENS, show the verdict. */
const $ = (id) => document.getElementById(id);
const DEFAULTS = { apiUrl: "http://127.0.0.1:8000/api", appUrl: "http://localhost:5173", token: "" };
let pageData = null;

function setMessage(text, tone = "error") {
  $("message").textContent = text || "";
  $("message").style.color = tone === "error" ? "#fca5a5" : "#7c8b9c";
}

async function settings() {
  return new Promise((resolve) => chrome.storage.local.get(DEFAULTS, resolve));
}

/** The page the user is looking at: the active http(s) tab, not this popup. */
async function targetTab() {
  const tabs = await chrome.tabs.query({ currentWindow: true });
  const web = tabs.filter((tab) => /^https?:/i.test(tab.url || ""));
  return web.find((tab) => tab.active) || web[web.length - 1] || null;
}

function renderPage(data) {
  $("page-status").hidden = true;
  $("page-detail").hidden = false;
  $("page-title").textContent = data.title || "Untitled page";
  const price = data.price ? `${data.price} ${data.currency || ""}`.trim() : "no price found";
  $("page-meta").textContent = `${data.domain} · ${price}${data.image_url ? "" : " · no image found"}`;
  if (data.image_url) {
    $("page-image").src = data.image_url;
    $("page-image").hidden = false;
  } else {
    $("page-image").hidden = true;
  }
}

function renderVerdict(report) {
  const risk = report.report_data?.risk_assessment || {};
  const reuse = report.report_data?.image_reuse || {};
  const level = risk.level || report.risk_level || "UNKNOWN";
  $("verdict").hidden = false;
  $("level").textContent = level;
  $("level").className = `level ${level}`;
  $("score").textContent = risk.score != null ? `priority ${risk.score}/100` : "";
  $("sentence").textContent = reuse.sentence || "The review was saved.";

  const list = $("matches");
  list.innerHTML = "";
  for (const match of (reuse.matches || []).slice(0, 4)) {
    const item = document.createElement("li");
    if (match.image_url) {
      const image = document.createElement("img");
      image.src = match.image_url;
      image.alt = "";
      item.append(image);
    }
    const name = document.createElement("span");
    name.className = "name";
    name.textContent = match.title || "Match";
    const tag = document.createElement("span");
    tag.className = "tag";
    tag.textContent = match.same_image ? "same image" : `similar ${Math.round((match.similarity || 0) * 100)}%`;
    item.append(name, tag);
    list.append(item);
  }

  const config = window.__settings;
  if (config?.appUrl && report.id) {
    $("report").href = `${config.appUrl.replace(/\/+$/, "")}/analysis/${report.id}`;
    $("report").hidden = false;
  }
}

async function check() {
  if (!pageData) return;
  setMessage("");
  const config = await settings();
  if (!config.token) {
    setMessage("Add your TRUSTLENS API token in the settings first.");
    $("settings").hidden = false;
    return;
  }
  if (!pageData.image_url) {
    setMessage("This page shows no product image to compare.");
    return;
  }

  $("check").disabled = true;
  setMessage("Sending the image to TRUSTLENS…", "info");
  try {
    const imageResponse = await fetch(pageData.image_url);
    if (!imageResponse.ok) throw new Error("The page image could not be downloaded.");
    const blob = await imageResponse.blob();
    if (blob.size > 10 * 1024 * 1024) throw new Error("That image is larger than 10 MB.");

    const body = new FormData();
    body.append("image", blob, "page-image");
    const response = await fetch(`${config.apiUrl.replace(/\/+$/, "")}/analysis/scan-image/`, {
      method: "POST",
      headers: { Authorization: `Token ${config.token}` },
      body,
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(payload.error || payload.image?.[0] || `TRUSTLENS answered ${response.status}.`);
    }
    window.__settings = config;
    renderVerdict(payload);
    setMessage("", "info");
    const tab = await targetTab();
    if (tab?.id != null) {
      chrome.runtime.sendMessage({
        type: "TRUSTLENS_VERDICT",
        level: payload.report_data?.risk_assessment?.level || payload.risk_level,
        score: payload.report_data?.risk_assessment?.score ?? payload.risk_score,
      }).catch(() => {});
    }
  } catch (error) {
    setMessage(error.message || "The check could not be completed.");
  } finally {
    $("check").disabled = false;
  }
}

async function init() {
  const config = await settings();
  window.__settings = config;
  $("apiUrl").value = config.apiUrl;
  $("appUrl").value = config.appUrl;
  $("token").value = config.token;

  $("settings-toggle").addEventListener("click", () => {
    const panel = $("settings");
    panel.hidden = !panel.hidden;
    $("settings-toggle").setAttribute("aria-expanded", String(!panel.hidden));
  });

  $("save").addEventListener("click", async () => {
    const next = {
      apiUrl: $("apiUrl").value.trim() || DEFAULTS.apiUrl,
      appUrl: $("appUrl").value.trim() || DEFAULTS.appUrl,
      token: $("token").value.trim(),
    };
    await chrome.storage.local.set(next);
    window.__settings = next;
    setMessage("Settings saved.", "info");
    $("settings").hidden = true;
  });

  $("check").addEventListener("click", check);

  try {
    const tab = await targetTab();
    if (!tab) throw new Error("Open a product page in this window first.");
    const response = await chrome.tabs.sendMessage(tab.id, { type: "TRUSTLENS_EXTRACT" });
    if (!response?.ok) throw new Error(response?.error || "This page could not be read.");
    pageData = response.data;
    renderPage(pageData);
    $("check").disabled = false;
  } catch (error) {
    $("page-status").textContent = error.message || "This page could not be read.";
  }
}

init();
