export default function SimilarImages({ imageAnalysis }) {
  if (!imageAnalysis) return null;
  const score = imageAnalysis.similarity_score ?? imageAnalysis.image_similarity_score;
  const reuse = imageAnalysis.image_reuse_detected;
  const count = imageAnalysis.number_of_similar_images;

  return (
    <section className="card card-pad">
      <h2 className="eyebrow">Image reuse check</h2>
      <dl className="mt-5 grid grid-cols-2 gap-x-6 gap-y-4 border-t border-[var(--color-line)] pt-5">
        <div>
          <dt className="micro">Similarity</dt>
          <dd className="num mt-1 text-[1.125rem] font-medium">{score == null ? "—" : `${(score * 100).toFixed(0)}%`}</dd>
        </div>
        <div>
          <dt className="micro">Similar images</dt>
          <dd className="num mt-1 text-[1.125rem] font-medium">{count ?? "—"}</dd>
        </div>
        <div className="col-span-2">
          <dt className="micro">Image reuse</dt>
          <dd className={`mt-1 text-[0.9375rem] font-medium ${reuse ? "text-[var(--color-high)]" : "text-[var(--color-low)]"}`}>
            {reuse == null ? "Not provided" : reuse ? "Detected" : "Not detected"}
          </dd>
        </div>
      </dl>
    </section>
  );
}
