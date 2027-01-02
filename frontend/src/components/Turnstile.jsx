import { useEffect, useRef } from "react";

/**
 * Cloudflare Turnstile widget (explicit rendering).
 *
 * The widget only proves a human is present; the server decides whether the
 * token is valid. If the script cannot load, the form stays blocked and the
 * caller shows the error instead of silently allowing a submission.
 */
export default function Turnstile({ siteKey, onToken, onError }) {
  const container = useRef(null);
  const widgetId = useRef(null);
  const tokenHandler = useRef(onToken);
  const errorHandler = useRef(onError);
  tokenHandler.current = onToken;
  errorHandler.current = onError;

  useEffect(() => {
    if (!siteKey) return undefined;
    let cancelled = false;

    const render = () => {
      if (cancelled || !window.turnstile || !container.current || widgetId.current !== null) return;
      widgetId.current = window.turnstile.render(container.current, {
        sitekey: siteKey,
        theme: "dark",
        size: "flexible",
        callback: (token) => tokenHandler.current?.(token),
        "expired-callback": () => tokenHandler.current?.(""),
        "error-callback": () => {
          tokenHandler.current?.("");
          errorHandler.current?.("Human verification could not run. Reload the page and try again.");
        },
      });
    };

    if (window.turnstile) {
      render();
    } else {
      const existing = document.getElementById("cf-turnstile-script");
      if (existing) {
        existing.addEventListener("load", render);
      } else {
        const script = document.createElement("script");
        script.id = "cf-turnstile-script";
        script.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
        script.async = true;
        script.defer = true;
        script.onload = render;
        script.onerror = () => errorHandler.current?.("Human verification could not load. Check your connection and reload the page.");
        document.head.appendChild(script);
      }
    }

    return () => {
      cancelled = true;
      if (widgetId.current !== null && window.turnstile?.remove) {
        try { window.turnstile.remove(widgetId.current); } catch { /* widget already gone */ }
        widgetId.current = null;
      }
    };
  }, [siteKey]);

  if (!siteKey) return null;
  return <div ref={container} className="relative flex min-h-[68px] w-full justify-center overflow-hidden py-1" data-testid="turnstile-widget" />;
}
