import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, ArrowUpRight, Camera, CheckCircle2, Globe2, ImageUp, X } from "lucide-react";
import api, { getApiError, listFromResponse } from "../services/api.js";
import { normaliseLink, takePendingLink } from "../services/pendingLink.js";
import { ErrorBanner, LevelChip, Skeleton } from "../components/ui.jsx";
import { useAuth } from "../context/AuthContext.jsx";

const steps = ["Reading the link or image", "Comparing it with the catalogue and earlier reports", "Writing the report"];

export default function Home() {
  const { user } = useAuth();
  const [mode, setMode] = useState("url");
  const [url, setUrl] = useState("");
  const [image, setImage] = useState(null);
  const [preview, setPreview] = useState("");
  const [reports, setReports] = useState([]);
  const [count, setCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [historyError, setHistoryError] = useState(false);
  const [checking, setChecking] = useState(false);
  const [step, setStep] = useState(0);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);
  const navigate = useNavigate();

  const pendingStarted = useRef(false);

  // A link pasted on the landing page is picked up here, once the account is
  // confirmed, and its check runs straight away as the landing page promised.
  useEffect(() => {
    if (pendingStarted.current) return;
    const pending = takePendingLink();
    if (!pending) return;
    pendingStarted.current = true;
    setMode("url");
    setUrl(pending);
    runUrlCheck(pending);
    // runUrlCheck is stable enough for this one-shot pickup.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    let active = true;
    api.get("/analysis/history/")
      .then(({ data }) => {
        if (!active) return;
        const rows = listFromResponse(data);
        setReports(rows.slice(0, 4));
        setCount(data.count ?? rows.length);
      })
      .catch(() => active && setHistoryError(true))
      .finally(() => active && setLoading(false));
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!checking) { setStep(0); return undefined; }
    const timer = setInterval(() => setStep((value) => Math.min(value + 1, 2)), 1400);
    return () => clearInterval(timer);
  }, [checking]);

  useEffect(() => {
    if (!image) { setPreview(""); return undefined; }
    const objectUrl = URL.createObjectURL(image);
    setPreview(objectUrl);
    return () => URL.revokeObjectURL(objectUrl);
  }, [image]);

  function selectImage(file) {
    setError("");
    if (!file) return setImage(null);
    if (!file.type.startsWith("image/")) { setImage(null); return setError("Choose an image file such as JPG, PNG, or WebP."); }
    if (file.size > 10 * 1024 * 1024) { setImage(null); return setError("Choose an image smaller than 10 MB."); }
    setImage(file);
  }

  async function runUrlCheck(rawUrl) {
    const target = normaliseLink(rawUrl);
    if (!target) { setError("Enter a shop or product link, for example shop.example/item."); return; }
    setUrl(target);
    setChecking(true);
    setError("");
    try {
      const { data } = await api.post("/analysis/scan/", { url: target });
      navigate(`/analysis/${data.id}`, { state: { record: data } });
    } catch (reason) { setError(getApiError(reason)); }
    finally { setChecking(false); }
  }

  function checkUrl(event) {
    event.preventDefault();
    runUrlCheck(url);
  }

  async function checkImage(event) {
    event.preventDefault();
    if (!image) return setError("Choose a screenshot or product image first.");
    setChecking(true);
    setError("");
    const body = new FormData();
    body.append("image", image);
    try {
      const { data } = await api.post("/analysis/scan-image/", body, { timeout: 90000 });
      navigate(`/analysis/${data.id}`, { state: { record: data } });
    } catch (reason) { setError(getApiError(reason)); }
    finally { setChecking(false); }
  }

  return (
    <div className="page pb-20 pt-10 sm:pt-14">
      <header className="rise">
        <div className="eyebrow">{(user?.name || user?.username || "You").split(" ")[0]} · your workspace</div>
        <h1 className="h1 mt-3 max-w-[22ch]">Check a shop before you pay.</h1>
        <p className="body-text measure mt-3">
          Paste a link or drop a screenshot. TRUSTLENS keeps the evidence, the reasons and the gaps in one report you can
          reopen later.
        </p>
      </header>

      {/* ── The check ─────────────────────────────────────────── */}
      <section className="rise rise-1 card mt-8 overflow-hidden">
        <div className="flex items-center gap-6 border-b border-[var(--color-line)] px-4 sm:px-6" role="tablist" aria-label="Choose what to check">
          {[
            { id: "url", label: "Shop link", icon: Globe2 },
            { id: "image", label: "Screenshot", icon: ImageUp },
          ].map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              role="tab"
              aria-selected={mode === id}
              onClick={() => { setMode(id); setError(""); }}
              className={`relative flex min-h-[56px] items-center gap-2 text-[0.9375rem] transition-colors ${
                mode === id ? "font-medium text-[var(--color-ink)]" : "text-[var(--color-ink-mute)] hover:text-[var(--color-ink)]"
              }`}
            >
              <Icon size={16} strokeWidth={1.7} />
              {label}
              <span className={`absolute inset-x-0 -bottom-px h-[2px] bg-[var(--color-accent)] transition-transform duration-200 ${mode === id ? "scale-x-100" : "scale-x-0"}`} />
            </button>
          ))}
        </div>

        {mode === "url" ? (
          <form onSubmit={checkUrl} className="p-4 sm:p-6">
            <label htmlFor="shop-url" className="field-label">Shop or product link</label>
            <div className="flex flex-col gap-2 sm:flex-row">
              <input
                id="shop-url"
                type="url"
                inputMode="url"
                autoComplete="url"
                required
                value={url}
                onChange={(event) => setUrl(event.target.value)}
                placeholder="shop.example/product"
                className="field flex-1"
              />
              <button disabled={checking} className="btn btn-primary shrink-0" type="submit">
                {checking ? <>Checking<span className="size-3.5 animate-spin rounded-full border-[1.5px] border-current border-t-transparent" /></> : <>Check link <ArrowRight size={16} strokeWidth={1.8} /></>}
              </button>
            </div>
            <p className="field-hint">We review the page and URL risk signals. TRUSTLENS never touches a checkout.</p>
          </form>
        ) : (
          <form onSubmit={checkImage} className="p-4 sm:p-6">
            <span className="field-label">Screenshot or product image</span>
            <label
              htmlFor="scam-image"
              onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
              onDragLeave={() => setDragging(false)}
              onDrop={(event) => { event.preventDefault(); setDragging(false); selectImage(event.dataTransfer.files?.[0]); }}
              className={`flex min-h-[92px] cursor-pointer items-center gap-4 rounded-[12px] border border-dashed px-4 py-3 transition-colors ${
                dragging
                  ? "border-[var(--color-accent)] bg-[var(--color-accent-soft)]"
                  : image
                    ? "border-[color-mix(in_srgb,var(--color-low)_40%,transparent)] bg-[var(--color-low-soft)]"
                    : "border-[var(--color-line-strong)] bg-[var(--color-paper)] hover:border-[var(--color-ink-faint)]"
              }`}
            >
              <input id="scam-image" type="file" accept="image/jpeg,image/png,image/webp" className="sr-only" onChange={(event) => { selectImage(event.target.files?.[0]); event.target.value = ""; }} />
              {preview ? (
                <img src={preview} alt="Selected screenshot or listing" width="52" height="52" className="size-[52px] rounded-[8px] border border-[var(--color-line)] object-cover" />
              ) : (
                <span className="grid size-[52px] shrink-0 place-items-center rounded-[10px] border border-[var(--color-line)] bg-[var(--color-surface)] text-[var(--color-ink-mute)]">
                  <Camera size={20} strokeWidth={1.6} />
                </span>
              )}
              <span className="min-w-0 flex-1">
                <span className="block truncate text-[0.9375rem] font-medium">{image ? image.name : "Drop an image here, or choose a file"}</span>
                <span className="micro mt-1 block">JPG, PNG or WebP · up to 10 MB</span>
              </span>
              {image && <CheckCircle2 size={18} strokeWidth={1.8} className="shrink-0 text-[var(--color-low)]" />}
            </label>
            <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
              <p className="micro">Image checks look for known visual reuse signals.</p>
              <div className="flex items-center gap-2">
                {image && (
                  <button type="button" onClick={() => setImage(null)} className="btn btn-ghost btn-sm">
                    <X size={14} strokeWidth={1.8} /> Remove
                  </button>
                )}
                <button disabled={checking || !image} className="btn btn-primary btn-sm !min-h-11" type="submit">
                  {checking ? <>Checking<span className="size-3.5 animate-spin rounded-full border-[1.5px] border-current border-t-transparent" /></> : <>Check image <ArrowRight size={15} strokeWidth={1.8} /></>}
                </button>
              </div>
            </div>
          </form>
        )}

        {checking && (
          <div className="border-t border-[var(--color-line)] bg-[var(--color-paper)] px-4 py-4 sm:px-6">
            <ol className="space-y-2">
              {steps.map((label, index) => (
                <li key={label} className={`flex items-center gap-2.5 text-[0.875rem] transition-opacity ${index > step ? "opacity-40" : "opacity-100"}`}>
                  <span className={`grid size-4 place-items-center rounded-full border text-[9px] ${index < step ? "border-[color-mix(in_srgb,var(--color-low)_45%,transparent)] bg-[var(--color-low-soft)] text-[var(--color-low)]" : index === step ? "border-[var(--color-accent)] text-[var(--color-accent)]" : "border-[var(--color-line-strong)] text-[var(--color-ink-faint)]"}`}>
                    {index < step ? "✓" : index + 1}
                  </span>
                  <span className={index === step ? "text-[var(--color-ink)]" : "text-[var(--color-ink-mute)]"}>{label}</span>
                </li>
              ))}
            </ol>
          </div>
        )}

        {error && <div className="border-t border-[var(--color-line)] p-4 sm:p-6"><ErrorBanner>{error}</ErrorBanner></div>}
      </section>

      {/* ── Recent checks ─────────────────────────────────────── */}
      <section className="mt-12 sm:mt-16">
        <div className="flex flex-wrap items-end justify-between gap-4 border-b border-[var(--color-line)] pb-4">
          <div>
            <h2 className="h2">Recent checks</h2>
            <p className="micro mt-1">
              {loading ? "Loading your reports…" : `${count} saved ${count === 1 ? "review" : "reviews"}`}
            </p>
          </div>
          <Link to="/history" className="btn btn-secondary btn-sm">
            All reports <ArrowUpRight size={14} strokeWidth={1.8} />
          </Link>
        </div>

        <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
          <div>
            {loading ? (
              <ul className="space-y-3">
                {[0, 1, 2].map((row) => (
                  <li key={row} className="flex items-center gap-4">
                    <Skeleton className="h-11 w-full" />
                  </li>
                ))}
              </ul>
            ) : reports.length ? (
              <ul className="divide-y divide-[var(--color-line)] border-y border-[var(--color-line)]">
                {reports.map((report) => (
                  <li key={report.id}>
                    <Link to={`/analysis/${report.id}`} className="group flex min-h-[72px] items-center gap-4 py-3.5 transition-colors">
                      <span className="grid size-9 shrink-0 place-items-center rounded-full border border-[var(--color-line)] bg-[var(--color-surface)]">
                        <span className={`num text-[0.8125rem] font-medium ${report.risk_level === "HIGH" ? "text-[var(--color-high)]" : report.risk_level === "MEDIUM" ? "text-[var(--color-mid)]" : report.risk_level === "LOW" ? "text-[var(--color-low)]" : "text-[var(--color-ink-faint)]"}`}>
                          {report.risk_score ?? "—"}
                        </span>
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className="block truncate text-[0.9375rem] font-medium group-hover:text-[var(--color-accent)]">
                          {report.product_title || report.product_id || `Review #${report.id}`}
                        </span>
                        <span className="micro mt-0.5 block">{new Date(report.created_at).toLocaleString()}</span>
                      </span>
                      <LevelChip level={report.risk_level || "UNKNOWN"} className="hidden sm:inline-flex" />
                      <ArrowUpRight size={15} strokeWidth={1.8} className="shrink-0 text-[var(--color-ink-faint)] transition-colors group-hover:text-[var(--color-ink)]" />
                    </Link>
                  </li>
                ))}
              </ul>
            ) : (
              <div className="rounded-[12px] border border-dashed border-[var(--color-line-strong)] px-5 py-10 text-center">
                <p className="text-[0.9375rem] font-medium">{historyError ? "Recent checks are unavailable right now." : "Your first report goes here."}</p>
                <p className="micro mt-1">{historyError ? "You can still start a new check above." : "Check a shop link or a screenshot above."}</p>
              </div>
            )}
          </div>

          <div className="space-y-4">
            <Link to="/analyze" className="card hover-lift block p-5">
              <div className="flex items-start justify-between gap-3">
                <h3 className="h3">Need a deeper review?</h3>
                <ArrowUpRight size={16} strokeWidth={1.8} className="mt-1 shrink-0 text-[var(--color-ink-faint)]" />
              </div>
              <p className="small mt-2">Add seller history, price context and observed shop signals to one report.</p>
              <span className="mt-4 inline-flex items-center gap-1.5 text-[0.875rem] font-medium text-[var(--color-accent)]">
                Open full review <ArrowRight size={14} strokeWidth={1.8} />
              </span>
            </Link>
            <p className="micro rounded-[12px] border border-[var(--color-line)] bg-[var(--color-surface)] px-4 py-3.5 leading-6">
              Risk levels are screening signals, not proof of fraud. A new image without a known match cannot be confirmed
              safe from pixels alone.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}
