import { useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { ArrowLeft, Check, CircleAlert, Clock3, ExternalLink, ShieldCheck } from "lucide-react";
import api, { getApiError } from "../services/api.js";
import RiskScore from "../components/RiskScore.jsx";
import FraudResults from "../components/FraudResults.jsx";
import SimilarImages from "../components/SimilarImages.jsx";
import { ErrorBanner, PageHeading, PageLoader, Panel } from "../components/ui.jsx";

const levelColor = (level) => level === "HIGH" ? "text-rose-200" : level === "MEDIUM" ? "text-amber-200" : "text-teal-200";

export default function Results() {
  const { id } = useParams();
  const location = useLocation();
  const [record, setRecord] = useState(location.state?.record || null);
  const [loading, setLoading] = useState(!location.state?.record);
  const [error, setError] = useState("");

  useEffect(() => {
    if (location.state?.record) {
      setRecord(location.state.record);
      setLoading(false);
      return;
    }
    api.get(`/analysis/${id}/`)
      .then(({ data }) => setRecord(data))
      .catch((reason) => setError(getApiError(reason)))
      .finally(() => setLoading(false));
  }, [id, location.state]);

  if (loading) return <PageLoader label="Loading analysis report" />;
  const report = record?.report_data || record || {};
  const risk = report.risk_assessment || {};
  const seller = report.seller_risk || {};
  const url = report.url_risk || {};
  const modelExplanations = report.model_explanations || [];

  return (
    <>
      <PageHeading eyebrow={`Saved analysis #${id}`} title={record?.product_title || report.product_id || "Analysis report"} description="A combined view of model output and observed review indicators." action={<Link to="/history" className="inline-flex items-center gap-2 text-sm text-slate-400 hover:text-white"><ArrowLeft size={16} />History</Link>} />
      <ErrorBanner>{error}</ErrorBanner>
      <div className="grid gap-5 xl:grid-cols-[.9fr_1.4fr]">
        <div className="space-y-5">
          <Panel className="flex flex-col items-center p-6 text-center">
            <div className="mb-3 flex items-center gap-2 text-xs uppercase tracking-[.18em] text-slate-500"><ShieldCheck size={15} className="text-teal-200" />Unified review priority</div>
            <RiskScore score={risk.score ?? record?.risk_score} level={risk.level ?? record?.risk_level} />
            <p className="mt-2 max-w-xs text-xs leading-5 text-slate-500">Weighted mean over available signals. This score is not a validated fraud probability.</p>
          </Panel>
          <FraudResults prediction={report.fraud_prediction || record?.fraud_prediction} probability={report.classification_probability ?? record?.classification_probability} calibrated={report.probability_calibrated ?? record?.probability_calibrated} />
          <SimilarImages imageAnalysis={report.image_analysis} />
        </div>

        <div className="space-y-5">
          <Panel className="p-5 sm:p-6">
            <div className="mb-5 flex items-center justify-between"><div><h2 className="font-semibold text-white">Signal breakdown</h2><p className="mt-1 text-xs text-slate-500">Observed factors and model outputs</p></div><div className="flex items-center gap-1.5 text-[10px] text-slate-500"><Clock3 size={13} />{record?.created_at ? new Date(record.created_at).toLocaleString() : "Just now"}</div></div>
            <div className="grid gap-3 sm:grid-cols-3">
              {[
                { label: "Price anomaly", level: report.price_anomaly?.is_anomaly == null ? "UNKNOWN" : report.price_anomaly.is_anomaly ? "HIGH" : "LOW", detail: report.price_anomaly?.anomaly_score == null ? "Not evaluated" : `Score ${(report.price_anomaly.anomaly_score * 100).toFixed(0)} / 100` },
                { label: "Seller signals", level: seller.risk_level || "UNKNOWN", detail: `${seller.risk_indicators?.length || 0} observed indicator(s)` },
                { label: "URL signals", level: url.level || "UNKNOWN", detail: `${url.indicators?.length || 0} URL indicator(s)` },
              ].map((item) => <div key={item.label} className="rounded-xl border border-slate-800 bg-slate-950/35 p-4"><div className="text-[10px] uppercase tracking-widest text-slate-500">{item.label}</div><div className={`mt-2 text-sm font-semibold ${levelColor(item.level)}`}>{item.level}</div><div className="mt-1 text-xs text-slate-500">{item.detail}</div></div>)}
            </div>
          </Panel>

          <Panel className="p-5 sm:p-6">
            <h2 className="font-semibold text-white">Why this listing was flagged</h2>
            <p className="mt-1 text-xs text-slate-500">Model-consistent explanations and recorded indicators</p>
            {report.explanations?.length ? <ul className="mt-5 space-y-3">{report.explanations.map((item, index) => <li key={`${index}-${item}`} className="flex gap-3 text-sm leading-6 text-slate-300"><CircleAlert size={16} className="mt-1 shrink-0 text-amber-200" /><span>{item}</span></li>)}</ul> : <div className="mt-5 flex items-center gap-2 text-sm text-teal-200"><Check size={16} />No elevated explanation was returned.</div>}
            {modelExplanations.length > 0 && <div className="mt-6 border-t border-slate-800 pt-4"><div className="mb-3 text-[10px] font-bold uppercase tracking-widest text-slate-500">Model score contribution checks</div><div className="space-y-2">{modelExplanations.map((item) => <div key={item.feature} className="flex items-center justify-between gap-4 rounded-lg bg-slate-950/35 px-3 py-2 text-xs"><span className="text-slate-300">{item.feature.replaceAll("_", " ")}</span><span className={item.direction === "raises" ? "text-amber-200" : "text-teal-200"}>{item.direction} score {(item.impact * 100).toFixed(1)}%</span></div>)}</div></div>}
          </Panel>

          <Panel className="p-5 sm:p-6">
            <div className="flex items-start justify-between gap-4"><div><h2 className="font-semibold text-white">Assessment methodology</h2><p className="mt-1 text-xs leading-5 text-slate-500">Available signals are combined using the configured weights. Missing dimensions are excluded and remaining weights are normalized.</p></div><ExternalLink size={16} className="text-slate-600" /></div>
            <div className="mt-4 flex flex-wrap gap-2">{Object.entries(risk.weights || {}).map(([key, value]) => <span key={key} className="rounded-lg border border-slate-700/70 bg-slate-900/70 px-2.5 py-1.5 text-[10px] text-slate-400">{key} · {Math.round(value * 100)}%</span>)}</div>
          </Panel>
        </div>
      </div>
    </>
  );
}
