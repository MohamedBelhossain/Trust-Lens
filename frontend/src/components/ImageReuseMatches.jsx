import { ExternalLink, Repeat2 } from "lucide-react";

/**
 * Where the submitted image appears: catalogue products and earlier reports.
 * A match is evidence that the same picture circulates, not proof of fraud.
 */
export default function ImageReuseMatches({ reuse }) {
  if (!reuse) return null;
  const matches = reuse.matches || [];

  return (
    <section className="card card-pad">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="eyebrow">Image reuse</h2>
          <p className="serif mt-2 text-[1.25rem] leading-[1.4] tracking-[-0.01em] text-[var(--color-ink)]">{reuse.sentence}</p>
          <p className="micro mt-2">
            Compared {reuse.products_compared} catalogue image(s) and {reuse.reports_compared} earlier review(s) with a perceptual hash and a MobileNetV2 embedding.
          </p>
        </div>
        <div className="shrink-0 border-l border-[var(--color-line)] pl-4 text-right">
          <div className="num text-[1.5rem] font-medium leading-none">{reuse.same_image_count}</div>
          <div className="mt-1 text-[0.75rem] leading-tight text-[var(--color-ink-mute)]">same<br />image</div>
        </div>
      </div>

      {matches.length ? (
        <ul className="mt-6 divide-y divide-[var(--color-line)] border-t border-[var(--color-line)]">
          {matches.map((match, index) => (
            <li key={`${match.kind}-${match.product_id || match.report_id}-${index}`} className="flex items-center gap-3 py-3">
              {match.image_url ? (
                <img src={match.image_url} alt="" width="44" height="44" loading="lazy" className="size-11 shrink-0 rounded-[8px] border border-[var(--color-line)] object-cover" />
              ) : (
                <span className="grid size-11 shrink-0 place-items-center rounded-[8px] border border-[var(--color-line)] bg-[var(--color-paper)] text-[var(--color-ink-faint)]">
                  <Repeat2 size={16} strokeWidth={1.7} />
                </span>
              )}
              <div className="min-w-0 flex-1">
                <div className="truncate text-[0.9375rem] font-medium">{match.title}</div>
                <div className="micro mt-0.5">
                  {match.kind === "catalog" ? "Catalogue" : "Earlier review"} · {match.category || match.level || "image"}
                  {match.price != null && ` · ${match.price} ${match.currency || ""}`.trimEnd()}
                  {match.hash_distance != null && ` · ${match.hash_distance}/64 bits different`}
                </div>
              </div>
              <span className={`chip shrink-0 ${match.same_image ? "level-high" : ""}`}>
                {match.same_image ? "same image" : `similar ${Math.round((match.similarity || 0) * 100)}%`}
              </span>
              {match.image_url && (
                <a href={match.image_url} target="_blank" rel="noreferrer" title="Open the matched image" className="shrink-0 rounded-md p-2 text-[var(--color-ink-faint)] transition-colors hover:text-[var(--color-ink)]">
                  <ExternalLink size={14} strokeWidth={1.8} />
                </a>
              )}
            </li>
          ))}
        </ul>
      ) : (
        <p className="small mt-6 rounded-[10px] border border-[var(--color-line)] bg-[var(--color-paper)] px-4 py-3">
          No product in the catalogue and no earlier review contains this picture. TRUSTLENS cannot confirm an image is unused, only that it was not found here.
        </p>
      )}
    </section>
  );
}
