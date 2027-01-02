import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { BadgeCheck, Boxes, Plus, RefreshCw, ShieldAlert, Trash2, Users } from "lucide-react";
import api, { getApiError, listFromResponse } from "../services/api.js";
import { ErrorBanner, Field, PageHeading, Panel, SubmitButton } from "../components/ui.jsx";

const tabs = [
  { id: "users", label: "Users", icon: Users },
  { id: "reports", label: "Reports", icon: ShieldAlert },
  { id: "products", label: "Products", icon: Boxes },
];

const levelTone = { HIGH: "text-rose-200", MEDIUM: "text-amber-200", LOW: "text-teal-200", UNKNOWN: "text-slate-400" };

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

  return <>
    <PageHeading eyebrow="Administration" title="Control room" description="Accounts, review reports and catalogue products, without leaving the app." action={<button onClick={load} className="inline-flex min-h-10 items-center gap-2 rounded-lg border border-white/10 px-3 text-xs text-slate-300 transition hover:border-white/25 hover:text-white"><RefreshCw size={14} />Refresh</button>} />
    <ErrorBanner>{error}</ErrorBanner>

    {summary && <div className="mb-5 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
      {[["Users", summary.users], ["Verified", summary.verified_users], ["Reports", summary.reports], ["High risk", summary.high_risk_reports], ["Products", summary.products], ["Active", summary.active_products]].map(([label, value]) => <div key={label} className="rounded-xl border border-white/[.08] bg-white/[.025] px-4 py-3"><div className="text-[9px] font-semibold uppercase tracking-[.16em] text-slate-500">{label}</div><div className="mt-1 text-lg font-semibold text-slate-100">{value}</div></div>)}
    </div>}

    <div className="mb-4 flex flex-wrap items-center gap-2">
      {tabs.map(({ id, label, icon: Icon }) => <button key={id} onClick={() => { setTab(id); setQuery(""); }} className={`inline-flex min-h-10 items-center gap-2 rounded-full px-4 text-xs font-medium transition ${tab === id ? "bg-white text-[#09111b]" : "border border-white/10 text-slate-300 hover:border-white/25 hover:text-white"}`}><Icon size={14} />{label}</button>)}
      <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder={`Search ${tab}`} className="ml-auto min-h-10 w-full max-w-64 rounded-lg border border-white/10 bg-[#0b1219] px-3 text-xs text-slate-200 outline-none focus:border-[#f49a66]/40" />
    </div>

    <Panel className="overflow-hidden">
      {loading ? <p className="px-5 py-10 text-center text-sm text-slate-400">Loading…</p> : <>
        {tab === "users" && <div className="divide-y divide-white/[.06]">{rows.map((row) => <div key={row.id} className="flex flex-wrap items-center gap-3 px-4 py-3 sm:px-5"><div className="min-w-0 flex-1"><div className="flex items-center gap-2 text-sm font-medium text-slate-100">{row.username}{row.email_verified && <BadgeCheck size={14} className="text-teal-300" />}</div><div className="truncate text-[11px] text-slate-500">{row.email || "no email"} · {row.report_count} report(s) · joined {new Date(row.date_joined).toLocaleDateString()}</div></div><label className="flex items-center gap-1.5 text-[11px] text-slate-400"><input type="checkbox" checked={row.is_staff} onChange={(event) => patchUser(row.id, { is_staff: event.target.checked })} className="accent-[#f49a66]" />admin</label><label className="flex items-center gap-1.5 text-[11px] text-slate-400"><input type="checkbox" checked={row.is_active} onChange={(event) => patchUser(row.id, { is_active: event.target.checked })} className="accent-[#f49a66]" />active</label></div>)}{!rows.length && <p className="px-5 py-10 text-center text-sm text-slate-500">No accounts match.</p>}</div>}

        {tab === "reports" && <div className="divide-y divide-white/[.06]">{rows.map((row) => <Link key={row.id} to={`/analysis/${row.id}`} className="flex items-center gap-3 px-4 py-3 transition hover:bg-white/[.03] sm:px-5"><span className={`w-16 text-[10px] font-semibold ${levelTone[row.unified_level] || "text-slate-400"}`}>{row.unified_level}</span><span className="min-w-0 flex-1 truncate text-sm text-slate-200">{row.product_title || `Report #${row.id}`}</span><span className="text-[11px] text-slate-500">{row.username}</span><span className="hidden text-[11px] text-slate-500 sm:block">{new Date(row.created_at).toLocaleString()}</span></Link>)}{!rows.length && <p className="px-5 py-10 text-center text-sm text-slate-500">No reports yet.</p>}</div>}

        {tab === "products" && <>
          <form onSubmit={createProduct} className="grid gap-3 border-b border-white/[.07] p-4 sm:grid-cols-[1.4fr_1fr_1fr_.7fr_.6fr_auto] sm:items-end sm:px-5">
            <Field label="Title" value={draft.title} onChange={(event) => setDraft({ ...draft, title: event.target.value })} required placeholder="Wireless headphones" />
            <Field label="Category" value={draft.category} onChange={(event) => setDraft({ ...draft, category: event.target.value })} placeholder="Electronics" />
            <Field label="Brand" value={draft.brand} onChange={(event) => setDraft({ ...draft, brand: event.target.value })} placeholder="Optional" />
            <Field label="Price" type="number" min="0" step="0.01" value={draft.price} onChange={(event) => setDraft({ ...draft, price: event.target.value })} placeholder="0.00" />
            <Field label="Currency" value={draft.currency} onChange={(event) => setDraft({ ...draft, currency: event.target.value.toUpperCase().slice(0, 3) })} />
            <SubmitButton className="!px-4 !py-2.5"><Plus size={15} />Add</SubmitButton>
          </form>
          <div className="divide-y divide-white/[.06]">{rows.map((row) => <div key={row.id} className="flex flex-wrap items-center gap-3 px-4 py-3 sm:px-5">{row.image_url ? <img src={row.image_url} alt="" className="size-9 rounded-lg object-cover" /> : <div className="grid size-9 place-items-center rounded-lg border border-white/10 text-[10px] text-slate-500">—</div>}<div className="min-w-0 flex-1"><div className="truncate text-sm text-slate-100">{row.title || row.external_id}</div><div className="text-[11px] text-slate-500">{row.category || "uncategorised"} · {row.price ?? "no price"} {row.currency}</div></div><label className="flex items-center gap-1.5 text-[11px] text-slate-400"><input type="checkbox" checked={row.is_active} onChange={(event) => patchProduct(row.id, { is_active: event.target.checked })} className="accent-[#f49a66]" />active</label><button onClick={() => removeProduct(row.id)} title="Delete product" className="rounded-lg p-2 text-slate-500 transition hover:bg-rose-400/10 hover:text-rose-200"><Trash2 size={15} /></button></div>)}{!rows.length && <p className="px-5 py-10 text-center text-sm text-slate-500">No products yet. Add one above, or run the catalogue import command.</p>}</div>
        </>}
      </>}
    </Panel>
  </>;
}
