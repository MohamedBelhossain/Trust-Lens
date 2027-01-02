import { Link } from "react-router-dom";
import { ArrowUpRight, Image as ImageIcon } from "lucide-react";

export default function ProductCard({ product, similarity }) {
  return (
    <Link to={`/products/${product.id}`} className="card hover-lift group block overflow-hidden">
      <div className="relative aspect-[4/3] overflow-hidden bg-[var(--color-paper-deep)]">
        {product.image_url ? (
          <img src={product.image_url} alt={product.title} width="480" height="360" loading="lazy" className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-[1.02]" />
        ) : (
          <div className="grid h-full place-items-center text-[var(--color-ink-faint)]"><ImageIcon size={30} strokeWidth={1.4} /></div>
        )}
        {similarity != null && (
          <span className="chip absolute left-3 top-3 !border-transparent bg-[var(--color-surface)]/95 backdrop-blur">
            {Math.round(similarity * 100)}% visual match
          </span>
        )}
        {product.price_is_demo && (
          <span className="chip level-mid absolute right-3 top-3 !border-transparent">Sample price</span>
        )}
      </div>
      <div className="p-4">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="truncate text-[0.9375rem] font-medium">{product.title}</div>
            <div className="micro mt-0.5 truncate">{product.brand || product.category}</div>
          </div>
          <ArrowUpRight size={15} strokeWidth={1.8} className="mt-0.5 shrink-0 text-[var(--color-ink-faint)] transition-colors group-hover:text-[var(--color-accent)]" />
        </div>
        <div className="mt-4 flex items-end justify-between gap-2">
          <div className="text-[0.9375rem] font-medium">
            {product.price == null ? "Price not set" : `${product.currency || "USD"} ${Number(product.price).toFixed(2)}`}
          </div>
          <div className="micro max-w-[50%] truncate text-right">{product.category?.split(">").at(-1)?.trim()}</div>
        </div>
      </div>
    </Link>
  );
}
