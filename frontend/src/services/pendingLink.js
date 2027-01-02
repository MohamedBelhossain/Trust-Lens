/** The link a visitor pasted before creating an account, kept until the check runs. */
const KEY = "trustlens.pendingUrl";

export function normaliseLink(value) {
  const raw = String(value || "").trim();
  if (!raw) return "";
  const withScheme = /^https?:\/\//i.test(raw) ? raw : `https://${raw.replace(/^\/+/, "")}`;
  try {
    const parsed = new URL(withScheme);
    if (!parsed.hostname.includes(".")) return "";
    if (!["http:", "https:"].includes(parsed.protocol)) return "";
    return parsed.href;
  } catch {
    return "";
  }
}

export function rememberPendingLink(link) {
  try { localStorage.setItem(KEY, link); } catch { /* storage unavailable */ }
}

export function takePendingLink() {
  try {
    const value = localStorage.getItem(KEY) || "";
    if (value) localStorage.removeItem(KEY);
    return value;
  } catch {
    return "";
  }
}

export function peekPendingLink() {
  try { return localStorage.getItem(KEY) || ""; } catch { return ""; }
}
