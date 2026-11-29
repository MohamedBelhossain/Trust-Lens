import { ImagePlus, Info } from "lucide-react";
import { Field } from "./ui.jsx";

export default function UploadImage({ enabled, onEnabledChange, values, onChange }) {
  return (
    <div className="rounded-2xl border border-slate-700/70 bg-slate-950/35 p-4 sm:p-5">
      <div className="flex items-start justify-between gap-4">
        <div className="flex gap-3">
          <div className="rounded-xl bg-violet-400/10 p-2.5 text-violet-200"><ImagePlus size={18} /></div>
          <div>
            <h3 className="text-sm font-semibold text-slate-100">Person 1 image results</h3>
            <p className="mt-1 max-w-xl text-xs leading-5 text-slate-500">Pass the existing image module's output fields into the shared analysis contract.</p>
          </div>
        </div>
        <label className="flex shrink-0 items-center gap-2 text-xs text-slate-300">
          <input type="checkbox" checked={enabled} onChange={(event) => onEnabledChange(event.target.checked)} className="accent-teal-300" />
          Add results
        </label>
      </div>
      {enabled && <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Field label="Similarity score (0–1)" type="number" min="0" max="1" step="0.01" placeholder="0.82" value={values.image_similarity_score} onChange={(event) => onChange("image_similarity_score", event.target.value)} />
        <Field label="Similar image count" type="number" min="0" step="1" placeholder="0" value={values.number_of_similar_images} onChange={(event) => onChange("number_of_similar_images", event.target.value)} />
        <label className="flex items-center gap-2 self-end pb-3 text-xs text-slate-300"><input type="checkbox" checked={values.image_reuse_detected} onChange={(event) => onChange("image_reuse_detected", event.target.checked)} className="accent-teal-300" />Image reuse detected</label>
        <label className="flex items-center gap-2 self-end pb-3 text-xs text-slate-300"><input type="checkbox" checked={values.similarity_threshold_result} onChange={(event) => onChange("similarity_threshold_result", event.target.checked)} className="accent-teal-300" />Similarity threshold met</label>
        <div className="flex items-start gap-2 rounded-lg bg-sky-400/5 p-3 text-[11px] leading-5 text-sky-200/80 sm:col-span-2 lg:col-span-4"><Info size={14} className="mt-0.5 shrink-0" />Image extraction is supplied by Person 1. These controls accept that module's result; this React app does not run CV locally.</div>
      </div>}
    </div>
  );
}
