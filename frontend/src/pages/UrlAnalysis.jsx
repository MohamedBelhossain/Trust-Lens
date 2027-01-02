import { useState } from "react";
import { Search } from "lucide-react";
import api, { getApiError } from "../services/api.js";
import { ErrorBanner, Field, PageHeading, SubmitButton, levelTone } from "../components/ui.jsx";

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

  return (
    <>
      <PageHeading eyebrow="Offline URL indicators" title="Check a listing URL" description="Inspect URL structure without visiting the submitted destination or downloading any content." />
      <ErrorBanner>{error}</ErrorBanner>
      <div className="mt-6 grid gap-6 lg:grid-cols-2 lg:items-start">
        <section className="card card-pad">
          <h2 className="h2">URL and domain metadata</h2>
          <p className="small mt-1.5">Domain age is optional and must come from a source you trust.</p>
          <form onSubmit={submit} className="mt-6 space-y-5">
            <Field label="Product URL" type="url" required placeholder="https://shop.example/product" value={url} onChange={(event) => setUrl(event.target.value)} />
            <Field label="Domain age (days)" type="number" min="0" step="1" placeholder="Optional" value={domainAge} onChange={(event) => setDomainAge(event.target.value)} />
            <SubmitButton loading={loading} className="w-full"><Search size={16} strokeWidth={1.8} />Analyze URL structure</SubmitButton>
          </form>
          <p className="micro mt-5 rounded-[10px] border border-[var(--color-line)] bg-[var(--color-paper)] px-3.5 py-3 leading-6">
            This check is offline. HTTPS is recorded as a feature and does not establish that a site is trustworthy.
          </p>
        </section>

        <section className="card card-pad min-h-[320px]">
          {result ? (
            <>
              <div className="micro">Heuristic URL risk</div>
              <div className={`h1 mt-2 !text-[1.75rem] ${levelTone(result.level)}`}>{result.level}</div>
              <div className="mt-6 flex items-baseline justify-between border-y border-[var(--color-line)] py-4">
                <span className="micro">Indicator score</span>
                <span className="num text-[1.5rem] font-medium">{result.score}<span className="text-[0.875rem] text-[var(--color-ink-mute)]">/100</span></span>
              </div>
              <h3 className="eyebrow mt-6">URL indicators</h3>
              <ul className="mt-3 space-y-2">
                {result.indicators.map((item) => <li key={item} className="rounded-[10px] border border-[var(--color-line)] bg-[var(--color-paper)] px-3.5 py-2.5 text-[0.9375rem]">{item}</li>)}
              </ul>
              <dl className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-3">
                {Object.entries(result.features || {}).filter(([key]) => key !== "domain_age_days").slice(0, 6).map(([key, value]) => (
                  <div key={key}>
                    <dt className="micro capitalize">{key.replaceAll("_", " ")}</dt>
                    <dd className="mt-0.5 text-[0.875rem] font-medium">{String(value)}</dd>
                  </div>
                ))}
              </dl>
            </>
          ) : (
            <div className="flex h-full min-h-[280px] flex-col items-center justify-center text-center">
              <h2 className="h3">Offline URL review</h2>
              <p className="small measure-tight mx-auto mt-2">Enter a URL to see its structural indicators. Nothing is fetched from the destination.</p>
            </div>
          )}
        </section>
      </div>
    </>
  );
}
