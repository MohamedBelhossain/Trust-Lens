import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Image as ImageIcon, PackageCheck, Search } from "lucide-react";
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
  if (error || !product) return <><ErrorBanner>{error || "Product not found."}</ErrorBanner><Link to="/" className="mt-4 inline-flex items-center gap-2 text-sm text-teal-300"><ArrowLeft size={15} />Back to catalogue</Link></>;

  return (
    <div className="mx-auto max-w-5xl">
      <Link to="/" className="mb-5 inline-flex items-center gap-2 text-xs text-slate-400 hover:text-teal-300"><ArrowLeft size={15} />Back to catalogue</Link>
      <div className="grid gap-7 lg:grid-cols-2">
        <div className="overflow-hidden rounded-3xl border border-slate-800 bg-[#10171e]">
          {product.image_url ? <img src={product.image_url} alt={product.title} className="aspect-square w-full object-cover" /> : <div className="grid aspect-square place-items-center text-slate-300"><ImageIcon size={48} /></div>}
        </div>
        <div className="flex flex-col justify-center py-2">
          <div className="text-[10px] font-bold uppercase tracking-[.2em] text-teal-300">{product.category}</div>
          <h1 className="mt-3 text-3xl font-semibold leading-tight text-slate-100 sm:text-4xl">{product.title}</h1>
          {product.brand && <p className="mt-2 text-sm text-slate-400">by {product.brand}</p>}
          <div className="mt-6 flex items-baseline gap-2 text-2xl font-semibold text-slate-100">{product.price == null ? "Price not set" : `${product.currency} ${Number(product.price).toFixed(2)}`} {product.price_is_demo && <span className="rounded-full bg-amber-300/10 px-2 py-1 text-[9px] font-bold uppercase tracking-wide text-amber-200">Sample price</span>}</div>
          <p className="mt-5 whitespace-pre-line text-sm leading-7 text-slate-400">{product.description || "No product description is available."}</p>
          <div className="mt-7 flex flex-wrap gap-3"><div className="inline-flex items-center gap-2 rounded-xl border border-slate-800 bg-slate-900 px-4 py-3 text-xs text-slate-300"><PackageCheck size={16} className="text-teal-300" />Catalogue item</div><Link to="/" className="inline-flex items-center gap-2 rounded-xl bg-teal-300 px-4 py-3 text-xs font-semibold text-slate-950"><Search size={15} />Search similar items</Link></div>
        </div>
      </div>
    </div>
  );
}
