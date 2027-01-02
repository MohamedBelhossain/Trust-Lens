import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { BadgeCheck, Plus, RefreshCw, Trash2 } from "lucide-react";
import api, { getApiError, listFromResponse } from "../services/api.js";
import { ErrorBanner, Field, LevelChip, PageHeading, Skeleton, SubmitButton, levelTone } from "../components/ui.jsx";

const tabs = [
  { id: "users", label: "Users" },
  { id: "reports", label: "Reports" },
  { id: "products", label: "Products" },
];

export default function Admin() {
  const [tab, setTab] = useState("users");
  const [summary, setSummary] = useState(null);
  const [rows, setRows] = useState([]);
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [draft, setDraft] = useState({ title: "", category: "", brand: "", price: "", currency: "USD" });

  const load = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const [summaryResponse, listResponse] = await Promise.all([
        api.get("/admin/summary/"),
        api.get(`/admin/${tab}/?q=${encodeURIComponent(query)}`),
      ]);
      setSummary(summaryResponse.data);
      setRows(listFromResponse(listResponse.data));
    } catch (reason) { setError(getApiError(reason)); }
    finally { setLoading(false); }
  }, [tab, query]);

  useEffect(() => { load(); }, [load]);

  async function patchUser(id, payload) {
    try { await api.patch(`/admin/users/${id}/`, payload); load(); }
    catch (reason) { setError(getApiError(reason)); }
  }

  async function patchProduct(id, payload) {
    try { await api.patch(`/admin/products/${id}/`, payload); load(); }
    catch (reason) { setError(getApiError(reason)); }
  }

  async function removeProduct(id) {
    try { await api.delete(`/admin/products/${id}/`); load(); }
    catch (reason) { setError(getApiError(reason)); }
  }

  async function createProduct(event) {
    event.preventDefault();
    try {
      await api.post("/admin/products/", { ...draft, price: draft.price === "" ? null : Number(draft.price) });
      setDraft({ title: "", category: "", brand: "", price: "", currency: "USD" });
      load();
    } catch (reason) { setError(getApiError(reason)); }
  }

  return (
    <>
      <PageHeading
        eyebrow="Administration"
        title="Control room"
        description="Accounts, review reports and catalogue products, without leaving the app."
        action={<button onClick={load} className="btn btn-secondary btn-sm"><RefreshCw size={14} strokeWidth={1.8} /> Refresh</button>}
      />
      <ErrorBanner>{error}</ErrorBanner>

      {summary && (
        <dl className="mb-8 grid grid-cols-2 gap-y-6 border-y border-[var(--color-line)] py-6 sm:grid-cols-3 lg:grid-cols-6">
          {[["Users", summary.users], ["Verified", summary.verified_users], ["Reports", summary.reports], ["High risk", summary.high_risk_reports], ["Products", summary.products], ["Active", summary.active_products]].map(([label, value]) => (
            <div key={label}>
              <dt className="micro">{label}</dt>
              <dd className="num mt-1 text-[1.5rem] font-medium leading-none">{value}</dd>
            </div>
          ))}
        </dl>
      )}

      <div className="mb-4 flex flex-wrap items-center gap-2">
        <div className="flex items-center gap-1" role="tablist">
          {tabs.map(({ id, label }) => (
            <button
              key={id}
              role="tab"
              aria-selected={tab === id}
              onClick={() => { setTab(id); setQuery(""); }}
              className={`relative min-h-11 rounded-lg px-3 text-[0.9375rem] transition-colors ${tab === id ? "font-medium text-[var(--color-ink)]" : "text-[var(--color-ink-mute)] hover:text-[var(--color-ink)]"}`}
            >
              {label}
              <span className={`absolute inset-x-2 bottom-1 h-px bg-[var(--color-accent)] transition-transform duration-200 ${tab === id ? "scale-x-100" : "scale-x-0"}`} />
            </button>
          ))}
        </div>
        <input
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder={`Search ${tab}`}
          className="field ml-auto !min-h-11 w-full max-w-64 !text-[0.9375rem]"
        />
      </div>

      <section className="card overflow-hidden">
        {loading ? (
          <div className="space-y-4 p-5">{[0, 1, 2, 3].map((row) => <Skeleton key={row} className="h-10 w-full" />)}</div>
        ) : (
          <>
            {tab === "users" && (
              <ul className="divide-y divide-[var(--color-line)]">
                {rows.map((row) => (
                  <li key={row.id} className="flex flex-wrap items-center gap-3 px-4 py-4 sm:px-6">
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2 text-[0.9375rem] font-medium">
                        {row.username}
                        {row.email_verified && <BadgeCheck size={14} strokeWidth={1.8} className="text-[var(--color-low)]" />}
                      </div>
                      <div className="micro mt-0.5 truncate">
                        {row.email || "no email"} · {row.report_count} report(s) · joined {new Date(row.date_joined).toLocaleDateString()}
                      </div>
                    </div>
                    <label className="flex min-h-11 items-center gap-2 text-[0.875rem] text-[var(--color-ink-soft)]">
                      <input type="checkbox" checked={row.is_staff} onChange={(event) => patchUser(row.id, { is_staff: event.target.checked })} className="size-4 accent-[var(--color-accent)]" />
                      admin
                    </label>
                    <label className="flex min-h-11 items-center gap-2 text-[0.875rem] text-[var(--color-ink-soft)]">
                      <input type="checkbox" checked={row.is_active} onChange={(event) => patchUser(row.id, { is_active: event.target.checked })} className="size-4 accent-[var(--color-accent)]" />
                      active
                    </label>
                  </li>
                ))}
                {!rows.length && <li className="px-6 py-12 text-center text-[0.9375rem] text-[var(--color-ink-mute)]">No accounts match.</li>}
              </ul>
            )}

            {tab === "reports" && (
              <ul className="divide-y divide-[var(--color-line)]">
                {rows.map((row) => (
                  <li key={row.id}>
                    <Link to={`/analysis/${row.id}`} className="flex items-center gap-3 px-4 py-4 transition-colors hover:bg-[var(--color-paper)] sm:px-6">
                      <LevelChip level={row.unified_level} />
                      <span className="min-w-0 flex-1 truncate text-[0.9375rem]">{row.product_title || `Report #${row.id}`}</span>
                      <span className="micro hidden sm:block">{row.username}</span>
                      <span className="micro hidden md:block">{new Date(row.created_at).toLocaleString()}</span>
                    </Link>
                  </li>
                ))}
                {!rows.length && <li className="px-6 py-12 text-center text-[0.9375rem] text-[var(--color-ink-mute)]">No reports yet.</li>}
              </ul>
            )}

            {tab === "products" && (
              <>
                <form onSubmit={createProduct} className="grid gap-4 border-b border-[var(--color-line)] p-4 sm:grid-cols-[1.4fr_1fr_1fr_.7fr_.6fr_auto] sm:items-end sm:px-6 sm:py-5">
                  <Field label="Title" value={draft.title} onChange={(event) => setDraft({ ...draft, title: event.target.value })} required placeholder="Wireless headphones" />
                  <Field label="Category" value={draft.category} onChange={(event) => setDraft({ ...draft, category: event.target.value })} placeholder="Electronics" />
                  <Field label="Brand" value={draft.brand} onChange={(event) => setDraft({ ...draft, brand: event.target.value })} placeholder="Optional" />
                  <Field label="Price" type="number" min="0" step="0.01" value={draft.price} onChange={(event) => setDraft({ ...draft, price: event.target.value })} placeholder="0.00" />
                  <Field label="Currency" value={draft.currency} onChange={(event) => setDraft({ ...draft, currency: event.target.value.toUpperCase().slice(0, 3) })} />
                  <SubmitButton className="!px-4"><Plus size={15} strokeWidth={1.9} />Add</SubmitButton>
                </form>
                <ul className="divide-y divide-[var(--color-line)]">
                  {rows.map((row) => (
                    <li key={row.id} className="flex flex-wrap items-center gap-3 px-4 py-3.5 sm:px-6">
                      {row.image_url ? (
                        <img src={row.image_url} alt="" width="36" height="36" className="size-9 rounded-[6px] object-cover" />
                      ) : (
                        <span className="grid size-9 place-items-center rounded-[6px] border border-[var(--color-line)] text-[0.75rem] text-[var(--color-ink-faint)]">—</span>
                      )}
                      <div className="min-w-0 flex-1">
                        <div className="truncate text-[0.9375rem]">{row.title || row.external_id}</div>
                        <div className="micro mt-0.5">{row.category || "uncategorised"} · {row.price ?? "no price"} {row.currency}</div>
                      </div>
                      <label className="flex min-h-11 items-center gap-2 text-[0.875rem] text-[var(--color-ink-soft)]">
                        <input type="checkbox" checked={row.is_active} onChange={(event) => patchProduct(row.id, { is_active: event.target.checked })} className="size-4 accent-[var(--color-accent)]" />
                        active
                      </label>
                      <button onClick={() => removeProduct(row.id)} title="Delete product" className="rounded-md p-2 text-[var(--color-ink-faint)] transition-colors hover:bg-[var(--color-high-soft)] hover:text-[var(--color-high)]">
                        <Trash2 size={15} strokeWidth={1.8} />
                      </button>
                    </li>
                  ))}
                  {!rows.length && <li className="px-6 py-12 text-center text-[0.9375rem] text-[var(--color-ink-mute)]">No products yet. Add one above, or run the catalogue import command.</li>}
                </ul>
              </>
            )}
          </>
        )}
      </section>
    </>
  );
}
