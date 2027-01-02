/**
 * Extracts the evidence a product page shows: title, price, currency and the
 * main image. It reads what is on the page (JSON-LD, Open Graph, microdata,
 * then common markup) and nothing else; no page is modified.
 */
function firstMatch(selectors) {
  for (const selector of selectors) {
    const node = document.querySelector(selector);
    const value = node?.getAttribute("content") || node?.textContent;
    if (value && value.trim()) return value.trim();
  }
  return "";
}

function jsonLdProducts() {
  const out = [];
  for (const script of document.querySelectorAll('script[type="application/ld+json"]')) {
    try {
      const data = JSON.parse(script.textContent);
      const queue = Array.isArray(data) ? [...data] : [data];
      while (queue.length) {
        const node = queue.shift();
        if (!node || typeof node !== "object") continue;
        if (Array.isArray(node)) { queue.push(...node); continue; }
        out.push(node);
        if (node["@graph"]) queue.push(...node["@graph"]);
      }
    } catch { /* a broken block should not break the page */ }
  }
  return out.filter((node) => /product/i.test(String(node["@type"] || "")));
}

function parsePrice(text) {
  if (!text) return null;
  const cleaned = String(text).replace(/[^\d.,-]/g, "").replace(/(\d)[.,](\d{3})\b/g, "$1$2").replace(",", ".");
  const value = Number.parseFloat(cleaned);
  return Number.isFinite(value) && value > 0 ? value : null;
}

function extract() {
  const products = jsonLdProducts();
  const offer = products.map((node) => node.offers).flat().filter(Boolean)[0] || {};
  const ldPrice = parsePrice(offer.price ?? offer.lowPrice ?? products[0]?.price);
  const ldCurrency = (offer.priceCurrency || products[0]?.priceCurrency || "").toString().toUpperCase().slice(0, 3);
  const ldImage = [].concat(products[0]?.image || []).map((image) => (typeof image === "string" ? image : image?.url)).filter(Boolean)[0];
  const ldTitle = products[0]?.name;

  const metaPrice = parsePrice(firstMatch([
    'meta[property="product:price:amount"]', 'meta[property="og:price:amount"]', 'meta[itemprop="price"]',
    '[itemprop="price"]', '[data-price]', '[data-product-price]', ".price", "#price", ".product-price",
  ]));
  const metaCurrency = firstMatch(['meta[property="product:price:currency"]', 'meta[property="og:price:currency"]', 'meta[itemprop="priceCurrency"]']).toUpperCase().slice(0, 3);

  const title = (ldTitle || firstMatch(['meta[property="og:title"]', "h1"]) || document.title || "").trim();
  const image = firstMatch(['meta[property="og:image"]', 'meta[name="twitter:image"]']) || ldImage || largestImage();

  return {
    url: location.href,
    domain: location.hostname,
    title,
    price: ldPrice ?? metaPrice ?? null,
    currency: ldCurrency || metaCurrency || "",
    image_url: image ? new URL(image, location.href).href : "",
  };
}

function largestImage() {
  let best = null;
  for (const image of document.images) {
    const area = (image.naturalWidth || 0) * (image.naturalHeight || 0);
    if (area > 20000 && (!best || area > best.area)) best = { src: image.currentSrc || image.src, area };
  }
  return best?.src || "";
}

// The listener only exists inside the extension; the extraction itself is a
// plain function so it can also be exercised in a page without the extension API.
if (typeof chrome !== "undefined" && chrome.runtime?.onMessage) {
  chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
    if (message?.type === "TRUSTLENS_EXTRACT") {
      try { sendResponse({ ok: true, data: extract() }); }
      catch (error) { sendResponse({ ok: false, error: String(error) }); }
    }
    return true;
  });
}
