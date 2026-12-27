import { BadgeCheck, CircleHelp, ShieldAlert } from "lucide-react";
import { Panel } from "./ui.jsx";

export default function FraudResults({ prediction, probability, calibrated }) {
  const suspicious = prediction === "Suspicious";
  const known = prediction === "Suspicious" || prediction === "Legitimate";
  const Icon = suspicious ? ShieldAlert : known ? BadgeCheck : CircleHelp;
  const tone = suspicious ? "rose" : known ? "teal" : "slate";
  const notEnough = prediction === "Not enough evidence";
  const heading = suspicious ? "Suspicious signals found" : known ? "No suspicious class detected" : notEnough ? "Image alone can’t verify this shop" : prediction || "Not evaluated";
  const detail = suspicious
    ? "Review the supporting evidence before deciding whether to proceed."
    : known
      ? "This model output is one signal and does not guarantee the listing is safe."
      : notEnough
        ? "No known flagged image matched. Add the shop URL for a broader scam check."
        : "The classifier result is unavailable for this report.";

  return (
    <Panel className="p-5 sm:p-6">
      <div className="flex items-start gap-4">
        <div className={`grid size-11 shrink-0 place-items-center rounded-xl ${tone === "rose" ? "bg-rose-400/10 text-rose-200" : tone === "teal" ? "bg-teal-300/10 text-teal-300" : "bg-slate-700/50 text-slate-300"}`}><Icon size={20} /></div>
        <div className="min-w-0 flex-1">
          <div className="text-[10px] font-semibold uppercase tracking-[.16em] text-slate-400">Scam classifier</div>
          <div className={`mt-1 text-base font-semibold ${tone === "rose" ? "text-rose-200" : tone === "teal" ? "text-teal-200" : "text-slate-200"}`}>{heading}</div>
          {probability != null && <p className="mt-2 text-xs text-slate-400">Suspicious-class estimate <span className="font-semibold tabular-nums text-slate-200">{(probability * 100).toFixed(1)}%</span>{calibrated ? " · calibrated" : " · uncalibrated"}</p>}
          <p className="mt-2 text-xs leading-5 text-slate-400">{detail}</p>
        </div>
      </div>
    </Panel>
  );
}
