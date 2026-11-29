import { BadgeCheck, ShieldAlert } from "lucide-react";
import { Panel } from "./ui.jsx";

export default function FraudResults({ prediction, probability, calibrated }) {
  const suspicious = prediction === "Suspicious";
  const Icon = suspicious ? ShieldAlert : BadgeCheck;
  return (
    <Panel className="p-5 sm:p-6">
      <div className="flex items-start gap-4">
        <div className={`rounded-xl p-3 ${suspicious ? "bg-rose-400/10 text-rose-300" : "bg-teal-300/10 text-teal-200"}`}><Icon size={21} /></div>
        <div className="min-w-0 flex-1">
          <div className="text-xs uppercase tracking-[.16em] text-slate-500">Classifier output</div>
          <div className={`mt-1 text-lg font-semibold ${suspicious ? "text-rose-200" : "text-teal-100"}`}>{prediction || "Not evaluated"}</div>
          {probability != null && <p className="mt-2 text-xs text-slate-400">Suspicious-class estimate: <span className="font-semibold text-slate-200">{(probability * 100).toFixed(1)}%</span>{calibrated ? " · calibrated" : " · uncalibrated"}</p>}
        </div>
      </div>
      <p className="mt-4 border-t border-slate-800 pt-3 text-xs leading-5 text-slate-500">A model estimate is a review signal, not proof of fraud or counterfeit status.</p>
    </Panel>
  );
}
