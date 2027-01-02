import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Image as ImageIcon, Search } from "lucide-react";
import api, { getApiError } from "../services/api.js";
import { ErrorBanner, PageLoader } from "../components/ui.jsx";

export default function ProductDetail() {
  const { id } = useParams();
  const [product, setProduct] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get(`/catalog/products/${id}/`)
      .then(({ data }) => setProduct(data))
      .catch((reason) => setError(getApiError(reason)))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return <PageLoader label="Loading product details" />;
  if (error || !product) return (
    <>
      <ErrorBanner>{error || "Product not found."}</ErrorBanner>
      <Link to="/" className="btn btn-ghost btn-sm mt-4"><ArrowLeft size={15} strokeWidth={1.8} /> Back to catalogue</Link>
    </>
  );

  return (
    <div className="mx-auto max-w-[900px]">
      <Link to="/" className="btn btn-ghost btn-sm -ml-2 mb-5"><ArrowLeft size={15} strokeWidth={1.8} /> Back to catalogue</Link>
      <div className="grid gap-8 lg:grid-cols-2">
        <div className="card overflow-hidden">
          {product.image_url ? (
            <img src={product.image_url} alt={product.title} width="640" height="640" className="aspect-square w-full object-cover" />
          ) : (
            <div className="grid aspect-square place-items-center text-[var(--color-ink-faint)]"><ImageIcon size={40} strokeWidth={1.4} /></div>
          )}
        </div>
        <div className="flex flex-col justify-center py-2">
          <div className="eyebrow">{product.category}</div>
          <h1 className="h1 mt-3">{product.title}</h1>
          {product.brand && <p className="small mt-2">by {product.brand}</p>}
          <div className="mt-6 flex items-baseline gap-2 text-[1.5rem] font-medium">
            {product.price == null ? "Price not set" : `${product.currency} ${Number(product.price).toFixed(2)}`}
            {product.price_is_demo && <span className="chip level-mid">Sample price</span>}
          </div>
          <p className="body-text mt-5 whitespace-pre-line">{product.description || "No product description is available."}</p>
          <div className="mt-7 flex flex-wrap gap-3">
            <span className="chip !min-h-11 !px-4">Catalogue item</span>
            <Link to="/" className="btn btn-primary"><Search size={15} strokeWidth={1.8} />Search similar items</Link>
          </div>
        </div>
      </div>
    </div>
  );
}
