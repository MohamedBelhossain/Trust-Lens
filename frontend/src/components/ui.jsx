import { AlertCircle, LoaderCircle, ShieldAlert } from "lucide-react";

export function PageLoader({ label = "Loading" }) {
  return (
    <div className="flex min-h-[70vh] flex-col items-center justify-center gap-3 text-sm text-slate-400">
      <LoaderCircle className="animate-spin text-teal-300" size={28} />
      <span>{label}</span>
    </div>
  );
}

export function ErrorBanner({ children, onDismiss }) {
  if (!children) return null;
  return (
    <div role="alert" className="flex items-start gap-3 rounded-xl border border-rose-400/20 bg-rose-400/10 px-4 py-3 text-sm text-rose-100">
      <AlertCircle size={18} className="mt-0.5 shrink-0 text-rose-300" />
      <div className="flex-1">{children}</div>
      {onDismiss && <button onClick={onDismiss} className="text-rose-200 hover:text-white">Dismiss</button>}
    </div>
  );
}

export function PageHeading({ eyebrow, title, description, action }) {
  return (
    <div className="mb-7 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
      <div>
        {eyebrow && <div className="mb-2 text-[11px] font-bold uppercase tracking-[.22em] text-teal-300">{eyebrow}</div>}
        <h1 className="text-2xl font-semibold tracking-tight text-white sm:text-3xl">{title}</h1>
        {description && <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">{description}</p>}
      </div>
      {action}
    </div>
  );
}

export function Panel({ children, className = "", ...props }) {
  return <section className={`panel ${className}`} {...props}>{children}</section>;
}

export function Field({ label, hint, className = "", ...props }) {
  return (
    <label className={`block ${className}`}>
      <span className="mb-2 block text-xs font-medium text-slate-300">{label}</span>
      <input className="field" {...props} />
      {hint && <span className="mt-1.5 block text-xs text-slate-500">{hint}</span>}
    </label>
  );
}

export function SectionTitle({ icon: Icon, title, description }) {
  return (
    <div className="mb-5 flex items-start gap-3">
      {Icon && <div className="rounded-xl bg-teal-300/10 p-2.5 text-teal-200"><Icon size={18} /></div>}
      <div>
        <h2 className="font-semibold text-white">{title}</h2>
        {description && <p className="mt-1 text-xs leading-5 text-slate-400">{description}</p>}
      </div>
    </div>
  );
}

export function EmptyState({ title = "No analysis yet", description = "Run an analysis to see your listing signals here." }) {
  return (
    <div className="flex flex-col items-center justify-center px-5 py-14 text-center">
      <div className="mb-4 rounded-2xl border border-slate-700/70 bg-slate-900/70 p-4 text-teal-200"><ShieldAlert size={24} /></div>
      <h3 className="font-semibold text-slate-200">{title}</h3>
      <p className="mt-2 max-w-sm text-sm leading-6 text-slate-500">{description}</p>
    </div>
  );
}

export function SubmitButton({ children, loading, disabled = false, className = "", ...props }) {
  return (
    <button
      className={`inline-flex items-center justify-center gap-2 rounded-xl bg-teal-300 px-5 py-3 text-sm font-semibold text-slate-950 shadow-lg shadow-teal-950/20 transition hover:bg-teal-200 disabled:cursor-not-allowed disabled:opacity-60 ${className}`}
      disabled={loading || disabled}
      {...props}
    >
      {loading && <LoaderCircle size={16} className="animate-spin" />}
      {children}
    </button>
  );
}
