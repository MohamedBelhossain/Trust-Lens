import { Link } from "react-router-dom";
import { ArrowUpRight, Image as ImageIcon } from "lucide-react";

export default function ProductCard({ product, similarity }) {
  return (
    <Link to={`/products/${product.id}`} className="group overflow-hidden rounded-2xl border border-slate-800 bg-[#10171e] transition duration-200 hover:-translate-y-1 hover:border-teal-200/25 hover:shadow-xl hover:shadow-black/20">
      <div className="relative aspect-[4/3] overflow-hidden bg-slate-900">
        {product.image_url ? <img src={product.image_url} alt={product.title} loading="lazy" className="h-full w-full object-cover transition duration-500 group-hover:scale-[1.035]" /> : <div className="grid h-full place-items-center text-slate-300"><ImageIcon size={34} /></div>}
        {similarity != null && <span className="absolute left-3 top-3 rounded-full border border-white/10 bg-slate-900/80 px-2.5 py-1 text-[10px] font-semibold text-teal-200 backdrop-blur">{Math.round(similarity * 100)}% visual match</span>}
        {product.price_is_demo && <span className="absolute right-3 top-3 rounded-full bg-amber-300/90 px-2 py-1 text-[9px] font-bold uppercase tracking-wide text-slate-950">Sample price</span>}
      </div>
      <div className="p-4">
        <div className="flex items-start justify-between gap-3"><div className="min-w-0"><div className="truncate text-sm font-semibold text-slate-100">{product.title}</div><div className="mt-1 truncate text-[11px] text-slate-400">{product.brand || product.category}</div></div><ArrowUpRight size={15} className="mt-0.5 shrink-0 text-slate-400 transition group-hover:text-teal-300" /></div>
        <div className="mt-4 flex items-end justify-between gap-2"><div className="text-sm font-semibold text-slate-200">{product.price == null ? "Price not set" : `${product.currency || "USD"} ${Number(product.price).toFixed(2)}`}</div><div className="max-w-[50%] truncate text-right text-[10px] text-slate-400">{product.category.split(">").at(-1)?.trim()}</div></div>
      </div>
    </Link>
  );
}
