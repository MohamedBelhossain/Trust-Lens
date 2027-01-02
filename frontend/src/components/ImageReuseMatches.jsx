import { ExternalLink, Images, Repeat2 } from "lucide-react";

/**
 * Where the submitted image appears: catalogue products and earlier reports.
 * A match is evidence that the same picture circulates, not proof of fraud.
 */
export default function ImageReuseMatches({ reuse }) {
  if (!reuse) return null;
  const matches = reuse.matches || [];
  return (
    <section className="panel p-5 sm:p-6">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[.16em] text-[#f49a66]"><Images size={14} />Image reuse</div>
          <h2 className="mt-2 text-base font-semibold text-slate-100">{reuse.sentence}</h2>
          <p className="mt-1 text-xs text-slate-400">
            Compared {reuse.products_compared} catalogue image(s) and {reuse.reports_compared} earlier review(s) with a perceptual hash and a MobileNetV2 embedding.
          </p>
        </div>
        <div className="rounded-xl border border-white/10 bg-white/[.03] px-3 py-2 text-center">
          <div className="text-lg font-semibold text-slate-100">{reuse.same_image_count}</div>
          <div className="text-[9px] uppercase tracking-[.14em] text-slate-500">same image</div>
        </div>
      </div>

      {matches.length ? (
        <ul className="mt-4 divide-y divide-white/[.06]">
          {matches.map((match, index) => (
            <li key={`${match.kind}-${match.product_id || match.report_id}-${index}`} className="flex items-center gap-3 py-2.5">
              {match.image_url ? (
                <img src={match.image_url} alt="" className="size-11 rounded-lg border border-white/10 object-cover" />
              ) : (
                <div className="grid size-11 place-items-center rounded-lg border border-white/10 bg-white/[.03] text-slate-500"><Repeat2 size={16} /></div>
              )}
              <div className="min-w-0 flex-1">
                <div className="truncate text-sm text-slate-100">{match.title}</div>
                <div className="text-[11px] text-slate-500">
                  {match.kind === "catalog" ? "Catalogue" : "Earlier review"} · {match.category || match.level || "image"}
                  {match.price != null && ` · ${match.price} ${match.currency || ""}`.trimEnd()}
                  {match.hash_distance != null && ` · ${match.hash_distance}/64 bits different`}
                </div>
              </div>
              <span className={`shrink-0 rounded-full px-2.5 py-1 text-[10px] font-semibold ${match.same_image ? "bg-rose-400/10 text-rose-200" : "bg-white/[.05] text-slate-300"}`}>
                {match.same_image ? "same image" : `similar ${Math.round((match.similarity || 0) * 100)}% — not the same picture`}
              </span>
              {match.image_url && <a href={match.image_url} target="_blank" rel="noreferrer" title="Open the matched image" className="shrink-0 rounded-lg p-1.5 text-slate-500 transition hover:text-slate-200"><ExternalLink size={14} /></a>}
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-4 rounded-xl border border-white/[.07] bg-white/[.02] px-3.5 py-3 text-xs leading-5 text-slate-400">
          No product in the catalogue and no earlier review contains this picture. TRUSTLENS cannot confirm an image is unused, only that it was not found here.
        </p>
      )}
    </section>
  );
}
