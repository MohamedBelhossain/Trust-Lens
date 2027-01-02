import { useState } from "react";
import { Search } from "lucide-react";
import api, { getApiError } from "../services/api.js";
import { ErrorBanner, Field, PageHeading, SectionTitle, SubmitButton } from "../components/ui.jsx";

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

  return (
    <>
      <PageHeading eyebrow="Seller behavior" title="Seller risk signals" description="Assess available account and activity indicators. Results are transparent heuristics, not claims about seller intent." />
      <ErrorBanner>{error}</ErrorBanner>
      <div className="mt-6 grid gap-6 lg:grid-cols-2 lg:items-start">
        <section className="card card-pad">
          <SectionTitle title="Seller profile inputs" description="Provide observed account facts. Missing facts stay unknown." />
          <form onSubmit={submit} className="space-y-5">
            <Field label="Seller ID" placeholder="SELLER-81" value={values.seller_id} onChange={update("seller_id")} />
            <div className="grid gap-5 sm:grid-cols-2">
              <Field label="Account age (days)" type="number" min="0" placeholder="365" value={values.seller_account_age} onChange={update("seller_account_age")} />
              <Field label="Active listings" type="number" min="0" placeholder="24" value={values.seller_listing_count} onChange={update("seller_listing_count")} />
              <Field label="Previous reports" type="number" min="0" placeholder="0" value={values.seller_previous_reports} onChange={update("seller_previous_reports")} />
              <Field label="Suspicious listings" type="number" min="0" placeholder="0" value={values.seller_suspicious_listings} onChange={update("seller_suspicious_listings")} />
              <Field label="Listings per week" type="number" min="0" step="0.1" placeholder="2.5" value={values.seller_listing_frequency} onChange={update("seller_listing_frequency")} />
            </div>
            <SubmitButton loading={loading} className="w-full"><Search size={16} strokeWidth={1.8} />Analyze seller indicators</SubmitButton>
          </form>
        </section>

        <section className="card card-pad flex min-h-[320px] flex-col justify-center">
          {result ? (
            <>
              <div className="micro">Seller {result.seller_id || "profile"}</div>
              <div className={`h1 mt-2 !text-[1.75rem] ${result.risk_level === "HIGH" ? "text-[var(--color-high)]" : result.risk_level === "MEDIUM" ? "text-[var(--color-mid)]" : "text-[var(--color-low)]"}`}>
                {result.risk_level} risk signals
              </div>
              <div className="mt-6 flex items-baseline justify-between border-y border-[var(--color-line)] py-4">
                <span className="micro">Heuristic indicator score</span>
                <span className="num text-[1.5rem] font-medium">{result.risk_score}<span className="text-[0.875rem] text-[var(--color-ink-mute)]">/100</span></span>
              </div>
              <h3 className="eyebrow mt-6">Observed risk factors</h3>
              {result.risk_indicators?.length ? (
                <ul className="mt-3 space-y-2">
                  {result.risk_indicators.map((item) => <li key={item} className="rounded-[10px] border border-[var(--color-line)] bg-[var(--color-paper)] px-3.5 py-2.5 text-[0.9375rem]">{item}</li>)}
                </ul>
              ) : (
                <p className="small mt-3">No configured indicators were observed in the supplied information.</p>
              )}
              <p className="micro mt-6">Data completeness: {Math.round((result.data_completeness || 0) * 100)}% · {result.assessment_type}</p>
            </>
          ) : (
            <div className="text-center">
              <h2 className="h3">Seller assessment</h2>
              <p className="small measure-tight mx-auto mt-2">Submit seller details to see recorded facts, indicators, and data coverage.</p>
            </div>
          )}
        </section>
      </div>
    </>
  );
}
