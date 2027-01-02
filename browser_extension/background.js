/** Keeps the toolbar badge in step with the last verdict for this tab. */
chrome.runtime.onMessage.addListener((message, sender) => {
  if (message?.type === "TRUSTLENS_VERDICT" && sender.tab?.id != null) {
    const level = message.level || "UNKNOWN";
    const colour = level === "HIGH" ? "#e11d48" : level === "MEDIUM" ? "#f59e0b" : level === "LOW" ? "#14b8a6" : "#64748b";
    chrome.action.setBadgeBackgroundColor({ color: colour, tabId: sender.tab.id });
    chrome.action.setBadgeText({ text: level === "UNKNOWN" ? "?" : String(message.score ?? level.slice(0, 1)), tabId: sender.tab.id });
  }
});
