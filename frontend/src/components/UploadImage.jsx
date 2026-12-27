import { useState } from "react";
import { ImagePlus, Info, LoaderCircle, SearchCheck } from "lucide-react";
import api, { getApiError } from "../services/api.js";
import { Field } from "./ui.jsx";

export default function UploadImage({ enabled, onEnabledChange, values, onChange }) {
  const [image, setImage] = useState(null);
  const [references, setReferences] = useState([]);
  const [threshold, setThreshold] = useState("0.90");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [matches, setMatches] = useState([]);

  async function analyze() {
    if (!image) { setError("Choose a product image to analyze."); return; }
    setLoading(true);
    setError("");
    const payload = new FormData();
    payload.append("image", image);
    payload.append("threshold", threshold);
    references.forEach((file) => payload.append("references", file));
    try {
      const { data } = await api.post("/image/analyze/", payload);
      onChange("image_similarity_score", String(data.image_similarity_score));
      onChange("number_of_similar_images", String(data.number_of_similar_images));
      onChange("image_reuse_detected", data.image_reuse_detected);
      onChange("similarity_threshold_result", data.similarity_threshold_result);
      setMatches(data.matches || []);
    } catch (reason) {
      setError(getApiError(reason));
    } finally { setLoading(false); }
  }

  return (
    <div className="rounded-2xl border border-slate-700/70 bg-slate-950/35 p-4 sm:p-5">
      <div className="flex items-start justify-between gap-4">
        <div className="flex gap-3">
          <div className="rounded-xl bg-violet-400/10 p-2.5 text-violet-200"><ImagePlus size={18} /></div>
          <div><h3 className="text-sm font-semibold text-slate-100">Person 1 image analysis</h3><p className="mt-1 max-w-xl text-xs leading-5 text-slate-500">Compare a product image with reference images you provide. References are processed for this request and are not stored.</p></div>
        </div>
        <label className="flex shrink-0 items-center gap-2 text-xs text-slate-300"><input type="checkbox" checked={enabled} onChange={(event) => onEnabledChange(event.target.checked)} className="accent-teal-300" />Add results</label>
      </div>
      {enabled && <div className="mt-5 space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Product image" type="file" accept="image/*" onChange={(event) => setImage(event.target.files?.[0] || null)} />
          <Field label="Reference images (optional, select multiple)" type="file" accept="image/*" multiple onChange={(event) => setReferences(Array.from(event.target.files || []))} />
          <Field label="Similarity threshold (0–1)" type="number" min="0" max="1" step="0.01" value={threshold} onChange={(event) => setThreshold(event.target.value)} />
          <div className="flex items-end"><button type="button" onClick={analyze} disabled={loading} className="inline-flex items-center gap-2 rounded-xl border border-violet-300/30 bg-violet-300/10 px-4 py-2.5 text-xs font-semibold text-violet-100 hover:bg-violet-300/15 disabled:opacity-50">{loading ? <LoaderCircle size={15} className="animate-spin" /> : <SearchCheck size={15} />}{loading ? "Comparing images…" : "Analyze image"}</button></div>
        </div>
        {error && <div role="alert" className="rounded-lg border border-rose-400/20 bg-rose-400/10 p-3 text-xs text-rose-100">{error}</div>}
        {values.image_similarity_score !== "" && <div className="rounded-lg border border-teal-300/15 bg-teal-300/[.04] p-3 text-xs text-teal-100">Best match: {(Number(values.image_similarity_score) * 100).toFixed(1)}% · {values.number_of_similar_images} reference image(s) met the threshold · reuse {values.image_reuse_detected ? "detected" : "not detected"}.</div>}
        {matches.length > 0 && <ul className="space-y-1 text-[11px] text-slate-400">{matches.slice(0, 5).map((match, index) => <li key={`${match.reference}-${index}`}>{match.reference}: {(match.similarity_score * 100).toFixed(1)}%</li>)}</ul>}
        <div className="flex items-start gap-2 rounded-lg bg-sky-400/5 p-3 text-[11px] leading-5 text-sky-200/80"><Info size={14} className="mt-0.5 shrink-0" />No reference collection is bundled. With no references, the tool records an explicit zero match score. The similarity score is a screening signal, not proof of image ownership or fraud.</div>
      </div>}
    </div>
  );
}
