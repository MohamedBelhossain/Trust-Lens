# Person 1 image intelligence

This package compares one listing image against reference images provided by the caller. It uses a DCT perceptual hash and normalized RGB histograms. No pretrained model, external image fetch, or stored reference collection is required.

Install the project requirements at the repository root, then use the CLI:

```bash
python -m person1_image_intelligence.main product.jpg catalog-a.jpg catalog-b.png --threshold 0.90
```

The output includes the best similarity, reuse decision, count of references above threshold, and per-reference scores. To save it, add `--output result.json`.

The callable interface is:

```python
from person1_image_intelligence import analyze_image

result = analyze_image("product.jpg", ["catalog-a.jpg", "catalog-b.png"])
```

The React dashboard calls authenticated `POST /api/image/analyze/` using multipart fields `image`, zero or more repeated `references`, and an optional numeric `threshold`. Each uploaded image is limited to 10 MB and a request accepts at most 20 references. Files are analyzed in memory and are not persisted.

The algorithm is a baseline for near-duplicate screening. Changes in crop, rotation, overlays, or image quality can affect scores. A similarity result is not proof of reuse, ownership, or fraud. Evaluate thresholds on a representative labeled pair set before operational use; `src.evaluation.evaluate_matches` reports thresholded precision, recall, and accuracy.
