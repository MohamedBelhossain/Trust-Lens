import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, BadgeInfo, ClipboardCheck, PackageSearch, Store } from "lucide-react";
import api, { getApiError } from "../services/api.js";
import UploadImage from "../components/UploadImage.jsx";
import ShopSignals from "../components/ShopSignals.jsx";
import { ErrorBanner, Field, PageHeading, Panel, SectionTitle, SubmitButton } from "../components/ui.jsx";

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
      <PageHeading eyebrow="Full scam review" title="Build an evidence report" description="Add listing, seller, price, and image evidence when a quick URL or image check needs more context." />
      <ErrorBanner>{error}</ErrorBanner>
      <form onSubmit={submit} className="grid gap-5 xl:grid-cols-[1.55fr_.8fr]">
        <div className="space-y-5">
          <Panel className="p-5 sm:p-7">
            <SectionTitle icon={PackageSearch} title="Product and listing" description="Enter the observed offer and a comparable market price if you have one." />
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Product title" placeholder="Wireless noise-cancelling headphones" value={form.title} onChange={update("title")} />
              <Field label="Category" placeholder="Electronics" value={form.category} onChange={update("category")} />
              <Field label="Listed price" type="number" min="0.01" step="0.01" required placeholder="129.99" value={form.price} onChange={update("price")} />
              <label className="block">
                <span className="mb-2 block text-xs font-medium text-slate-300">Price currency</span>
                <select className="field" value={form.currency} onChange={update("currency")}>
                  {[
                    ["AUD", "AUD — Australian dollar"], ["BRL", "BRL — Brazilian real"], ["CAD", "CAD — Canadian dollar"],
                    ["CLP", "CLP — Chilean peso"], ["EUR", "EUR — Euro"], ["GBP", "GBP — British pound"],
                    ["HKD", "HKD — Hong Kong dollar"], ["INR", "INR — Indian rupee"], ["JPY", "JPY — Japanese yen"],
                    ["MAD", "MAD — Moroccan dirham"], ["MXN", "MXN — Mexican peso"], ["PHP", "PHP — Philippine peso"],
                    ["PKR", "PKR — Pakistani rupee"], ["PLN", "PLN — Polish złoty"], ["TRY", "TRY — Turkish lira"],
                    ["USD", "USD — US dollar"], ["ZAR", "ZAR — South African rand"],
                  ].map(([code, label]) => <option key={code} value={code}>{label}</option>)}
                </select>
              </label>
              <label className="block sm:col-span-2">
                <span className="mb-2 block text-xs font-medium text-slate-300">How long has the seller existed?</span>
                <select className="field" value={form.seller_account_age} onChange={update("seller_account_age")}>
                  <option value="">I don't know</option>
                  <option value="15">Less than a month</option>
                  <option value="90">One to six months</option>
                  <option value="270">Six to twelve months</option>
                  <option value="540">More than a year</option>
                </select>
              </label>
              <button type="button" onClick={() => setAdvanced((value) => !value)} className="sm:col-span-2 text-left text-[11px] font-medium text-[#f49a66] transition hover:text-[#ffb17e]">
                {advanced ? "Hide the optional details" : "Advanced (optional): listing IDs, market price, shop signals"}
              </button>
              {advanced && <>
                <Field label="Product ID" placeholder="SKU-10482" value={form.product_id} onChange={update("product_id")} />
                <Field label="Listing ID" placeholder="LIST-2024-09" value={form.listing_id} onChange={update("listing_id")} />
                <Field label="Market comparison price" type="number" min="0" step="0.01" placeholder="199.99" value={form.average_market_price} onChange={update("average_market_price")} />
                <Field label="Product URL" type="url" placeholder="market.example/item" value={form.url} onChange={update("url")} />
                <Field label="Domain age in days" type="number" min="0" step="1" placeholder="Optional trusted source" value={form.url_domain_age} onChange={update("url_domain_age")} />
                <Field label="Seller ID" placeholder="SELLER-81" value={form.seller_id} onChange={update("seller_id")} />
                <Field label="Active listings" type="number" min="0" placeholder="24" value={form.seller_listing_count} onChange={update("seller_listing_count")} />
                <Field label="Previous reports" type="number" min="0" placeholder="0" value={form.seller_previous_reports} onChange={update("seller_previous_reports")} />
                <Field label="Suspicious listings" type="number" min="0" placeholder="0" value={form.seller_suspicious_listings} onChange={update("seller_suspicious_listings")} />
                <Field label="Listings per week" type="number" min="0" step="0.1" placeholder="2.5" value={form.seller_listing_frequency} onChange={update("seller_listing_frequency")} />
              </>}
            </div>
          </Panel>

          {advanced && <ShopSignals values={shopSignals} onChange={updateShopSignal} />}

          {advanced && (
          <Panel className="p-5 sm:p-7">
            <SectionTitle icon={Store} title="Seller context" description="Missing values are supported. No single seller indicator determines a fraud finding." />
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <Field label="Seller ID" placeholder="SELLER-81" value={form.seller_id} onChange={update("seller_id")} />
              <Field label="Account age (days)" type="number" min="0" placeholder="365" value={form.seller_account_age} onChange={update("seller_account_age")} />
              <Field label="Active listings" type="number" min="0" placeholder="24" value={form.seller_listing_count} onChange={update("seller_listing_count")} />
              <Field label="Previous reports" type="number" min="0" placeholder="0" value={form.seller_previous_reports} onChange={update("seller_previous_reports")} />
              <Field label="Suspicious listings" type="number" min="0" placeholder="0" value={form.seller_suspicious_listings} onChange={update("seller_suspicious_listings")} />
              <Field label="Listings per week" type="number" min="0" step="0.1" placeholder="2.5" value={form.seller_listing_frequency} onChange={update("seller_listing_frequency")} />
            </div>
          </Panel>

          )}

          <Panel className="p-5 sm:p-7">
            <SectionTitle icon={ClipboardCheck} title="Image evidence" description="Compare the product image with references and include the result in this report." />
            <UploadImage enabled={imageEnabled} onEnabledChange={setImageEnabled} values={image} onChange={updateImage} />
          </Panel>
        </div>

        <aside className="space-y-5">
          <Panel className="p-5 sm:p-6">
            <div className="mb-4 flex items-center gap-2 text-sm font-semibold text-slate-100"><BadgeInfo size={17} className="text-teal-300" />Before you analyze</div>
            <ul className="space-y-3 text-xs leading-5 text-slate-400">
              <li className="flex gap-2"><span className="text-teal-300">01</span><span>Market price gives the anomaly detector a comparable reference.</span></li>
              <li className="flex gap-2"><span className="text-teal-300">02</span><span>Seller and URL outputs are indicators for analyst review, not verdicts.</span></li>
              <li className="flex gap-2"><span className="text-teal-300">03</span><span>Image comparisons use only the reference files you upload for this request.</span></li>
            </ul>
            <div className="mt-5 rounded-xl border border-amber-300/10 bg-amber-300/[.045] p-3 text-[11px] leading-5 text-amber-200/70">The ML-dependent report requires trained model artifacts. If they are not installed, the API will return an actionable unavailable response.</div>
            <SubmitButton loading={loading} className="mt-5 w-full">Generate risk report <ArrowRight size={16} /></SubmitButton>
          </Panel>
          <div className="rounded-2xl border border-slate-800 bg-slate-900 p-4 text-[11px] leading-5 text-slate-400">Reports are saved to your account history. Use only authorized listing and seller information.</div>
        </aside>
      </form>
    </>
  );
}
