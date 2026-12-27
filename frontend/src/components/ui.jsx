import { AlertCircle, LoaderCircle, ShieldAlert } from "lucide-react";

export function PageLoader({ label = "Loading" }) {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center gap-3 text-sm text-slate-400">
      <LoaderCircle className="animate-spin text-[#f49a66]" size={28} />
      <span>{label}</span>
    </div>
  );
}

export function ErrorBanner({ children, onDismiss }) {
  if (!children) return null;
  return (
    <div role="alert" className="flex items-start gap-3 rounded-xl border border-rose-400/20 bg-rose-400/10 px-4 py-3 text-sm text-rose-200">
      <AlertCircle size={18} className="mt-0.5 shrink-0 text-rose-200" />
      <div className="flex-1">{children}</div>
      {onDismiss && <button onClick={onDismiss} className="text-rose-200 hover:text-slate-100">Dismiss</button>}
    </div>
  );
}

export function PageHeading({ eyebrow, title, description, action }) {
  return (
    <div className="mb-8 flex flex-col justify-between gap-5 border-b border-white/[.07] pb-6 sm:mb-9 sm:flex-row sm:items-end sm:pb-7">
      <div>
        {eyebrow && <div className="mb-2.5 text-[9px] font-semibold uppercase tracking-[.24em] text-[#f49a66]">{eyebrow}</div>}
        <h1 className="text-[clamp(2rem,4vw,3.25rem)] font-medium leading-[1.02] tracking-[-.055em] text-white">{title}</h1>
        {description && <p className="mt-3 max-w-2xl text-[13px] leading-6 text-slate-400 sm:text-sm">{description}</p>}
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
      {hint && <span className="mt-1.5 block text-xs text-slate-400">{hint}</span>}
    </label>
  );
}

export function SectionTitle({ icon: Icon, title, description }) {
  return (
    <div className="mb-5 flex items-start gap-3">
      {Icon && <div className="rounded-xl border border-[#f49a66]/15 bg-[#f49a66]/[.07] p-2.5 text-[#f49a66]"><Icon size={18} /></div>}
      <div>
        <h2 className="font-semibold text-slate-100">{title}</h2>
        {description && <p className="mt-1 text-xs leading-5 text-slate-400">{description}</p>}
      </div>
    </div>
  );
}

export function EmptyState({ title = "No analysis yet", description = "Run an analysis to see your listing signals here." }) {
  return (
    <div className="flex flex-col items-center justify-center px-5 py-14 text-center">
      <div className="mb-4 rounded-2xl border border-white/10 bg-white/[.035] p-4 text-[#f49a66]"><ShieldAlert size={24} /></div>
      <h3 className="font-semibold text-slate-200">{title}</h3>
      <p className="mt-2 max-w-sm text-sm leading-6 text-slate-400">{description}</p>
    </div>
  );
}

export function SubmitButton({ children, loading, disabled = false, className = "", ...props }) {
  return (
    <button
      className={`inline-flex items-center justify-center gap-2 rounded-xl bg-[#f49a66] px-5 py-3 text-sm font-semibold text-[#21130e] shadow-lg shadow-black/20 transition hover:bg-[#ffb17e] disabled:cursor-not-allowed disabled:opacity-60 ${className}`}
      disabled={loading || disabled}
      {...props}
    >
      {loading && <LoaderCircle size={16} className="animate-spin" />}
      {children}
    </button>
  );
}
