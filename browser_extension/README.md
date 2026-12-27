# TRUSTLENS browser extension (early preview)

This Manifest V3 popup opens the active shop or product page in the TRUSTLENS web app. The web app performs the scan after the user signs in, so the extension does not keep an API token.

## Load in Chrome or Chromium

1. Open `chrome://extensions` and enable Developer mode.
2. Choose **Load unpacked** and select this directory.
3. Set the app address in the popup if TRUSTLENS is hosted somewhere other than `http://localhost:5173`.
4. Open a public shop/product page and choose **Review current page**.

This preview hands the URL to the app; it does not scan pages in the background. Keep the app origin set to a TRUSTLENS deployment you control.
