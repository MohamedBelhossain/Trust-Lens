import { useState } from "react";
import { Info, LoaderCircle, SearchCheck } from "lucide-react";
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
    <div className="rounded-[12px] border border-[var(--color-line)] bg-[var(--color-paper)] p-4 sm:p-5">
      <div className="flex items-start justify-between gap-4">
        <p className="small max-w-[42ch]">
          Compare the listing image with reference images you provide. A match is a warning signal, not proof of a scam.
        </p>
        <label className="flex shrink-0 cursor-pointer items-center gap-2 text-[0.875rem]">
          <input
            type="checkbox"
            checked={enabled}
            onChange={(event) => onEnabledChange(event.target.checked)}
            className="size-4 accent-[var(--color-accent)]"
          />
          Add results
        </label>
      </div>

      {enabled && (
        <div className="mt-5 space-y-5 border-t border-[var(--color-line)] pt-5">
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Listing image" type="file" accept="image/*" onChange={(event) => setImage(event.target.files?.[0] || null)} />
            <Field label="Reference images (optional)" type="file" accept="image/*" multiple onChange={(event) => setReferences(Array.from(event.target.files || []))} />
            <Field label="Similarity threshold (0–1)" type="number" min="0" max="1" step="0.01" value={threshold} onChange={(event) => setThreshold(event.target.value)} />
            <div className="flex items-end">
              <button type="button" onClick={analyze} disabled={loading} className="btn btn-secondary">
                {loading ? <LoaderCircle size={15} className="animate-spin" /> : <SearchCheck size={15} strokeWidth={1.8} />}
                {loading ? "Comparing images…" : "Compare images"}
              </button>
            </div>
          </div>

          {error && <div role="alert" className="rounded-[10px] border border-[color-mix(in_srgb,var(--color-high)_22%,transparent)] bg-[var(--color-high-soft)] px-3.5 py-3 text-[0.875rem] text-[var(--color-high)]">{error}</div>}

          {values.image_similarity_score !== "" && (
            <div className="rounded-[10px] border border-[color-mix(in_srgb,var(--color-low)_22%,transparent)] bg-[var(--color-low-soft)] px-3.5 py-3 text-[0.875rem] leading-6 text-[var(--color-low)]">
              Best match: <span className="num">{(Number(values.image_similarity_score) * 100).toFixed(1)}%</span> ·{" "}
              {values.number_of_similar_images} reference image(s) met the threshold · reuse {values.image_reuse_detected ? "detected" : "not detected"}.
            </div>
          )}

          {matches.length > 0 && (
            <ul className="space-y-1">
              {matches.slice(0, 5).map((match, index) => (
                <li key={`${match.reference}-${index}`} className="micro flex justify-between gap-3">
                  <span className="truncate">{match.reference}</span>
                  <span className="num">{(match.similarity_score * 100).toFixed(1)}%</span>
                </li>
              ))}
            </ul>
          )}

          <div className="flex items-start gap-2 rounded-[10px] border border-[var(--color-line)] bg-[var(--color-surface)] px-3.5 py-3">
            <Info size={14} strokeWidth={1.8} className="mt-0.5 shrink-0 text-[var(--color-ink-faint)]" />
            <p className="micro leading-6">
              No reference collection is bundled. With no references, the tool records an explicit zero match score. The
              similarity score is a screening signal, not proof of image ownership or fraud.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
