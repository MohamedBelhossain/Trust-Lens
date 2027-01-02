import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowDown, ArrowRight, ArrowUpRight, Camera, Check, CheckCircle2, Clock3, FileImage, Globe2, ImageUp, LoaderCircle, ScanEye, ShieldAlert, Sparkles } from "lucide-react";
import api, { getApiError, listFromResponse } from "../services/api.js";
import { normaliseLink, takePendingLink } from "../services/pendingLink.js";
import { ErrorBanner } from "../components/ui.jsx";
import TrustlensScene from "../components/TrustlensScene.jsx";

const riskStyle = {
  HIGH: "border-rose-300/20 bg-rose-400/[.09] text-rose-200",
  MEDIUM: "border-amber-300/20 bg-amber-300/[.08] text-amber-200",
  LOW: "border-teal-200/20 bg-teal-300/[.07] text-teal-200",
  UNKNOWN: "border-white/10 bg-white/[.04] text-slate-300",
};

export default function Home() {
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

  // A link pasted on the landing page is picked up here, once the account is confirmed.
  useEffect(() => {
    const pending = takePendingLink();
    if (pending) { setMode("url"); setUrl(pending); }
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

  async function checkUrl(event) {
    event.preventDefault();
    const target = normaliseLink(url);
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
    <div className="overflow-hidden bg-[#05080d]">
      <section className="trustlens-hero relative isolate flex min-h-[100svh] flex-col justify-center overflow-hidden px-4 pb-12 pt-28 sm:px-8 sm:pb-14 sm:pt-32">
        <TrustlensScene />
        <div className="pointer-events-none absolute inset-0 bg-[linear-gradient(180deg,rgba(5,8,13,.28)_0%,rgba(5,8,13,.06)_38%,rgba(5,8,13,.25)_64%,#05080d_100%)]" />
        <div className="pointer-events-none absolute inset-0 opacity-30 [background:radial-gradient(ellipse_at_center,transparent_10%,#05080d_100%)]" />

        <div className="relative z-10 mx-auto w-full max-w-[1080px] text-center">
          <div className="hero-rise inline-flex items-center gap-2 rounded-full border border-white/[.13] bg-[#07101c]/45 px-3.5 py-2 text-[9px] font-medium uppercase tracking-[.23em] text-slate-300 backdrop-blur-md sm:text-[10px]">
            <span className="relative flex size-1.5"><span className="absolute inline-flex size-full animate-ping rounded-full bg-teal-300 opacity-50" /><span className="relative inline-flex size-1.5 rounded-full bg-teal-200" /></span>
            A clearer view of online shops
          </div>
          <h1 className="hero-rise hero-rise-delay mt-6 text-[clamp(2.8rem,9.3vw,8.7rem)] font-semibold leading-[.88] tracking-[-.085em] text-white [text-shadow:0_4px_42px_rgba(0,0,0,.3)]">
            LOOK CLOSER<span className="text-[#f49a66]">.</span>
          </h1>
          <p className="hero-rise hero-rise-delay-2 mx-auto mt-5 max-w-xl text-[13px] leading-6 text-slate-200/80 sm:mt-6 sm:text-[15px] sm:leading-7">
            Before you pay, put the shop link or listing image under the lens.
            <span className="hidden sm:inline"> See the signals. Keep the decision yours.</span>
          </p>

          <div className="hero-rise hero-rise-delay-3 mx-auto mt-7 max-w-[830px] overflow-hidden rounded-[22px] border border-white/[.17] bg-[#070d17]/65 text-left shadow-[0_28px_100px_rgba(0,0,0,.42)] backdrop-blur-2xl sm:mt-9 sm:rounded-[26px]">
            <div className="flex items-center justify-between border-b border-white/[.09] px-3 py-2.5 sm:px-5 sm:py-3">
              <div className="flex items-center gap-1 rounded-full border border-white/[.08] bg-black/20 p-1" role="tablist" aria-label="Choose what to check">
                <button type="button" role="tab" aria-selected={mode === "url"} onClick={() => { setMode("url"); setError(""); }} className={`inline-flex min-h-9 items-center gap-2 rounded-full px-3.5 text-[11px] font-medium transition sm:px-4 ${mode === "url" ? "bg-white text-[#09111b] shadow-lg" : "text-slate-400 hover:text-white"}`}><Globe2 size={14} />Shop URL</button>
                <button type="button" role="tab" aria-selected={mode === "image"} onClick={() => { setMode("image"); setError(""); }} className={`inline-flex min-h-9 items-center gap-2 rounded-full px-3.5 text-[11px] font-medium transition sm:px-4 ${mode === "image" ? "bg-white text-[#09111b] shadow-lg" : "text-slate-400 hover:text-white"}`}><ImageUp size={14} />Image</button>
              </div>
              <div className="hidden items-center gap-1.5 text-[9px] uppercase tracking-[.18em] text-slate-500 sm:flex"><ScanEye size={13} /> Private review</div>
            </div>

            {mode === "url" ? <form onSubmit={checkUrl} className="p-3 sm:p-4">
              <label htmlFor="shop-url" className="sr-only">Paste a shop or product URL</label>
              <div className="flex items-center gap-2 rounded-[16px] border border-white/[.1] bg-[#111b29]/75 p-1.5 pl-3.5 transition focus-within:border-sky-200/40 focus-within:bg-[#111b29] sm:gap-3 sm:p-2 sm:pl-4">
                <Globe2 size={17} className="shrink-0 text-slate-500" />
                <input id="shop-url" type="url" inputMode="url" autoComplete="url" required value={url} onChange={(event) => setUrl(event.target.value)} placeholder="Paste a shop or product link" className="min-h-11 min-w-0 flex-1 bg-transparent text-[13px] text-white outline-none placeholder:text-slate-500 sm:text-sm" />
                <button disabled={checking} className="inline-flex min-h-11 shrink-0 items-center justify-center gap-2 rounded-[12px] bg-[#f49a66] px-3.5 text-[11px] font-semibold text-[#21130e] transition hover:bg-[#ffb17e] disabled:cursor-wait disabled:opacity-65 sm:px-5 sm:text-xs">{checking ? <><LoaderCircle size={15} className="animate-spin" /><span className="hidden sm:inline">Checking</span></> : <><span>Check link</span><ArrowRight size={15} /></>}</button>
              </div>
              <div className="flex items-center justify-between gap-3 px-1 pt-3 text-[9px] text-slate-500 sm:text-[10px]"><span>We review available page and URL risk signals.</span><span className="hidden sm:inline">No checkout access</span></div>
            </form> : <form onSubmit={checkImage} className="p-3 sm:p-4">
              <label
                htmlFor="scam-image"
                onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
                onDragLeave={() => setDragging(false)}
                onDrop={(event) => { event.preventDefault(); setDragging(false); selectImage(event.dataTransfer.files?.[0]); }}
                className={`group flex min-h-[68px] cursor-pointer items-center gap-3 rounded-[16px] border border-dashed px-3.5 py-2.5 transition sm:min-h-[72px] sm:px-4 ${dragging ? "border-teal-200/60 bg-teal-200/[.08]" : image ? "border-teal-200/30 bg-teal-200/[.04]" : "border-white/[.14] bg-[#111b29]/75 hover:border-white/30 hover:bg-[#111b29]"}`}
              >
                <input id="scam-image" type="file" accept="image/jpeg,image/png,image/webp" className="sr-only" onChange={(event) => { selectImage(event.target.files?.[0]); event.target.value = ""; }} />
                {preview ? <img src={preview} alt="Selected screenshot or listing" className="size-11 rounded-lg object-cover" /> : <span className="grid size-10 shrink-0 place-items-center rounded-xl border border-white/10 bg-white/[.05] text-slate-300"><Camera size={17} /></span>}
                <span className="min-w-0 flex-1"><span className="block truncate text-xs font-medium text-slate-100">{image ? image.name : "Drop a screenshot or choose an image"}</span><span className="mt-1 block text-[10px] text-slate-500">JPG, PNG, WebP · up to 10 MB</span></span>
                {image && <CheckCircle2 size={17} className="shrink-0 text-teal-200" />}
                <span className="hidden min-h-9 items-center gap-1.5 rounded-lg border border-white/[.12] px-3 text-[10px] font-medium text-slate-300 transition group-hover:border-white/25 sm:inline-flex"><ImageUp size={13} />Browse</span>
              </label>
              {preview && <div className="mt-2.5 flex justify-end"><button type="button" onClick={() => setImage(null)} className="px-2 py-1 text-[10px] text-slate-400 hover:text-white">Remove image</button></div>}
              <div className="mt-3 flex items-center justify-between gap-3"><span className="text-[9px] text-slate-500 sm:text-[10px]">Image checks look for known visual reuse signals.</span><button disabled={checking || !image} className="inline-flex min-h-10 shrink-0 items-center justify-center gap-2 rounded-[12px] bg-[#f49a66] px-3.5 text-[11px] font-semibold text-[#21130e] transition hover:bg-[#ffb17e] disabled:cursor-not-allowed disabled:opacity-45 sm:px-5">{checking ? <><LoaderCircle size={15} className="animate-spin" /><span>Checking</span></> : <><span>Check image</span><ArrowRight size={15} /></>}</button></div>
            </form>}
            {checking && <div className="px-3 pb-1 sm:px-4"><ol className="space-y-1.5 rounded-xl border border-white/[.08] bg-white/[.02] px-3 py-2.5 text-[11px] text-slate-400">
              {["Checking the link or image", "Comparing it with the catalogue and earlier reports", "Writing the report"].map((label, index) => <li key={label} className={`flex items-center gap-2 ${index > step ? "opacity-45" : ""}`}><span className={`grid size-4 place-items-center rounded-full border text-[8px] ${index < step ? "border-teal-300/40 bg-teal-300/15 text-teal-200" : index === step ? "border-[#f49a66]/50 text-[#f49a66]" : "border-white/15 text-slate-500"}`}>{index < step ? "✓" : index + 1}</span>{label}</li>)}
            </ol></div>}
            <div className="px-3 pb-3 sm:px-4"><ErrorBanner>{error}</ErrorBanner></div>
          </div>

          <div className="hero-rise hero-rise-delay-4 mt-5 flex flex-wrap items-center justify-center gap-x-5 gap-y-2 text-[9px] uppercase tracking-[.13em] text-slate-300/65 sm:mt-6 sm:gap-x-7 sm:text-[10px]">
            <span className="inline-flex items-center gap-1.5"><Check size={12} className="text-teal-200" />Evidence led</span>
            <span className="inline-flex items-center gap-1.5"><Check size={12} className="text-teal-200" />URL or image</span>
            <span className="inline-flex items-center gap-1.5"><Check size={12} className="text-teal-200" />Uncertain means unknown</span>
          </div>
        </div>

        <a href="#your-reviews" className="absolute bottom-5 left-1/2 z-10 hidden -translate-x-1/2 flex-col items-center gap-2 text-[8px] uppercase tracking-[.22em] text-white/40 transition hover:text-white/80 sm:flex"><span>Explore TRUSTLENS</span><ArrowDown size={13} /></a>
      </section>

      <section id="your-reviews" className="relative mx-auto max-w-[1200px] px-4 pb-20 pt-12 sm:px-8 sm:pt-16 lg:px-12">
        <div className="mb-7 flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
          <div><div className="mb-2 text-[9px] font-semibold uppercase tracking-[.23em] text-[#f49a66]">Your TRUSTLENS workspace</div><h2 className="text-2xl font-medium tracking-[-.045em] text-white sm:text-3xl">Keep a clear record.</h2><p className="mt-2 max-w-lg text-xs leading-5 text-slate-400 sm:text-sm">Every review keeps its signals and uncertainty together, so you can revisit what you checked.</p></div>
          <div className="flex items-center gap-2"><span className="grid size-9 place-items-center rounded-full border border-white/10 bg-white/[.04] text-slate-300"><Clock3 size={15} /></span><span className="text-[11px] text-slate-400"><strong className="font-semibold text-white">{count}</strong> saved {count === 1 ? "review" : "reviews"}</span><Link to="/history" className="ml-2 inline-flex min-h-9 items-center gap-1 rounded-full border border-white/10 px-3 text-[10px] text-slate-300 transition hover:border-white/20 hover:text-white">History <ArrowUpRight size={13} /></Link></div>
        </div>

        <div className="grid gap-4 lg:grid-cols-[1.4fr_.8fr]">
          <div className="overflow-hidden rounded-[20px] border border-white/[.09] bg-white/[.025]">
            <div className="flex items-center justify-between border-b border-white/[.07] px-4 py-3.5 sm:px-5"><div className="flex items-center gap-2 text-xs font-medium text-slate-200"><span className="size-1.5 rounded-full bg-teal-200" />Recent checks</div><Link to="/history" className="text-[10px] text-slate-500 transition hover:text-white">View all</Link></div>
            {reports.length ? <div className="divide-y divide-white/[.06]">{reports.map((report) => <Link key={report.id} to={`/analysis/${report.id}`} className="group flex min-h-[68px] items-center gap-3 px-4 py-3 transition hover:bg-white/[.035] sm:px-5"><span className={`grid size-9 shrink-0 place-items-center rounded-xl border ${report.risk_level === "HIGH" ? "border-rose-300/20 bg-rose-400/[.08] text-rose-200" : "border-white/10 bg-white/[.04] text-slate-400"}`}>{report.risk_level === "HIGH" ? <ShieldAlert size={15} /> : <ScanEye size={15} />}</span><span className="min-w-0 flex-1"><span className="block truncate text-xs font-medium text-slate-200 group-hover:text-white">{report.product_title || report.product_id || `Review #${report.id}`}</span><span className="mt-1 block text-[9px] text-slate-500">{new Date(report.created_at).toLocaleString()}</span></span><span className={`rounded-full border px-2.5 py-1 text-[8px] font-semibold tracking-[.1em] ${riskStyle[report.risk_level] || riskStyle.UNKNOWN}`}>{report.risk_level || "UNKNOWN"}</span><ArrowUpRight size={13} className="text-slate-600 transition group-hover:text-white" /></Link>)}</div> : <div className="px-5 py-9 text-center"><span className="mx-auto grid size-10 place-items-center rounded-full border border-white/10 bg-white/[.03] text-slate-500"><FileImage size={16} /></span><p className="mt-3 text-xs font-medium text-slate-300">{loading ? "Loading your recent checks…" : historyError ? "Recent checks are unavailable right now." : "Your first review goes here."}</p><p className="mt-1 text-[10px] text-slate-500">{historyError ? "You can still start a new check above." : "Check a shop URL or listing image above."}</p></div>}
          </div>

          <Link to="/analyze" className="group flex min-h-[150px] flex-col justify-between rounded-[20px] border border-white/[.09] bg-[linear-gradient(145deg,rgba(244,154,102,.09),rgba(255,255,255,.02)_55%)] p-5 transition hover:border-[#f49a66]/25 hover:bg-white/[.045]"><span className="flex size-10 items-center justify-center rounded-xl border border-[#f49a66]/15 bg-[#f49a66]/[.06] text-[#f49a66]"><Sparkles size={17} /></span><span><span className="block text-sm font-medium text-slate-100">Need a deeper review?</span><span className="mt-1 block max-w-xs text-[11px] leading-5 text-slate-400">Add seller history, price context, and observed shop signals to one report.</span></span><span className="flex items-center gap-1 text-[10px] font-medium text-[#f49a66]">Open full review <ArrowRight size={13} className="transition group-hover:translate-x-0.5" /></span></Link>
        </div>
        <div className="mt-5 flex items-start gap-2.5 rounded-xl border border-white/[.07] bg-white/[.02] px-4 py-3 text-[10px] leading-5 text-slate-500"><ScanEye size={13} className="mt-0.5 shrink-0 text-slate-400" />Risk levels are screening signals, not proof of fraud. A new image without a known match cannot be confirmed safe from pixels alone.</div>
      </section>
    </div>
  );
}
