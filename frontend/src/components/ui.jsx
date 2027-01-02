import { AlertCircle } from "lucide-react";

/* ── Loading ───────────────────────────────────────────────── */

export function Skeleton({ className = "", style }) {
  return <div className={`skeleton ${className}`} style={style} aria-hidden="true" />;
}

/** A quiet skeleton of the page that is arriving, so nothing jumps. */
export function PageLoader({ label = "Loading" }) {
  return (
    <div className="page py-10 sm:py-14" role="status" aria-live="polite" aria-label={label}>
      <Skeleton className="h-3 w-24" />
      <Skeleton className="mt-5 h-10 w-[min(420px,72%)]" />
      <Skeleton className="mt-3 h-4 w-[min(520px,86%)]" />
      <div className="mt-10 grid gap-4 sm:grid-cols-2">
        <Skeleton className="h-44" />
        <Skeleton className="h-44" />
      </div>
      <span className="sr-only">{label}</span>
    </div>
  );
}

/* ── Feedback ──────────────────────────────────────────────── */

export function ErrorBanner({ children, onDismiss }) {
  if (!children) return null;
  return (
    <div
      role="alert"
      className="rise flex items-start gap-3 rounded-[12px] border border-[color-mix(in_srgb,var(--color-high)_22%,transparent)] bg-[var(--color-high-soft)] px-4 py-3 text-[0.9375rem] leading-6 text-[var(--color-high)]"
    >
      <AlertCircle size={18} className="mt-0.5 shrink-0" strokeWidth={1.8} />
      <div className="flex-1">{children}</div>
      {onDismiss && (
        <button type="button" onClick={onDismiss} className="text-[0.8125rem] font-medium underline underline-offset-2">
          Dismiss
        </button>
      )}
    </div>
  );
}

export function Notice({ children }) {
  if (!children) return null;
  return (
    <div className="rounded-[12px] border border-[var(--color-line)] bg-[var(--color-accent-soft)] px-4 py-3 text-[0.9375rem] leading-6 text-[var(--color-accent-ink)]">
      {children}
    </div>
  );
}

/* ── Structure ─────────────────────────────────────────────── */

export function PageHeading({ eyebrow, title, description, action }) {
  return (
    <header className="mb-8 border-b border-[var(--color-line)] pb-6 sm:mb-10 sm:pb-8">
      <div className="flex flex-col gap-6 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0">
          {eyebrow && <div className="eyebrow mb-3">{eyebrow}</div>}
          <h1 className="h1">{title}</h1>
          {description && <p className="small measure mt-3">{description}</p>}
        </div>
        {action && <div className="shrink-0">{action}</div>}
      </div>
    </header>
  );
}

export function Panel({ children, className = "", as: Tag = "section", ...props }) {
  return <Tag className={`card ${className}`} {...props}>{children}</Tag>;
}

export function SectionTitle({ icon: Icon, title, description, action }) {
  return (
    <div className="mb-6 flex items-start justify-between gap-4">
      <div className="flex items-start gap-3">
        {Icon && <Icon size={18} strokeWidth={1.7} className="mt-0.5 shrink-0 text-[var(--color-ink-faint)]" />}
        <div>
          <h2 className="h3">{title}</h2>
          {description && <p className="small mt-1.5 measure">{description}</p>}
        </div>
      </div>
      {action}
    </div>
  );
}

export function Field({ label, hint, className = "", id, ...props }) {
  const inputId = id || (label ? `f-${label.toLowerCase().replace(/[^a-z0-9]+/g, "-")}` : undefined);
  return (
    <div className={`block ${className}`}>
      <label className="field-label" htmlFor={inputId}>{label}</label>
      <input id={inputId} className="field" {...props} />
      {hint && <span className="field-hint block">{hint}</span>}
    </div>
  );
}

export function SelectField({ label, hint, className = "", children, ...props }) {
  return (
    <div className={`block ${className}`}>
      <label className="field-label" htmlFor={props.id}>{label}</label>
      <select className="field" {...props}>{children}</select>
      {hint && <span className="field-hint block">{hint}</span>}
    </div>
  );
}

export function EmptyState({ title = "No analysis yet", description = "Run an analysis to see your listing signals here.", action }) {
  return (
    <div className="flex flex-col items-center px-6 py-14 text-center">
      <div className="mb-4 grid size-11 place-items-center rounded-full border border-[var(--color-line)] bg-[var(--color-paper)]">
        <span className="size-1.5 rounded-full bg-[var(--color-ink-faint)]" />
      </div>
      <h3 className="h3">{title}</h3>
      <p className="small measure-tight mt-2">{description}</p>
      {action && <div className="mt-6">{action}</div>}
    </div>
  );
}

/* ── Buttons ───────────────────────────────────────────────── */

export function SubmitButton({ children, loading, disabled = false, className = "", ...props }) {
  return (
    <button
      type="submit"
      className={`btn btn-primary ${className}`}
      disabled={loading || disabled}
      aria-busy={loading || undefined}
      {...props}
    >
      {loading && <span className="size-3.5 animate-spin rounded-full border-[1.5px] border-current border-t-transparent" />}
      {children}
    </button>
  );
}

/* ── Risk levels ───────────────────────────────────────────── */

const levelClass = {
  HIGH: "level level-high",
  MEDIUM: "level level-mid",
  LOW: "level level-low",
  UNKNOWN: "level level-unknown",
};

export function LevelChip({ level = "UNKNOWN", className = "" }) {
  const key = String(level || "UNKNOWN").toUpperCase();
  return (
    <span className={`chip ${levelClass[key] || levelClass.UNKNOWN} ${className}`}>
      <span className="size-1.5 rounded-full bg-current opacity-80" />
      {key}
    </span>
  );
}

export function levelTone(level) {
  return {
    HIGH: "text-[var(--color-high)]",
    MEDIUM: "text-[var(--color-mid)]",
    LOW: "text-[var(--color-low)]",
    UNKNOWN: "text-[var(--color-ink-mute)]",
  }[level] || "text-[var(--color-ink-mute)]";
}
