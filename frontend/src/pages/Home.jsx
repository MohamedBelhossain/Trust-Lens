import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, ArrowRight, Clock3, ScanSearch, ShieldCheck, Store } from "lucide-react";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api, { getApiError, listFromResponse } from "../services/api.js";
import RiskScore from "../components/RiskScore.jsx";
import { EmptyState, ErrorBanner, PageHeading, PageLoader, Panel } from "../components/ui.jsx";

function riskTone(level) {
  return level === "HIGH" ? "text-rose-200 bg-rose-400/10" : level === "MEDIUM" ? "text-amber-200 bg-amber-400/10" : "text-teal-200 bg-teal-300/10";
}

export default function Home() {
  const [reports, setReports] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/analysis/history/")
      .then(({ data }) => { setReports(listFromResponse(data)); setTotalCount(data.count ?? listFromResponse(data).length); })
      .catch((reason) => setError(getApiError(reason)))
      .finally(() => setLoading(false));
  }, []);

  const stats = useMemo(() => ({
    total: totalCount,
    high: reports.filter((item) => item.risk_level === "HIGH").length,
    suspicious: reports.filter((item) => item.fraud_prediction === "Suspicious").length,
    average: reports.length ? Math.round(reports.reduce((sum, item) => sum + (item.risk_score ?? 0), 0) / reports.length) : null,
  }), [reports, totalCount]);

  const trend = useMemo(() => {
    const buckets = new Map();
    reports.slice(0, 24).reverse().forEach((report) => {
      const day = new Date(report.created_at).toLocaleDateString(undefined, { month: "short", day: "numeric" });
      if (!buckets.has(day)) buckets.set(day, { date: day, analyses: 0, risk: 0 });
      const row = buckets.get(day);
      row.analyses += 1;
      row.risk += report.risk_score ?? 0;
    });
    return [...buckets.values()].map((item) => ({ ...item, risk: Math.round(item.risk / item.analyses) }));
  }, [reports]);

  if (loading) return <PageLoader label="Loading your analysis overview" />;

  return (
    <div className="relative">
      <div className="grid-glow pointer-events-none absolute -top-10 right-0 h-64 w-2/3 opacity-70" />
      <PageHeading
        eyebrow="Trust & safety workspace"
        title="Listing intelligence overview"
        description="Review explainable signals across product pricing, seller behavior, destination URLs, and image matches."
        action={<Link to="/analyze" className="inline-flex items-center gap-2 rounded-xl bg-teal-300 px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-teal-200"><ScanSearch size={17} />Analyze a listing</Link>}
      />
      <ErrorBanner>{error}</ErrorBanner>

      <div className="relative grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[
          { label: "Listings reviewed", value: stats.total, detail: "Your saved analyses", icon: ScanSearch, tint: "text-sky-200 bg-sky-400/10" },
          { label: "High review priority", value: stats.high, detail: "Unified score at high level", icon: AlertTriangle, tint: "text-rose-200 bg-rose-400/10" },
          { label: "Suspicious outputs", value: stats.suspicious, detail: "Classifier label only", icon: ShieldCheck, tint: "text-amber-200 bg-amber-400/10" },
          { label: "Average risk score", value: stats.average == null ? "—" : `${stats.average}/100`, detail: "Available saved reports", icon: Store, tint: "text-teal-200 bg-teal-300/10" },
        ].map(({ label, value, detail, icon: Icon, tint }) => (
          <Panel key={label} className="relative p-5">
            <div className="flex items-start justify-between"><div><div className="text-xs text-slate-500">{label}</div><div className="mt-3 text-3xl font-semibold tracking-tight text-white">{value}</div></div><div className={`rounded-xl p-2.5 ${tint}`}><Icon size={18} /></div></div>
            <div className="mt-4 text-xs text-slate-500">{detail}</div>
          </Panel>
        ))}
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-[1.65fr_1fr]">
        <Panel className="min-h-[340px] p-5 sm:p-6">
          <div className="mb-5 flex items-start justify-between gap-4"><div><h2 className="font-semibold text-white">Risk review trend</h2><p className="mt-1 text-xs text-slate-500">Average unified score by analysis day</p></div><div className="rounded-lg border border-slate-700/70 px-2.5 py-1.5 text-[10px] uppercase tracking-wider text-slate-400">Recent reports</div></div>
          {trend.length ? <div className="h-[245px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trend} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
                <defs><linearGradient id="riskFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#2dd4bf" stopOpacity={0.26} /><stop offset="95%" stopColor="#2dd4bf" stopOpacity={0} /></linearGradient></defs>
                <CartesianGrid stroke="#1e293b" strokeDasharray="4 5" vertical={false} />
                <XAxis dataKey="date" tick={{ fill: "#64748b", fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis domain={[0, 100]} tick={{ fill: "#64748b", fontSize: 11 }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={{ background: "#0b1727", border: "1px solid #263449", borderRadius: 12, color: "#e2e8f0" }} />
                <Area type="monotone" dataKey="risk" name="Risk score" stroke="#2dd4bf" strokeWidth={2.5} fill="url(#riskFill)" activeDot={{ r: 5, fill: "#2dd4bf" }} />
              </AreaChart>
            </ResponsiveContainer>
          </div> : <EmptyState title="Your trend starts here" description="Completed analyses will appear in this chart." />}
        </Panel>

        <Panel className="p-5 sm:p-6">
          <div className="mb-4 flex items-center justify-between"><div><h2 className="font-semibold text-white">Latest reviews</h2><p className="mt-1 text-xs text-slate-500">Most recent saved reports</p></div><Link to="/history" className="text-xs text-teal-200 hover:text-teal-100">View all <ArrowRight size={13} className="ml-1 inline" /></Link></div>
          {reports.length ? <div className="divide-y divide-slate-800/80">
            {reports.slice(0, 5).map((report) => <Link key={report.id} to={`/analysis/${report.id}`} className="flex items-center gap-3 py-3 transition hover:bg-white/[.025]">
              <div className="grid size-9 shrink-0 place-items-center rounded-xl bg-slate-800/70 text-teal-200"><Clock3 size={16} /></div>
              <div className="min-w-0 flex-1"><div className="truncate text-sm font-medium text-slate-200">{report.product_title || report.product_id || `Analysis #${report.id}`}</div><div className="mt-1 text-[11px] text-slate-500">{new Date(report.created_at).toLocaleString()}</div></div>
              <div className="text-right"><div className="text-sm font-semibold text-white">{report.risk_score ?? "—"}</div><span className={`mt-1 inline-block rounded-md px-1.5 py-0.5 text-[9px] font-bold ${riskTone(report.risk_level)}`}>{report.risk_level}</span></div>
            </Link>)}
          </div> : <EmptyState title="No saved reviews" description="Start by analyzing a product listing. Reports you save will show up here." />}
        </Panel>
      </div>

      <div className="mt-5 rounded-2xl border border-sky-300/10 bg-sky-300/[.04] px-4 py-3 text-xs leading-5 text-sky-100/70"><ShieldCheck size={14} className="mr-2 inline text-sky-200" />Scores combine model estimates and observed indicators for review prioritization. They are not proof of fraud.</div>
    </div>
  );
}
