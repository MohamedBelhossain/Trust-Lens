import { useEffect, useMemo, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { ArrowLeft, ArrowUpRight, Check, CircleAlert, Clock3, Copy, ExternalLink, ShieldCheck } from "lucide-react";
import api, { getApiError } from "../services/api.js";
import RiskScore from "../components/RiskScore.jsx";
import FraudResults from "../components/FraudResults.jsx";
import SimilarImages from "../components/SimilarImages.jsx";
import ImageReuseMatches from "../components/ImageReuseMatches.jsx";
import { ErrorBanner, PageHeading, PageLoader, Panel } from "../components/ui.jsx";

const levelTone = (level) => ({ HIGH: "text-rose-200", MEDIUM: "text-amber-200", LOW: "text-teal-200", UNKNOWN: "text-slate-400" }[level] || "text-slate-400");

/** One plain sentence a shopper can act on, before any of the numbers. */
function decision(level, warningCount) {
  const signs = `${warningCount} warning ${warningCount === 1 ? "sign" : "signs"}`;
  if (level === "HIGH") return `Don't pay yet: we found ${signs}.`;
  if (level === "MEDIUM") return `Slow down: we found ${signs} worth checking.`;
  if (level === "LOW") return "Nothing alarming in what we could check.";
  return "We could not check enough to advise either way.";
}

/** Percentage with the words that make it mean something. */
function similarityLabel(score, sameImage) {
  if (score == null) return { value: "No reference", words: "" };
  const percent = `${Math.round(score * 100)}%`;
  if (sameImage) return { value: percent, words: "almost the same image" };
  if (score >= 0.85) return { value: percent, words: "a similar image, not the same one" };
  if (score >= 0.6) return { value: percent, words: "loosely similar" };
  return { value: percent, words: "not really similar" };
}

export default function Results() {
  const { id } = useParams();
  const location = useLocation();
  const [record, setRecord] = useState(location.state?.record || null);
  const [loading, setLoading] = useState(!location.state?.record);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState("");

  useEffect(() => {
    if (location.state?.record) { setRecord(location.state.record); setLoading(false); return; }
    api.get(`/analysis/${id}/`)
      .then(({ data }) => setRecord(data))
      .catch((reason) => setError(getApiError(reason)))
      .finally(() => setLoading(false));
  }, [id, location.state]);

  const report = record?.report_data || record || {};
  const risk = report.risk_assessment || {};
  const evidence = report.source_evidence || {};
  const isImage = evidence.mode === "image";
  const urlRisk = report.url_risk || {};
  const sellerRisk = report.seller_risk || {};
  const reuse = report.image_reuse || {};
  const level = risk.level || record?.risk_level || "UNKNOWN";
  const score = risk.score ?? record?.risk_score;
  const explanations = report.explanations || [];
  const listingUrl = record?.input_snapshot?.listing?.url || evidence.final_url || "";
  let domain = "";
  try { domain = listingUrl ? new URL(listingUrl).hostname : ""; } catch { domain = ""; }

  const checks = [
    { label: "Shop URL", level: urlRisk.level || "UNKNOWN", detail: urlRisk.indicators?.length ? `${urlRisk.indicators.length} URL signal(s)` : "No shop link was supplied, so the address was not examined." },
    { label: "Seller", level: sellerRisk.risk_level || "UNKNOWN", detail: sellerRisk.risk_indicators?.length ? `${sellerRisk.risk_indicators.length} seller signal(s)` : "No seller history was supplied." },
    { label: "Price", level: report.price_anomaly?.is_anomaly == null ? "UNKNOWN" : report.price_anomaly.is_anomaly ? "HIGH" : "LOW", detail: report.price_anomaly?.reason || "No price comparison was available." },
  ];
  const warningCount = checks.filter((item) => item.level === "HIGH" || item.level === "MEDIUM").length
    + (reuse.same_image_count ? 1 : 0)
    + (report.fraud_prediction === "Suspicious" ? 1 : 0);
  const unknown = checks.filter((item) => item.level === "UNKNOWN");

  const summary = useMemo(() => {
    const lines = [
      `TRUSTLENS review #${id} — ${level}${score != null ? ` (review priority ${score}/100)` : ""}`,
      ...explanations.slice(0, 2).map((item) => `- ${item}`),
      `Not checked: ${unknown.length ? unknown.map((item) => item.label.toLowerCase()).join(", ") : "nothing was left unchecked"}.`,
    ];
    return lines.join("\n");
  }, [id, level, score, explanations, unknown]);

  async function copy(text, key) {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(key);
      setTimeout(() => setCopied(""), 2500);
    } catch {
      setCopied("failed");
      setTimeout(() => setCopied(""), 2500);
    }
  }

  if (loading) return <PageLoader label="Loading the review" />;

  return <div className="mx-auto max-w-6xl">
    <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
      <Link to="/dashboard" className="inline-flex min-h-10 items-center gap-2 rounded-lg px-2 text-xs font-medium text-slate-400 transition hover:bg-white/[.04] hover:text-[#ffb17e]"><ArrowLeft size={15} />Back to checks</Link>
      <button onClick={() => copy(summary, "summary")} className="inline-flex min-h-10 items-center gap-2 rounded-lg border border-white/10 px-3 text-xs font-medium text-slate-300 transition hover:border-white/25 hover:text-white">
        {copied === "summary" ? <><Check size={14} />Summary copied</> : <><Copy size={14} />Copy summary</>}
      </button>
    </div>
    <ErrorBanner>{error}</ErrorBanner>
    <PageHeading
      eyebrow={`Saved review · #${id}`}
      title={record?.product_title || domain || "Review results"}
      description={isImage ? "Where this image appears in the catalogue and in earlier reviews, and how much attention that deserves." : "Evidence and signals collected from the submitted shop page."}
      action={<div className="inline-flex items-center gap-2 rounded-full border border-white/[.08] bg-white/[.025] px-3 py-2 text-[10px] text-slate-400"><Clock3 size={13} />{record?.created_at ? new Date(record.created_at).toLocaleString() : "Just now"}</div>}
    />

    <div className="grid gap-4 lg:grid-cols-[.86fr_1.14fr]">
      <div className="space-y-4">
        <Panel className="overflow-hidden p-5 sm:p-6">
          <p className={`text-base font-semibold leading-6 ${levelTone(level)}`}>{decision(level, warningCount)}</p>
          <div className="mt-4 flex flex-col items-center">
            <RiskScore score={score} level={level} />
            <p className="mt-3 max-w-xs text-center text-xs leading-5 text-slate-400">{risk.score_note || "This review priority orders your attention. It is not a validated probability or proof of fraud."}</p>
          </div>
          {risk.active_signals?.length > 0 && <div className="mt-4 flex flex-wrap justify-center gap-1.5">{risk.active_signals.map((item) => <span key={item} className="rounded-full bg-slate-800 px-2.5 py-1 text-[10px] text-slate-400">{item.replaceAll("_", " ")}</span>)}</div>}
          {explanations.length > 0 && <div className="mt-5 border-t border-white/[.07] pt-4">
            <div className="text-[10px] font-semibold uppercase tracking-[.16em] text-slate-400">The main reasons</div>
            <ol className="mt-2 space-y-2">
              {explanations.slice(0, 3).map((item, index) => <li key={`${index}-${item}`} className="flex gap-2.5 text-[12.5px] leading-6 text-slate-300"><span className="mt-0.5 grid size-4 shrink-0 place-items-center rounded-full bg-[#f49a66]/15 text-[9px] font-semibold text-[#f49a66]">{index + 1}</span>{item}</li>)}
            </ol>
          </div>}
        </Panel>
        <FraudResults prediction={report.fraud_prediction || record?.fraud_prediction} probability={report.classification_probability ?? record?.classification_probability} calibrated={report.probability_calibrated ?? record?.probability_calibrated} />
        {!report.image_reuse && <SimilarImages imageAnalysis={report.image_analysis} />}
      </div>

      <div className="space-y-4">
        <Panel className="p-5 sm:p-6">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="text-[10px] font-semibold uppercase tracking-[.16em] text-teal-200">Evidence collected</div>
              <h2 className="mt-1 text-base font-semibold text-slate-100">{isImage ? "Image check" : "Shop page check"}</h2>
              <p className="mt-1 text-xs text-slate-400">{isImage ? "Perceptual hash and visual embedding compared with the catalogue and earlier reviews" : "Page details observed at the time of this scan"}</p>
            </div>
            {listingUrl && <div className="flex flex-wrap items-center gap-2">
              <button onClick={() => copy(domain || listingUrl, "domain")} className="inline-flex min-h-10 items-center gap-1.5 rounded-lg border border-slate-800 px-3 text-xs font-medium text-slate-300 transition hover:border-teal-300 hover:text-teal-200">{copied === "domain" ? <><Check size={13} />Domain copied</> : <><Copy size={13} />Copy domain</>}</button>
              <a href={listingUrl} target="_blank" rel="noreferrer" onClick={(event) => { if (!window.confirm("This opens the shop page you were asked to review, in a new tab. Only continue if you trust your browser and your connection.")) event.preventDefault(); }} className="inline-flex min-h-10 items-center gap-1.5 rounded-lg border border-amber-300/20 px-3 text-xs font-medium text-amber-200/80 transition hover:border-amber-300/40">Open anyway <ExternalLink size={13} /></a>
            </div>}
          </div>
          {isImage ? <div className="mt-5 grid gap-2 sm:grid-cols-2">
            {[
              ["Images compared", evidence.known_flagged_images_compared ?? 0],
              ["Same-image matches", evidence.same_image_matches ?? evidence.known_flagged_image_matches ?? 0],
              ["Closest match", similarityLabel(report.image_analysis?.image_similarity_score, (evidence.same_image_matches ?? 0) > 0).value],
              ["Data handling", "Image not stored"],
            ].map(([label, value]) => <div key={label} className="rounded-xl border border-slate-800 bg-slate-900 px-3.5 py-3"><div className="text-[9px] font-semibold uppercase tracking-widest text-slate-400">{label}</div><div className="mt-1.5 text-sm font-semibold text-slate-200">{value}</div></div>)}
            {report.image_analysis?.image_similarity_score != null && <p className="sm:col-span-2 text-[11px] text-slate-500">Closest match: {similarityLabel(report.image_analysis.image_similarity_score, (evidence.same_image_matches ?? 0) > 0).words}.</p>}
          </div> : <div className="mt-5 grid gap-2 sm:grid-cols-2">{[["Domain", evidence.domain || "Not found"], ["Product", evidence.product_title || evidence.page_title || "Not found"], ["Price", evidence.price == null ? "Not found" : `${evidence.currency || ""} ${evidence.price}`.trim()], ["Main image", evidence.image_fingerprint ? "Fingerprint created" : "Not found"]].map(([label, value]) => <div key={label} className="rounded-xl border border-slate-800 bg-slate-900 px-3.5 py-3"><div className="text-[9px] font-semibold uppercase tracking-widest text-slate-400">{label}</div><div className="mt-1.5 truncate text-sm font-semibold text-slate-200">{value}</div></div>)}</div>}
          {(evidence.limitations || evidence.not_observed)?.length > 0 && <div className="mt-4 rounded-xl border border-amber-300/15 bg-amber-300/[.05] p-3.5"><div className="flex items-center gap-2 text-xs font-semibold text-amber-200"><CircleAlert size={14} />Limits of this check</div><ul className="mt-2 space-y-1.5">{(evidence.limitations || evidence.not_observed).map((item) => <li key={item} className="text-[11px] leading-5 text-amber-100/70">{item}</li>)}</ul></div>}
        </Panel>

        <ImageReuseMatches reuse={report.image_reuse} />

        {report.url_model?.available && <Panel className="p-5 sm:p-6">
          <div className="flex items-start justify-between gap-3">
            <div>
              <div className="text-[10px] font-semibold uppercase tracking-[.16em] text-teal-200">Address model</div>
              <h2 className="mt-1 text-base font-semibold text-slate-100">{Math.round((report.url_model.scam_probability || 0) * 100)}% scam probability for this address</h2>
              <p className="mt-1 text-xs text-slate-400">{report.url_model.model || "Gradient boosting on URL structure"}. A probability about the address, not a verdict about the shop.</p>
            </div>
            <span className={`shrink-0 rounded-full px-2.5 py-1 text-[10px] font-semibold ${levelTone(report.url_model.level)}`}>{report.url_model.level}</span>
          </div>
        </Panel>}

        <Panel className="p-5 sm:p-6">
          <div className="mb-3"><h2 className="text-base font-semibold text-slate-100">What we could not check</h2><p className="mt-1 text-xs text-slate-400">Unknown means TRUSTLENS had no data for that area. It is not a clean result.</p></div>
          {unknown.length ? <ul className="space-y-2.5">{unknown.map((item) => <li key={item.label} className="rounded-xl border border-slate-800 bg-[#10171e] px-3.5 py-3"><div className="flex items-center gap-2 text-xs font-semibold text-slate-300"><ShieldCheck size={13} className="text-slate-500" />{item.label}</div><p className="mt-1 text-[11px] leading-5 text-slate-400">{item.detail}</p></li>)}</ul> : <p className="rounded-xl border border-teal-300/15 bg-teal-300/[.04] px-3.5 py-3 text-xs text-teal-100">Every area in this report had enough data to be checked.</p>}
        </Panel>

        <Panel className="p-5 sm:p-6">
          <div className="flex items-start justify-between gap-4"><div><h2 className="text-base font-semibold text-slate-100">What was checked, and how it scored</h2><p className="mt-1 text-xs text-slate-400">Signals are prompts to verify the shop, not a fraud verdict.</p></div><ArrowUpRight size={16} className="shrink-0 text-slate-400" /></div>
          <div className="mt-4 grid gap-2 sm:grid-cols-3">{checks.map((item) => <div key={item.label} className="rounded-xl border border-slate-800 bg-[#10171e] p-3.5"><div className="text-[9px] font-semibold uppercase tracking-widest text-slate-400">{item.label}</div><div className={`mt-2 text-sm font-bold ${levelTone(item.level)}`}>{item.level}</div><div className="mt-1 text-[10px] leading-4 text-slate-400">{item.detail}</div></div>)}</div>
        </Panel>
      </div>
    </div>
  </div>;
}
