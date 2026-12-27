const appUrlInput = document.querySelector("#appUrl");
const button = document.querySelector("#check");
const message = document.querySelector("#message");

chrome.storage.sync.get({ appUrl: "http://localhost:5173" }, ({ appUrl }) => {
  appUrlInput.value = appUrl;
});

button.addEventListener("click", async () => {
  message.textContent = "";
  const appUrl = appUrlInput.value.trim().replace(/\/+$/, "");
  let target;
  try {
    target = new URL(appUrl);
    if (!["http:", "https:"].includes(target.protocol)) throw new Error();
  } catch {
    message.textContent = "Enter a valid HTTP or HTTPS TRUSTLENS app address.";
    return;
  }

  button.disabled = true;
  try {
    await chrome.storage.sync.set({ appUrl: target.origin });
    const [tab] = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
    const page = new URL(tab.url);
    if (!["http:", "https:"].includes(page.protocol)) throw new Error("Open a shop or product page first.");
    target.searchParams.set("url", page.href);
    await chrome.tabs.create({ url: target.href });
    window.close();
  } catch (error) {
    message.textContent = error.message || "Could not open the current page in TRUSTLENS.";
  } finally {
    button.disabled = false;
  }
});
