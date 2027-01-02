# TRUSTLENS browser extension (Manifest V3)

The popup reads the product page you are on — title, price, currency and the main image — sends the image to the TRUSTLENS API, and shows the verdict in the popup: review priority, the reuse sentence, and the listings where the same image appears.

Nothing runs in the background: the page is read only when you open the popup, and the API token stays in this browser's extension storage.

## Load it

1. Start the API (`python manage.py runserver`) and the app (`npm run dev`).
2. Open `chrome://extensions`, enable **Developer mode**, choose **Load unpacked**, select this folder.
3. Open the popup, press the gear, and fill in:
   - **API address**: `http://127.0.0.1:8000/api`
   - **API token**: the token issued when you sign in to TRUSTLENS (`POST /api/auth/login/` returns it; the app stores it under `trustlens.token` in local storage)
   - **App address**: `http://localhost:5173`
4. Open any product page and press **Check this product**.

## What it reads

| Field | Source, in order |
| --- | --- |
| Title | JSON-LD `Product.name`, Open Graph `og:title`, first `h1`, page title |
| Price | JSON-LD `offers.price` / `lowPrice`, `product:price:amount`, microdata, then common price markup |
| Currency | JSON-LD `priceCurrency`, `product:price:currency` |
| Image | `og:image`, JSON-LD `image`, then the largest image on the page |

The server validates the file type and size again; the extension only saves the user a copy-paste.

## Permissions and why

- `activeTab`, `tabs`: find the product page you are looking at.
- `scripting`, `content_scripts` on `http/https`: read the four fields above.
- `storage`: keep the API address and token locally.
- `host_permissions: <all_urls>`: needed to fetch the page image before uploading it, since the image usually lives on the shop's own domain.

## Verification status

The extraction and the popup were exercised end to end against the running API on a local product page: title "iPhone 13 Pro 128GB", price 149 USD, image read from Open Graph, then a real `POST /api/analysis/scan-image/` returning **HIGH, priority 94**, with "This image also appears in 4 other listings in TRUSTLENS" and the matches listed. Screenshots: `docs/screenshots/08-extension-page.png` and `09-extension-verdict.png`.

**What is not proven here:** loading the unpacked extension inside Chrome. This sandbox's Chrome build (159) ignores `--load-extension` and refuses to register the extension, so the popup was rendered in a normal page with the extension APIs stubbed while every other part — page extraction, image download, API call, verdict rendering — was real. Loading it from `chrome://extensions` on a normal desktop Chrome is the remaining step to confirm in the browser itself.
