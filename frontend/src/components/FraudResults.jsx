import { BadgeCheck, CircleHelp, ShieldAlert } from "lucide-react";

export default function FraudResults({ prediction, probability, calibrated }) {
  const suspicious = prediction === "Suspicious";
  const known = prediction === "Suspicious" || prediction === "Legitimate";
  const Icon = suspicious ? ShieldAlert : known ? BadgeCheck : CircleHelp;
  const notEnough = prediction === "Not enough evidence";
  const heading = suspicious ? "Suspicious signals found" : known ? "No suspicious class detected" : notEnough ? "Image alone can't verify this shop" : prediction || "Not evaluated";
  const detail = suspicious
    ? "Review the supporting evidence before deciding whether to proceed."
    : known
      ? "This model output is one signal and does not guarantee the listing is safe."
      : notEnough
        ? "No known flagged image matched. Add the shop URL for a broader scam check."
        : "The classifier result is unavailable for this report.";

  const tone = suspicious ? "text-[var(--color-high)]" : known ? "text-[var(--color-low)]" : "text-[var(--color-ink-soft)]";

  return (
    <section className="card card-pad">
      <div className="flex items-start gap-3">
        <Icon size={18} strokeWidth={1.7} className={`mt-0.5 shrink-0 ${tone}`} />
        <div className="min-w-0">
          <h2 className="eyebrow">Scam classifier</h2>
          <div className={`h3 mt-2 ${tone}`}>{heading}</div>
        </div>
      </div>
      {probability != null && (
        <p className="micro mt-4 border-t border-[var(--color-line)] pt-4">
          Suspicious-class estimate{" "}
          <span className="num font-medium text-[var(--color-ink)]">{(probability * 100).toFixed(1)}%</span>
          {calibrated ? " · calibrated" : " · uncalibrated"}
        </p>
      )}
      <p className="small mt-2">{detail}</p>
    </section>
  );
}
