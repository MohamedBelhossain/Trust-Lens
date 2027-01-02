import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowUpRight, Clock3, Search } from "lucide-react";
import api, { getApiError, listFromResponse } from "../services/api.js";
import { EmptyState, ErrorBanner, PageHeading, PageLoader, Panel } from "../components/ui.jsx";

const tone = (level) => level === "HIGH" ? "bg-rose-400/10 text-rose-200" : level === "MEDIUM" ? "bg-amber-400/10 text-amber-200" : level === "LOW" ? "bg-teal-300/10 text-teal-200" : "bg-white/[.05] text-slate-300";

export default function History() {
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [nextPage, setNextPage] = useState(null);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");

  useEffect(() => {
    api.get("/analysis/history/")
      .then(({ data }) => { setReports(listFromResponse(data)); setNextPage(data.next || null); })
      .catch((reason) => setError(getApiError(reason)))
      .finally(() => setLoading(false));
  }, []);

  async function loadMore() {
    if (!nextPage || loadingMore) return;
    setLoadingMore(true);
    try {
      const { data } = await api.get(nextPage);
      setReports((current) => [...current, ...listFromResponse(data)]);
      setNextPage(data.next || null);
    } catch (reason) { setError(getApiError(reason)); }
    finally { setLoadingMore(false); }
  }

  if (loading) return <PageLoader label="Loading analysis history" />;
  const filtered = reports.filter((item) => `${item.product_title} ${item.product_id} ${item.seller_id}`.toLowerCase().includes(query.toLowerCase()));

  return <>
    <PageHeading eyebrow="Saved reports" title="Your review history" description="Reopen past shop checks and see the evidence recorded at the time." action={<Link to="/analyze" className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-[#f49a66] px-4 text-xs font-semibold text-[#21130e] transition hover:bg-[#ffb17e]">Full review <ArrowUpRight size={14} /></Link>} />
    <ErrorBanner>{error}</ErrorBanner>
    <Panel className="overflow-hidden">
      <div className="flex flex-col gap-3 border-b border-slate-800 p-4 sm:flex-row sm:items-center sm:justify-between sm:px-5">
        <div className="flex items-center gap-2 text-sm font-medium text-slate-200"><Clock3 size={16} className="text-teal-300" />Your reports <span className="text-xs text-slate-400">({reports.length})</span></div>
        <label className="relative block sm:w-64"><Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" /><input className="field py-2 pl-9 text-xs" placeholder="Search checks or sellers" value={query} onChange={(event) => setQuery(event.target.value)} /></label>
      </div>
      {filtered.length ? <div className="divide-y divide-slate-800/70">
        <div className="hidden grid-cols-[1.5fr_1fr_.8fr_.7fr_.7fr] gap-4 px-5 py-3 text-[10px] font-bold uppercase tracking-widest text-slate-400 md:grid"><span>Listing</span><span>Seller</span><span>Classifier</span><span>Priority</span><span>Date</span></div>
        {filtered.map((item) => <Link key={item.id} to={`/analysis/${item.id}`} className="grid gap-3 px-4 py-4 transition hover:bg-white/[.035] md:grid-cols-[1.5fr_1fr_.8fr_.7fr_.7fr] md:items-center md:gap-4 md:px-5">
          <div className="min-w-0"><div className="truncate text-sm font-medium text-slate-200">{item.product_title || "Untitled product"}</div><div className="mt-1 text-[11px] text-slate-400">{item.product_id?.startsWith("image-review") ? "Image review" : item.product_id} · #{item.id}</div></div>
          <div className="text-xs text-slate-400">Seller {item.seller_id || "not supplied"}</div>
          <div className="text-xs text-slate-400">{item.fraud_prediction || "Not evaluated"}</div>
          <div className="flex items-center gap-2"><span className={`rounded-md px-2 py-1 text-[10px] font-bold ${tone(item.risk_level)}`}>{item.risk_level}</span><span className="text-xs font-semibold text-slate-100">{item.risk_score ?? "—"}</span></div>
          <div className="flex items-center justify-between text-xs text-slate-400 md:justify-start">{new Date(item.created_at).toLocaleDateString()}<ArrowUpRight size={14} className="text-slate-400" /></div>
        </Link>)}
      </div> : <EmptyState title={query ? "No matching reports" : "History is empty"} description={query ? "Try another product or seller identifier." : "Your completed analyses will be saved here."} />}
      {nextPage && !query && <div className="border-t border-slate-800 p-4 text-center"><button disabled={loadingMore} onClick={loadMore} className="rounded-lg border border-white/10 px-4 py-2 text-xs font-medium text-slate-300 transition hover:border-[#f49a66]/35 hover:text-[#ffb17e] disabled:opacity-50">{loadingMore ? "Loading…" : "Load more reports"}</button></div>}
    </Panel>
  </>;
}
