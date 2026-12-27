import { useState } from "react";
import { Activity, Search, Store } from "lucide-react";
import api, { getApiError } from "../services/api.js";
import { ErrorBanner, Field, PageHeading, Panel, SectionTitle, SubmitButton } from "../components/ui.jsx";

const defaults = { seller_id: "", seller_account_age: "", seller_listing_count: "", seller_previous_reports: "", seller_suspicious_listings: "", seller_listing_frequency: "" };

export default function Seller() {
  const [values, setValues] = useState(defaults);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const update = (field) => (event) => setValues((state) => ({ ...state, [field]: event.target.value }));

  async function submit(event) {
    event.preventDefault();
    setLoading(true); setError(""); setResult(null);
    const seller = { seller_id: values.seller_id };
    for (const field of Object.keys(defaults).filter((key) => key !== "seller_id")) {
      if (values[field] !== "") seller[field] = Number(values[field]);
    }
    try {
      const { data } = await api.post("/analysis/seller/", { seller });
      setResult(data);
    } catch (reason) { setError(getApiError(reason)); }
    finally { setLoading(false); }
  }

  return <>
    <PageHeading eyebrow="Seller behavior" title="Seller risk signals" description="Assess available account and activity indicators. Results are transparent heuristics, not claims about seller intent." />
    <ErrorBanner>{error}</ErrorBanner>
    <div className="grid gap-5 lg:grid-cols-[1fr_1fr]">
      <Panel className="p-5 sm:p-7">
        <SectionTitle icon={Store} title="Seller profile inputs" description="Provide observed account facts. Missing facts stay unknown." />
        <form onSubmit={submit} className="space-y-4">
          <Field label="Seller ID" placeholder="SELLER-81" value={values.seller_id} onChange={update("seller_id")} />
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Account age (days)" type="number" min="0" placeholder="365" value={values.seller_account_age} onChange={update("seller_account_age")} />
            <Field label="Active listings" type="number" min="0" placeholder="24" value={values.seller_listing_count} onChange={update("seller_listing_count")} />
            <Field label="Previous reports" type="number" min="0" placeholder="0" value={values.seller_previous_reports} onChange={update("seller_previous_reports")} />
            <Field label="Suspicious listings" type="number" min="0" placeholder="0" value={values.seller_suspicious_listings} onChange={update("seller_suspicious_listings")} />
            <Field label="Listings per week" type="number" min="0" step="0.1" placeholder="2.5" value={values.seller_listing_frequency} onChange={update("seller_listing_frequency")} />
          </div>
          <SubmitButton loading={loading} className="w-full"><Search size={16} />Analyze seller indicators</SubmitButton>
        </form>
      </Panel>

      <Panel className="flex min-h-[350px] flex-col justify-center p-5 sm:p-7">
        {result ? <>
          <div className="mb-5 flex items-center gap-3"><div className="rounded-xl bg-sky-300/10 p-3 text-sky-200"><Activity size={20} /></div><div><div className="text-xs text-slate-400">Seller {result.seller_id || "profile"}</div><div className={`mt-1 text-2xl font-semibold ${result.risk_level === "HIGH" ? "text-rose-200" : result.risk_level === "MEDIUM" ? "text-amber-200" : "text-teal-300"}`}>{result.risk_level} risk signals</div></div></div>
          <div className="mb-4 flex items-center justify-between rounded-xl bg-slate-900/45 p-4"><span className="text-sm text-slate-400">Heuristic indicator score</span><span className="text-2xl font-semibold text-slate-100">{result.risk_score}<span className="text-sm text-slate-400">/100</span></span></div>
          <div className="mb-3 text-xs font-semibold uppercase tracking-widest text-slate-400">Observed risk factors</div>
          {result.risk_indicators?.length ? <ul className="space-y-2">{result.risk_indicators.map((item) => <li key={item} className="rounded-lg border border-slate-800 bg-slate-900 px-3 py-2 text-sm text-slate-300">{item}</li>)}</ul> : <p className="text-sm text-slate-400">No configured indicators were observed in the supplied information.</p>}
          <p className="mt-5 text-xs text-slate-400">Data completeness: {Math.round((result.data_completeness || 0) * 100)}% · {result.assessment_type}</p>
        </> : <div className="text-center"><div className="mx-auto mb-4 grid size-14 place-items-center rounded-2xl bg-slate-800 text-teal-300"><Store size={22} /></div><h2 className="font-semibold text-slate-100">Seller assessment</h2><p className="mx-auto mt-2 max-w-sm text-sm leading-6 text-slate-400">Submit seller details to see recorded facts, indicators, and data coverage.</p></div>}
      </Panel>
    </div>
  </>;
}
