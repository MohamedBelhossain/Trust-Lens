import { useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { ArrowLeft, ArrowUpRight, CircleAlert, Clock3, ExternalLink, ShieldCheck } from "lucide-react";
import api, { getApiError } from "../services/api.js";
import RiskScore from "../components/RiskScore.jsx";
import FraudResults from "../components/FraudResults.jsx";
import SimilarImages from "../components/SimilarImages.jsx";
import ImageReuseMatches from "../components/ImageReuseMatches.jsx";
import { ErrorBanner, PageHeading, PageLoader, Panel } from "../components/ui.jsx";

const levelTone = (level) => ({ HIGH: "text-rose-200", MEDIUM: "text-amber-200", LOW: "text-teal-200", UNKNOWN: "text-slate-400" }[level] || "text-slate-400");

export default function Results() {
  const { id } = useParams();
  const location = useLocation();
  const [record, setRecord] = useState(location.state?.record || null);
  const [loading, setLoading] = useState(!location.state?.record);
  const [error, setError] = useState("");

  useEffect(() => {
    if (location.state?.record) { setRecord(location.state.record); setLoading(false); return; }
    api.get(`/analysis/${id}/`)
      .then(({ data }) => setRecord(data))
      .catch((reason) => setError(getApiError(reason)))
      .finally(() => setLoading(false));
  }, [id, location.state]);

  if (loading) return <PageLoader label="Loading scam review" />;
  const report = record?.report_data || record || {};
  const risk = report.risk_assessment || {};
  const evidence = report.source_evidence || {};
  const isImage = evidence.mode === "image";
  const urlRisk = report.url_risk || {};
  const sellerRisk = report.seller_risk || {};
  const listingUrl = record?.input_snapshot?.listing?.url || evidence.final_url || "";
  const checks = [
    { label: "Shop URL", level: urlRisk.level || "UNKNOWN", detail: urlRisk.indicators?.length ? `${urlRisk.indicators.length} URL signal(s)` : "No URL supplied" },
    { label: "Seller", level: sellerRisk.risk_level || "UNKNOWN", detail: sellerRisk.risk_indicators?.length ? `${sellerRisk.risk_indicators.length} seller signal(s)` : "No seller history supplied" },
    { label: "Price", level: report.price_anomaly?.is_anomaly == null ? "UNKNOWN" : report.price_anomaly.is_anomaly ? "HIGH" : "LOW", detail: report.price_anomaly?.reason || (report.price_anomaly?.anomaly_score == null ? "No price comparison" : "Price signal available") },
  ];

  return <div className="mx-auto max-w-6xl">
    <div className="mb-3 flex flex-wrap items-center justify-between gap-3"><Link to="/" className="inline-flex min-h-10 items-center gap-2 rounded-lg px-2 text-xs font-medium text-slate-400 transition hover:bg-white/[.04] hover:text-[#ffb17e]"><ArrowLeft size={15} />Back to scam checks</Link></div>
    <ErrorBanner>{error}</ErrorBanner>
    <PageHeading eyebrow={`Saved scam review · #${id}`} title={record?.product_title || evidence.domain || "Review results"} description={isImage ? "Where this image appears in the catalogue and in earlier reviews, and how much attention that deserves." : "Evidence and scam signals collected from the submitted shop page."} action={<div className="inline-flex items-center gap-2 rounded-full border border-white/[.08] bg-white/[.025] px-3 py-2 text-[10px] text-slate-400"><Clock3 size={13} />{record?.created_at ? new Date(record.created_at).toLocaleString() : "Just now"}</div>} />

    <div className="grid gap-4 lg:grid-cols-[.86fr_1.14fr]">
      <div className="space-y-4">
        <Panel className="overflow-hidden p-5 sm:p-6">
          <div className="flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[.16em] text-slate-400"><ShieldCheck size={14} className="text-teal-300" />Review priority</div>
          <div className="mt-4 flex flex-col items-center"><RiskScore score={risk.score ?? record?.risk_score} level={risk.level ?? record?.risk_level} /><p className="mt-3 max-w-xs text-center text-xs leading-5 text-slate-400">{risk.score_note || "This score prioritizes review. It is not a validated probability or proof of fraud."}</p></div>
          {risk.active_signals?.length > 0 && <div className="mt-5 flex flex-wrap justify-center gap-1.5">{risk.active_signals.map((item) => <span key={item} className="rounded-full bg-slate-800 px-2.5 py-1 text-[10px] text-slate-400">{item.replaceAll("_", " ")}</span>)}</div>}
        </Panel>
        <FraudResults prediction={report.fraud_prediction || record?.fraud_prediction} probability={report.classification_probability ?? record?.classification_probability} calibrated={report.probability_calibrated ?? record?.probability_calibrated} />
        <SimilarImages imageAnalysis={report.image_analysis} />
      </div>

      <div className="space-y-4">
        <Panel className="p-5 sm:p-6">
          <div className="flex flex-wrap items-start justify-between gap-3"><div><div className="text-[10px] font-semibold uppercase tracking-[.16em] text-teal-200">Evidence collected</div><h2 className="mt-1 text-base font-semibold text-slate-100">{isImage ? "Image check" : "Shop page check"}</h2><p className="mt-1 text-xs text-slate-400">{isImage ? "Perceptual hash and visual embedding compared with the catalogue and earlier reviews" : "Page details observed at the time of this scan"}</p></div>{listingUrl && <a href={listingUrl} target="_blank" rel="noreferrer" className="inline-flex min-h-10 items-center gap-1.5 rounded-lg border border-slate-800 px-3 text-xs font-medium text-slate-300 transition hover:border-teal-300 hover:text-teal-200">Open page <ExternalLink size={13} /></a>}</div>
          {isImage ? <div className="mt-5 grid gap-2 sm:grid-cols-2">{[["Images compared", evidence.known_flagged_images_compared ?? 0], ["Same-image matches", evidence.same_image_matches ?? evidence.known_flagged_image_matches ?? 0], ["Best visual similarity", report.image_analysis?.image_similarity_score == null ? "No reference" : `${Math.round(report.image_analysis.image_similarity_score * 100)}%`], ["Data handling", "Image not stored"]].map(([label, value]) => <div key={label} className="rounded-xl border border-slate-800 bg-slate-900 px-3.5 py-3"><div className="text-[9px] font-semibold uppercase tracking-widest text-slate-400">{label}</div><div className="mt-1.5 text-sm font-semibold text-slate-200">{value}</div></div>)}</div> : <div className="mt-5 grid gap-2 sm:grid-cols-2">{[["Domain", evidence.domain || "Not found"], ["Product", evidence.product_title || evidence.page_title || "Not found"], ["Price", evidence.price == null ? "Not found" : `${evidence.currency || ""} ${evidence.price}`.trim()], ["Main image", evidence.image_fingerprint ? "Fingerprint created" : "Not found"]].map(([label, value]) => <div key={label} className="rounded-xl border border-slate-800 bg-slate-900 px-3.5 py-3"><div className="text-[9px] font-semibold uppercase tracking-widest text-slate-400">{label}</div><div className="mt-1.5 truncate text-sm font-semibold text-slate-200">{value}</div></div>)}</div>}
          {(evidence.limitations || evidence.not_observed)?.length > 0 && <div className="mt-4 rounded-xl border border-amber-300/15 bg-amber-300/[.05] p-3.5"><div className="flex items-center gap-2 text-xs font-semibold text-amber-200"><CircleAlert size={14} />Limits of this check</div><ul className="mt-2 space-y-1.5">{(evidence.limitations || evidence.not_observed).map((item) => <li key={item} className="text-[11px] leading-5 text-amber-100/70">{item}</li>)}</ul></div>}
        </Panel>

        <ImageReuseMatches reuse={report.image_reuse} />

        <Panel className="p-5 sm:p-6"><div className="mb-4"><h2 className="text-base font-semibold text-slate-100">Other scam signals</h2><p className="mt-1 text-xs text-slate-400">Unknown means TRUSTLENS did not have enough data to check that area.</p></div><div className="grid gap-2 sm:grid-cols-3">{checks.map((item) => <div key={item.label} className="rounded-xl border border-slate-800 bg-[#10171e] p-3.5"><div className="text-[9px] font-semibold uppercase tracking-widest text-slate-400">{item.label}</div><div className={`mt-2 text-sm font-bold ${levelTone(item.level)}`}>{item.level}</div><div className="mt-1 line-clamp-2 text-[10px] leading-4 text-slate-400">{item.detail}</div></div>)}</div></Panel>

        <Panel className="p-5 sm:p-6"><div className="flex items-start justify-between gap-4"><div><h2 className="text-base font-semibold text-slate-100">Why this needs attention</h2><p className="mt-1 text-xs text-slate-400">Signals are prompts to verify the shop, not a fraud verdict.</p></div><ArrowUpRight size={16} className="shrink-0 text-slate-400" /></div>{report.explanations?.length ? <ul className="mt-4 space-y-3">{report.explanations.map((item, index) => <li key={`${index}-${item}`} className="flex gap-3 text-sm leading-6 text-slate-300"><CircleAlert size={16} className="mt-1 shrink-0 text-[#f49a66]" /><span>{item}</span></li>)}</ul> : <p className="mt-4 rounded-xl bg-slate-900 p-3 text-sm leading-6 text-slate-400">No additional explanation was returned. Review the available evidence and missing checks above.</p>}</Panel>
      </div>
    </div>
  </div>;
}
