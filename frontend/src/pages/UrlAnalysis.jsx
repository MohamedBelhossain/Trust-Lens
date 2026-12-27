import { useState } from "react";
import { ExternalLink, Globe2, LockKeyhole, Search } from "lucide-react";
import api, { getApiError } from "../services/api.js";
import { ErrorBanner, Field, PageHeading, Panel, SubmitButton } from "../components/ui.jsx";

export default function UrlAnalysis() {
  const [url, setUrl] = useState("");
  const [domainAge, setDomainAge] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event) {
    event.preventDefault(); setLoading(true); setError(""); setResult(null);
    try {
      const { data } = await api.post("/analysis/url/", { url, domain_age_days: domainAge === "" ? null : Number(domainAge) });
      setResult(data);
    } catch (reason) { setError(getApiError(reason)); }
    finally { setLoading(false); }
  }

  const tone = result?.level === "HIGH" ? "text-rose-200" : result?.level === "MEDIUM" ? "text-amber-200" : "text-teal-300";
  return <>
    <PageHeading eyebrow="Offline URL indicators" title="Check a listing URL" description="Inspect URL structure without visiting the submitted destination or downloading any content." />
    <ErrorBanner>{error}</ErrorBanner>
    <div className="grid gap-5 lg:grid-cols-[1fr_.9fr]">
      <Panel className="p-5 sm:p-7">
        <div className="mb-5 flex items-start gap-3"><div className="rounded-xl bg-sky-300/10 p-2.5 text-sky-200"><Globe2 size={19} /></div><div><h2 className="font-semibold text-slate-100">URL and domain metadata</h2><p className="mt-1 text-xs leading-5 text-slate-400">Domain age is optional and must come from a source you trust.</p></div></div>
        <form onSubmit={submit} className="space-y-4">
          <Field label="Product URL" type="url" required placeholder="https://shop.example/product" value={url} onChange={(event) => setUrl(event.target.value)} />
          <Field label="Domain age (days)" type="number" min="0" step="1" placeholder="Optional" value={domainAge} onChange={(event) => setDomainAge(event.target.value)} />
          <SubmitButton loading={loading} className="w-full"><Search size={16} />Analyze URL structure</SubmitButton>
        </form>
        <div className="mt-5 flex gap-2 rounded-xl border border-amber-300/10 bg-amber-300/[.04] p-3 text-xs leading-5 text-amber-200/70"><LockKeyhole size={15} className="mt-0.5 shrink-0" />This check is offline. HTTPS is recorded as a feature and does not establish that a site is trustworthy.</div>
      </Panel>

      <Panel className="min-h-[330px] p-5 sm:p-7">
        {result ? <>
          <div className="flex items-center justify-between"><div><div className="text-xs text-slate-400">Heuristic URL risk</div><div className={`mt-1 text-3xl font-semibold ${tone}`}>{result.level}</div></div><div className="grid size-16 place-items-center rounded-2xl bg-slate-900/55 text-sky-200"><Globe2 size={25} /></div></div>
          <div className="mt-5 flex items-center justify-between rounded-xl bg-slate-900/45 p-4"><span className="text-sm text-slate-400">Indicator score</span><span className="text-2xl font-semibold text-slate-100">{result.score}<span className="text-sm text-slate-400">/100</span></span></div>
          <h3 className="mb-3 mt-6 text-xs font-semibold uppercase tracking-widest text-slate-400">URL indicators</h3>
          <ul className="space-y-2">{result.indicators.map((item) => <li key={item} className="rounded-lg border border-slate-800 bg-slate-900 px-3 py-2 text-sm text-slate-300">{item}</li>)}</ul>
          <div className="mt-5 grid grid-cols-2 gap-2 text-[11px] text-slate-400 sm:grid-cols-3">{Object.entries(result.features || {}).filter(([key]) => key !== "domain_age_days").slice(0, 6).map(([key, value]) => <div key={key} className="rounded-lg bg-slate-900 p-2">{key.replaceAll("_", " ")}<div className="mt-1 font-medium text-slate-300">{String(value)}</div></div>)}</div>
        </> : <div className="flex h-full min-h-[280px] flex-col items-center justify-center text-center"><div className="mb-4 grid size-14 place-items-center rounded-2xl bg-slate-800 text-teal-300"><ExternalLink size={22} /></div><h2 className="font-semibold text-slate-100">Offline URL review</h2><p className="mx-auto mt-2 max-w-sm text-sm leading-6 text-slate-400">Enter a URL to see its structural indicators. Nothing is fetched from the destination.</p></div>}
      </Panel>
    </div>
  </>;
}
