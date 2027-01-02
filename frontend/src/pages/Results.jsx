import { useEffect, useMemo, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { ArrowLeft, ArrowUpRight, Check, CircleAlert, Copy, ExternalLink } from "lucide-react";
import api, { getApiError } from "../services/api.js";
import { assessPaymentSignals, paymentCheckLevel } from "../services/paymentSignal.js";
import FraudResults from "../components/FraudResults.jsx";
import SimilarImages from "../components/SimilarImages.jsx";
import ImageReuseMatches from "../components/ImageReuseMatches.jsx";
import { ErrorBanner, LevelChip, PageLoader, levelTone } from "../components/ui.jsx";

/** One plain sentence a shopper can act on, before any of the numbers. */
function decision(level, warningCount, payment) {
  // A payment stop sign outranks the overall level: even a quiet-looking
  // shop must not be paid in a way that cannot be taken back.
  if (payment?.level === "stop") return payment.headline;
  const signs = `${warningCount} warning ${warningCount === 1 ? "sign" : "signs"}`;
  if (level === "HIGH") return `Don't pay yet: we found ${signs}.`;
  if (level === "MEDIUM") return `Slow down: we found ${signs} worth checking.`;
  if (level === "LOW") {
    return warningCount
      ? `Mostly quiet, but look at the ${signs} before you pay.`
      : "Nothing alarming in what we could check.";
  }
  return warningCount
    ? `We could not check everything, and the ${signs} we did find deserve a closer look.`
    : "We could not check enough to advise either way.";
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

const barColour = {
  HIGH: "var(--color-high)",
  MEDIUM: "var(--color-mid)",
  LOW: "var(--color-low)",
  UNKNOWN: "var(--color-ink-faint)",
};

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

  const shopSignals = record?.input_snapshot?.product?.shop_signals
    || record?.input_snapshot?.shop_signals
    || report.shop_signals
    || evidence.shop_signals
    || {};
  const payment = assessPaymentSignals(shopSignals);

  const checks = [
    { label: "Shop URL", level: urlRisk.level || "UNKNOWN", detail: urlRisk.indicators?.length ? `${urlRisk.indicators.length} URL signal(s)` : "No shop link was supplied, so the address was not examined." },
    { label: "Seller", level: sellerRisk.risk_level || "UNKNOWN", detail: sellerRisk.risk_indicators?.length ? `${sellerRisk.risk_indicators.length} seller signal(s)` : "No seller history was supplied." },
    { label: "Price", level: report.price_anomaly?.is_anomaly == null ? "UNKNOWN" : report.price_anomaly.is_anomaly ? "HIGH" : "LOW", detail: report.price_anomaly?.reason || "No price comparison was available." },
    { label: "Payment", level: paymentCheckLevel(payment), detail: `${payment.headline} ${payment.detail}` },
  ];
  const warningCount = checks.filter((item) => item.level === "HIGH" || item.level === "MEDIUM").length
    + (reuse.same_image_count ? 1 : 0)
    + (report.fraud_prediction === "Suspicious" ? 1 : 0);
  const unknown = checks.filter((item) => item.level === "UNKNOWN");

  const summary = useMemo(() => {
    const lines = [
      `TRUSTLENS review #${id} — ${level}${score != null ? ` (review priority ${score}/100)` : ""}`,
      ...(payment.level !== "unknown" ? [`- Payment: ${payment.headline}`] : []),
      ...explanations.slice(0, 2).map((item) => `- ${item}`),
      `Not checked: ${unknown.length ? unknown.map((item) => item.label.toLowerCase()).join(", ") : "nothing was left unchecked"}.`,
    ];
    return lines.join("\n");
  }, [id, level, score, explanations, unknown, payment.level, payment.headline]);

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

  const meterWidth = score == null ? 0 : Math.max(3, Math.min(100, score));

  return (
    <div className="mx-auto max-w-[1040px]">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <Link to="/dashboard" className="btn btn-ghost btn-sm -ml-2">
          <ArrowLeft size={15} strokeWidth={1.8} /> Back to checks
        </Link>
        <button onClick={() => copy(summary, "summary")} className="btn btn-secondary btn-sm">
          {copied === "summary" ? <><Check size={14} strokeWidth={2} /> Summary copied</> : <><Copy size={14} strokeWidth={1.8} /> Copy summary</>}
        </button>
      </div>

      <ErrorBanner>{error}</ErrorBanner>

      <header className="rise">
        <div className="eyebrow">Saved review · #{id}</div>
        <h1 className="h1 mt-3 max-w-[26ch]">{record?.product_title || domain || "Review results"}</h1>
        <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 text-[0.875rem] text-[var(--color-ink-mute)]">
          {domain && <span className="font-medium text-[var(--color-ink-soft)]">{domain}</span>}
          <span aria-hidden="true" className="hidden size-1 rounded-full bg-[var(--color-line-strong)] sm:block" />
          <span>{record?.created_at ? new Date(record.created_at).toLocaleString() : "Just now"}</span>
          <span aria-hidden="true" className="hidden size-1 rounded-full bg-[var(--color-line-strong)] sm:block" />
          <span>{isImage ? "Image review" : "Shop page review"}</span>
        </div>
      </header>

      {/* ── The verdict ─────────────────────────────────────── */}
      <section className="rise rise-1 card mt-8 overflow-hidden">
        <div className="grid gap-8 p-[clamp(20px,3.2vw,40px)] lg:grid-cols-[minmax(0,1fr)_240px] lg:gap-12">
          <div>
            <div className="flex items-center gap-3">
              <LevelChip level={level} />
              <span className="micro">Review priority</span>
            </div>
            <p className="serif mt-5 text-[clamp(1.5rem,3.1vw,2.125rem)] leading-[1.24] tracking-[-0.014em] text-[var(--color-ink)]">
              {decision(level, warningCount, payment)}
            </p>
            <p className="small measure mt-4">{risk.score_note || "This review priority orders your attention. It is not a validated probability or proof of fraud."}</p>
          </div>

          <div className="lg:border-l lg:border-[var(--color-line)] lg:pl-8">
            <div className="flex items-end gap-2">
              <span className="num text-[3.25rem] font-medium leading-none tracking-[-0.04em] text-[var(--color-ink)]">{score ?? "—"}</span>
              <span className="mb-1.5 text-[0.875rem] text-[var(--color-ink-mute)]">/ 100</span>
            </div>
            <div className="mt-4 h-1 w-full overflow-hidden rounded-full bg-[var(--color-paper-deep)]" role="img" aria-label={`Review priority ${score ?? "unknown"} out of 100`}>
              <div className="h-full rounded-full transition-[width] duration-500" style={{ width: `${meterWidth}%`, background: barColour[level] || barColour.UNKNOWN }} />
            </div>
            <div className="mt-2 flex justify-between text-[0.75rem] text-[var(--color-ink-faint)]">
              <span>Quiet</span>
              <span>Urgent</span>
            </div>
            {risk.methodology && <p className="mt-5 text-[0.8125rem] leading-5 text-[var(--color-ink-mute)]">{risk.methodology}</p>}
          </div>
        </div>

        {explanations.length > 0 && (
          <div className="border-t border-[var(--color-line)] px-[clamp(20px,3.2vw,40px)] py-7">
            <h2 className="eyebrow">The main reasons</h2>
            <ol className="mt-4 space-y-3">
              {explanations.slice(0, 3).map((item, index) => (
                <li key={`${index}-${item}`} className="flex gap-3">
                  <span className="num mt-0.5 text-[0.8125rem] font-medium text-[var(--color-ink-faint)]">{String(index + 1).padStart(2, "0")}</span>
                  <span className="body-text measure">{item}</span>
                </li>
              ))}
            </ol>
          </div>
        )}
      </section>

      <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1.35fr)_minmax(0,1fr)]">
        <div className="space-y-6">
          {/* ── Evidence ─────────────────────────────────────── */}
          <section className="card card-pad">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="h2">{isImage ? "Image check" : "Shop page check"}</h2>
                <p className="small measure mt-1.5">
                  {isImage
                    ? "Perceptual hash and visual embedding compared with the catalogue and earlier reviews."
                    : "Page details observed at the time of this scan."}
                </p>
              </div>
              {listingUrl && (
                <div className="flex flex-wrap gap-2">
                  <button onClick={() => copy(domain || listingUrl, "domain")} className="btn btn-secondary btn-sm">
                    {copied === "domain" ? <><Check size={13} strokeWidth={2} /> Copied</> : <><Copy size={13} strokeWidth={1.8} /> Copy domain</>}
                  </button>
                  <a
                    href={listingUrl}
                    target="_blank"
                    rel="noreferrer"
                    onClick={(event) => { if (!window.confirm("This opens the shop page you were asked to review, in a new tab. Only continue if you trust your browser and your connection.")) event.preventDefault(); }}
                    className="btn btn-secondary btn-sm"
                  >
                    Open anyway <ExternalLink size={13} strokeWidth={1.8} />
                  </a>
                </div>
              )}
            </div>

            <dl className="mt-6 grid gap-x-6 gap-y-5 border-t border-[var(--color-line)] pt-6 sm:grid-cols-2">
              {(isImage
                ? [
                    ["Images compared", evidence.known_flagged_images_compared ?? 0],
                    ["Same-image matches", evidence.same_image_matches ?? evidence.known_flagged_image_matches ?? 0],
                    ["Closest match", similarityLabel(report.image_analysis?.image_similarity_score, (evidence.same_image_matches ?? 0) > 0).value],
                    ["Data handling", "Image not stored"],
                  ]
                : [
                    ["Domain", evidence.domain || "Not found"],
                    ["Product", evidence.product_title || evidence.page_title || "Not found"],
                    ["Price", evidence.price == null ? "Not found" : `${evidence.currency || ""} ${evidence.price}`.trim()],
                    ["Main image", evidence.image_fingerprint ? "Fingerprint created" : "Not found"],
                  ]
              ).map(([label, value]) => (
                <div key={label} className="min-w-0">
                  <dt className="micro">{label}</dt>
                  <dd className="mt-1 truncate text-[0.9375rem] font-medium text-[var(--color-ink)]">{value}</dd>
                </div>
              ))}
            </dl>

            {report.image_analysis?.image_similarity_score != null && isImage && (
              <p className="micro mt-5">
                Closest match: {similarityLabel(report.image_analysis.image_similarity_score, (evidence.same_image_matches ?? 0) > 0).words}.
              </p>
            )}

            {(evidence.limitations || evidence.not_observed)?.length > 0 && (
              <div className="mt-6 rounded-[12px] border border-[var(--color-line)] bg-[var(--color-paper)] p-4">
                <div className="flex items-center gap-2 text-[0.875rem] font-medium">
                  <CircleAlert size={15} strokeWidth={1.8} className="text-[var(--color-mid)]" /> Limits of this check
                </div>
                <ul className="mt-2 space-y-1.5">
                  {(evidence.limitations || evidence.not_observed).map((item) => (
                    <li key={item} className="micro leading-6">· {item}</li>
                  ))}
                </ul>
              </div>
            )}
          </section>

          <ImageReuseMatches reuse={report.image_reuse} />

          {report.url_model?.available && (
            <section className="card card-pad">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <h2 className="eyebrow">Address model</h2>
                  <p className="serif mt-2 text-[1.25rem] leading-[1.4] tracking-[-0.01em]">
                    {Math.round((report.url_model.scam_probability || 0) * 100)}% scam probability for this address
                  </p>
                  <p className="micro mt-2">
                    {report.url_model.model || "Gradient boosting on URL structure"}. A probability about the address, not a verdict about the shop.
                  </p>
                </div>
                <span className={`chip shrink-0 ${report.url_model.level === "HIGH" ? "level-high" : report.url_model.level === "MEDIUM" ? "level-mid" : report.url_model.level === "LOW" ? "level-low" : "level-unknown"}`}>
                  {report.url_model.level}
                </span>
              </div>
            </section>
          )}

          {!report.image_reuse && <SimilarImages imageAnalysis={report.image_analysis} />}
        </div>

        <div className="space-y-6">
          <FraudResults prediction={report.fraud_prediction || record?.fraud_prediction} probability={report.classification_probability ?? record?.classification_probability} calibrated={report.probability_calibrated ?? record?.probability_calibrated} />

          <section className="card card-pad">
            <h2 className="h2">What was checked</h2>
            <p className="small mt-1.5">Signals are prompts to verify the shop, not a fraud verdict.</p>
            <ul className="mt-5 divide-y divide-[var(--color-line)] border-t border-[var(--color-line)]">
              {checks.map((item) => (
                <li key={item.label} className="py-3.5">
                  <div className="flex items-center justify-between gap-3">
                    <span className="text-[0.9375rem] font-medium">{item.label}</span>
                    <span className={`text-[0.8125rem] font-medium tracking-[0.04em] ${levelTone(item.level)}`}>{item.level}</span>
                  </div>
                  <p className="micro mt-1">{item.detail}</p>
                </li>
              ))}
            </ul>
          </section>

          <section className="card card-pad">
            <h2 className="h2">What we could not check</h2>
            <p className="small mt-1.5">Unknown means TRUSTLENS had no data for that area. It is not a clean result.</p>
            {unknown.length ? (
              <ul className="mt-5 space-y-3">
                {unknown.map((item) => (
                  <li key={item.label} className="rounded-[10px] border border-[var(--color-line)] bg-[var(--color-paper)] px-3.5 py-3">
                    <div className="text-[0.875rem] font-medium">{item.label}</div>
                    <p className="micro mt-1">{item.detail}</p>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="mt-5 rounded-[10px] border border-[color-mix(in_srgb,var(--color-low)_22%,transparent)] bg-[var(--color-low-soft)] px-3.5 py-3 text-[0.875rem] leading-6 text-[var(--color-low)]">
                Every area in this report had enough data to be checked.
              </p>
            )}
          </section>

          <Link to="/analyze" className="card hover-lift flex items-center justify-between gap-4 px-5 py-4">
            <span>
              <span className="block text-[0.9375rem] font-medium">Add more evidence</span>
              <span className="micro">Seller history, price context and shop signals in one report.</span>
            </span>
            <ArrowUpRight size={16} strokeWidth={1.8} className="shrink-0 text-[var(--color-ink-faint)]" />
          </Link>
        </div>
      </div>
    </div>
  );
}
