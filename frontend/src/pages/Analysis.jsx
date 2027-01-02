import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, ChevronDown } from "lucide-react";
import api, { getApiError } from "../services/api.js";
import UploadImage from "../components/UploadImage.jsx";
import ShopSignals from "../components/ShopSignals.jsx";
import { ErrorBanner, Field, PageHeading, SectionTitle, SelectField, SubmitButton } from "../components/ui.jsx";

const initial = {
  product_id: "", listing_id: "", title: "", category: "", price: "", currency: "USD", average_market_price: "", url: "", url_domain_age: "",
  seller_id: "", seller_account_age: "", seller_listing_count: "", seller_previous_reports: "", seller_suspicious_listings: "", seller_listing_frequency: "",
};
const initialShopSignals = {
  shop_card_payment: "", shop_refund_payment: "", shop_cash_on_delivery: "", shop_crypto_payment: "",
  shop_has_logo: "", shop_has_trustpilot: "", shop_has_sitejabber: "", shop_in_tranco: "",
  shop_contact_email_type: "", shop_domain_age_signal: "", shop_trustpilot_score: "", shop_tranco_rank: "",
  shop_ssl_issuer: "", shop_ssl_organization: "", shop_ssl_org_id: "",
};
const shopBooleanFields = new Set([
  "shop_card_payment", "shop_refund_payment", "shop_cash_on_delivery", "shop_crypto_payment",
  "shop_has_logo", "shop_has_trustpilot", "shop_has_sitejabber", "shop_in_tranco",
]);
const shopNumericFields = new Set([
  "shop_contact_email_type", "shop_domain_age_signal", "shop_trustpilot_score", "shop_tranco_rank", "shop_ssl_org_id",
]);

export default function Analysis() {
  const [form, setForm] = useState(initial);
  const [imageEnabled, setImageEnabled] = useState(false);
  const [advanced, setAdvanced] = useState(false);
  const [shopSignals, setShopSignals] = useState(initialShopSignals);
  const [image, setImage] = useState({ image_similarity_score: "", number_of_similar_images: "", image_reuse_detected: false, similarity_threshold_result: false });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  const update = (key) => (event) => setForm((state) => ({ ...state, [key]: event.target.value }));
  const updateImage = (key, value) => setImage((state) => ({ ...state, [key]: value }));
  const updateShopSignal = (key, value) => setShopSignals((state) => ({ ...state, [key]: value }));

  async function submit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);
    const numeric = (value) => value === "" ? undefined : Number(value);
    const payload = {
      product: {
        product_id: form.product_id || undefined,
        listing_id: form.listing_id || undefined,
        title: form.title,
        category: form.category,
        price: Number(form.price),
        currency: form.currency,
        average_market_price: numeric(form.average_market_price),
        url: form.url,
        url_domain_age: numeric(form.url_domain_age),
      },
      seller: {
        seller_id: form.seller_id || undefined,
        seller_account_age: numeric(form.seller_account_age),
        seller_listing_count: numeric(form.seller_listing_count),
        seller_previous_reports: numeric(form.seller_previous_reports),
        seller_suspicious_listings: numeric(form.seller_suspicious_listings),
        seller_listing_frequency: numeric(form.seller_listing_frequency),
      },
    };
    const suppliedShopSignals = Object.fromEntries(Object.entries(shopSignals).flatMap(([key, value]) => {
      if (value === "") return [];
      if (shopBooleanFields.has(key)) return [[key, value === "true"]];
      if (shopNumericFields.has(key)) return [[key, Number(value)]];
      return [[key, value.trim()]];
    }));
    if (Object.keys(suppliedShopSignals).length) payload.product.shop_signals = suppliedShopSignals;
    for (const [key, value] of Object.entries(payload.seller)) if (value === undefined) delete payload.seller[key];
    if (imageEnabled) {
      payload.image_analysis = {
        ...image,
        image_similarity_score: numeric(image.image_similarity_score) ?? null,
        number_of_similar_images: numeric(image.number_of_similar_images) ?? null,
      };
    }
    try {
      const { data } = await api.post("/analysis/complete/", payload);
      navigate(`/analysis/${data.id}`, { state: { record: data } });
    } catch (reason) {
      setError(getApiError(reason));
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <PageHeading
        eyebrow="Full scam review"
        title="Build an evidence report"
        description="Add listing, seller, price and image evidence when a quick link or image check needs more context."
      />
      <ErrorBanner>{error}</ErrorBanner>

      <form onSubmit={submit} className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1.55fr)_minmax(0,.8fr)] lg:items-start">
        <div className="space-y-6">
          <section className="card card-pad">
            <SectionTitle title="Product and listing" description="Enter the observed offer and a comparable market price if you have one." />
            <div className="grid gap-5 sm:grid-cols-2">
              <Field label="Product title" placeholder="Wireless noise-cancelling headphones" value={form.title} onChange={update("title")} />
              <Field label="Category" placeholder="Electronics" value={form.category} onChange={update("category")} />
              <Field label="Listed price" type="number" min="0.01" step="0.01" required placeholder="129.99" value={form.price} onChange={update("price")} />
              <SelectField label="Price currency" value={form.currency} onChange={update("currency")}>
                {[
                  ["AUD", "AUD — Australian dollar"], ["BRL", "BRL — Brazilian real"], ["CAD", "CAD — Canadian dollar"],
                  ["CLP", "CLP — Chilean peso"], ["EUR", "EUR — Euro"], ["GBP", "GBP — British pound"],
                  ["HKD", "HKD — Hong Kong dollar"], ["INR", "INR — Indian rupee"], ["JPY", "JPY — Japanese yen"],
                  ["MAD", "MAD — Moroccan dirham"], ["MXN", "MXN — Mexican peso"], ["PHP", "PHP — Philippine peso"],
                  ["PKR", "PKR — Pakistani rupee"], ["PLN", "PLN — Polish złoty"], ["TRY", "TRY — Turkish lira"],
                  ["USD", "USD — US dollar"], ["ZAR", "ZAR — South African rand"],
                ].map(([code, label]) => <option key={code} value={code}>{label}</option>)}
              </SelectField>
              <SelectField label="How long has the seller existed?" className="sm:col-span-2" value={form.seller_account_age} onChange={update("seller_account_age")}>
                <option value="">I don't know</option>
                <option value="15">Less than a month</option>
                <option value="90">One to six months</option>
                <option value="270">Six to twelve months</option>
                <option value="540">More than a year</option>
              </SelectField>
            </div>

            <button
              type="button"
              onClick={() => setAdvanced((value) => !value)}
              aria-expanded={advanced}
              className="mt-6 flex w-full items-center justify-between gap-3 rounded-[10px] border border-[var(--color-line)] bg-[var(--color-paper)] px-4 py-3 text-left transition-colors hover:border-[var(--color-line-strong)]"
            >
              <span>
                <span className="block text-[0.9375rem] font-medium">Optional details</span>
                <span className="micro">Listing IDs, market price, shop signals and seller history.</span>
              </span>
              <ChevronDown size={16} strokeWidth={1.8} className={`shrink-0 text-[var(--color-ink-mute)] transition-transform duration-200 ${advanced ? "rotate-180" : ""}`} />
            </button>

            {advanced && (
              <div className="mt-6 grid gap-5 border-t border-[var(--color-line)] pt-6 sm:grid-cols-2">
                <Field label="Product ID" placeholder="SKU-10482" value={form.product_id} onChange={update("product_id")} />
                <Field label="Listing ID" placeholder="LIST-2024-09" value={form.listing_id} onChange={update("listing_id")} />
                <Field label="Market comparison price" type="number" min="0" step="0.01" placeholder="199.99" value={form.average_market_price} onChange={update("average_market_price")} />
                <Field label="Product URL" type="url" placeholder="market.example/item" value={form.url} onChange={update("url")} />
                <Field label="Domain age in days" type="number" min="0" step="1" placeholder="Optional trusted source" value={form.url_domain_age} onChange={update("url_domain_age")} />
                <Field label="Seller ID" placeholder="SELLER-81" value={form.seller_id} onChange={update("seller_id")} />
              </div>
            )}
          </section>

          {advanced && <ShopSignals values={shopSignals} onChange={updateShopSignal} />}

          {advanced && (
            <section className="card card-pad">
              <SectionTitle title="Seller context" description="Missing values are supported. No single seller indicator determines a fraud finding." />
              <div className="grid gap-5 sm:grid-cols-2">
                <Field label="Account age (days)" type="number" min="0" placeholder="365" value={form.seller_account_age} onChange={update("seller_account_age")} />
                <Field label="Active listings" type="number" min="0" placeholder="24" value={form.seller_listing_count} onChange={update("seller_listing_count")} />
                <Field label="Previous reports" type="number" min="0" placeholder="0" value={form.seller_previous_reports} onChange={update("seller_previous_reports")} />
                <Field label="Suspicious listings" type="number" min="0" placeholder="0" value={form.seller_suspicious_listings} onChange={update("seller_suspicious_listings")} />
                <Field label="Listings per week" type="number" min="0" step="0.1" placeholder="2.5" value={form.seller_listing_frequency} onChange={update("seller_listing_frequency")} />
              </div>
            </section>
          )}

          <section className="card card-pad">
            <SectionTitle title="Image evidence" description="Compare the product image with references and include the result in this report." />
            <UploadImage enabled={imageEnabled} onEnabledChange={setImageEnabled} values={image} onChange={updateImage} />
          </section>
        </div>

        <aside className="space-y-4 lg:sticky lg:top-24">
          <section className="card card-pad">
            <h2 className="h2">Before you analyze</h2>
            <ol className="mt-5 space-y-3 border-t border-[var(--color-line)] pt-5">
              {[
                "Market price gives the anomaly detector a comparable reference.",
                "Seller and URL outputs are indicators for analyst review, not verdicts.",
                "Image comparisons use only the reference files you upload for this request.",
              ].map((line, index) => (
                <li key={line} className="flex gap-3">
                  <span className="num mt-0.5 text-[0.8125rem] font-medium text-[var(--color-ink-faint)]">{String(index + 1).padStart(2, "0")}</span>
                  <span className="small">{line}</span>
                </li>
              ))}
            </ol>
            <p className="micro mt-5 rounded-[10px] border border-[var(--color-line)] bg-[var(--color-paper)] px-3.5 py-3 leading-6">
              The ML-dependent report requires trained model artifacts. If they are not installed, the API returns an
              actionable unavailable response.
            </p>
            <SubmitButton loading={loading} className="mt-5 w-full">
              Generate risk report <ArrowRight size={16} strokeWidth={1.8} />
            </SubmitButton>
          </section>
          <p className="micro px-1">
            Reports are saved to your account history. Use only authorized listing and seller information.
          </p>
        </aside>
      </form>
    </>
  );
}
