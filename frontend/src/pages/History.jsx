import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowUpRight, Search } from "lucide-react";
import api, { getApiError, listFromResponse } from "../services/api.js";
import { EmptyState, ErrorBanner, LevelChip, PageHeading, Skeleton } from "../components/ui.jsx";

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

  const filtered = reports.filter((item) => `${item.product_title} ${item.product_id} ${item.seller_id}`.toLowerCase().includes(query.toLowerCase()));

  return (
    <>
      <PageHeading
        eyebrow="Saved reports"
        title="Your review history"
        description="Reopen past shop checks and see the evidence recorded at the time."
        action={<Link to="/analyze" className="btn btn-primary">Full review <ArrowUpRight size={15} strokeWidth={1.8} /></Link>}
      />
      <ErrorBanner>{error}</ErrorBanner>

      <section className="card overflow-hidden">
        <div className="flex flex-col gap-3 border-b border-[var(--color-line)] p-4 sm:flex-row sm:items-center sm:justify-between sm:px-6 sm:py-4">
          <h2 className="text-[0.9375rem] font-medium">
            {loading ? "Your reports" : <>All reports <span className="num ml-1 text-[var(--color-ink-mute)]">{reports.length}</span></>}
          </h2>
          <label className="relative block sm:w-72">
            <span className="sr-only">Search checks or sellers</span>
            <Search size={15} strokeWidth={1.8} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-[var(--color-ink-faint)]" />
            <input
              className="field !min-h-11 !pl-10 !text-[0.9375rem]"
              placeholder="Search checks or sellers"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
          </label>
        </div>

        {loading ? (
          <div className="space-y-4 p-4 sm:p-6">
            {[0, 1, 2, 3, 4].map((row) => <Skeleton key={row} className="h-12 w-full" />)}
          </div>
        ) : filtered.length ? (
          <div>
            <div className="hidden grid-cols-[1.6fr_1fr_.9fr_.8fr_.8fr] gap-4 border-b border-[var(--color-line)] px-6 py-3 text-[0.75rem] font-medium uppercase tracking-[0.1em] text-[var(--color-ink-faint)] md:grid">
              <span>Listing</span><span>Seller</span><span>Classifier</span><span>Priority</span><span>Date</span>
            </div>
            <ul className="divide-y divide-[var(--color-line)]">
              {filtered.map((item) => (
                <li key={item.id}>
                  <Link
                    to={`/analysis/${item.id}`}
                    className="group grid gap-2 px-4 py-4 transition-colors hover:bg-[var(--color-paper)] sm:px-6 md:grid-cols-[1.6fr_1fr_.9fr_.8fr_.8fr] md:items-center md:gap-4"
                  >
                    <div className="min-w-0">
                      <div className="truncate text-[0.9375rem] font-medium group-hover:text-[var(--color-accent)]">
                        {item.product_title || "Untitled product"}
                      </div>
                      <div className="micro mt-0.5 truncate">
                        {item.product_id?.startsWith("image-review") ? "Image review" : item.product_id} · #{item.id}
                      </div>
                    </div>
                    <div className="micro md:text-[0.875rem]">Seller {item.seller_id || "not supplied"}</div>
                    <div className="micro md:text-[0.875rem]">{item.fraud_prediction || "Not evaluated"}</div>
                    <div className="flex items-center gap-2">
                      <LevelChip level={item.risk_level} />
                      <span className="num text-[0.875rem] font-medium">{item.risk_score ?? "—"}</span>
                    </div>
                    <div className="flex items-center justify-between gap-2 text-[0.875rem] text-[var(--color-ink-mute)] md:justify-start">
                      {new Date(item.created_at).toLocaleDateString()}
                      <ArrowUpRight size={14} strokeWidth={1.8} className="text-[var(--color-ink-faint)] md:hidden" />
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        ) : (
          <EmptyState
            title={query ? "No matching reports" : "History is empty"}
            description={query ? "Try another product or seller identifier." : "Your completed analyses will be saved here."}
            action={!query ? <Link to="/dashboard" className="btn btn-secondary btn-sm">Run a check</Link> : null}
          />
        )}

        {nextPage && !query && (
          <div className="border-t border-[var(--color-line)] p-4 text-center">
            <button disabled={loadingMore} onClick={loadMore} className="btn btn-secondary btn-sm">
              {loadingMore ? "Loading…" : "Load more reports"}
            </button>
          </div>
        )}
      </section>
    </>
  );
}
