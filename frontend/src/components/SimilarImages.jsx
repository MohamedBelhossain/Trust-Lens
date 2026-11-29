import { Images, SearchCheck } from "lucide-react";
import { Panel } from "./ui.jsx";

export default function SimilarImages({ imageAnalysis }) {
  if (!imageAnalysis) {
    return <Panel className="p-5"><div className="flex items-center gap-3 text-slate-400"><Images size={18} /><span className="text-sm">No image results were supplied.</span></div></Panel>;
  }
  const score = imageAnalysis.similarity_score ?? imageAnalysis.image_similarity_score;
  const reuse = imageAnalysis.image_reuse_detected;
  const count = imageAnalysis.number_of_similar_images;
  return (
    <Panel className="p-5">
      <div className="mb-4 flex items-center gap-2 text-sm font-semibold text-white"><SearchCheck size={17} className="text-violet-200" />Image intelligence</div>
      <div className="grid grid-cols-2 gap-3">
        <div className="rounded-xl bg-slate-950/50 p-3"><div className="text-[10px] uppercase tracking-widest text-slate-500">Similarity</div><div className="mt-1 text-lg font-semibold text-white">{score == null ? "—" : `${(score * 100).toFixed(0)}%`}</div></div>
        <div className="rounded-xl bg-slate-950/50 p-3"><div className="text-[10px] uppercase tracking-widest text-slate-500">Similar images</div><div className="mt-1 text-lg font-semibold text-white">{count ?? "—"}</div></div>
        <div className="col-span-2 flex items-center justify-between rounded-xl bg-slate-950/50 p-3 text-xs"><span className="text-slate-400">Image reuse</span><span className={reuse ? "text-rose-200" : "text-teal-200"}>{reuse == null ? "Not provided" : reuse ? "Detected" : "Not detected"}</span></div>
      </div>
    </Panel>
  );
}
