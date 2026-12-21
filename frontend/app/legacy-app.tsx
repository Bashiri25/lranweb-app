"use client";

import { useEffect, useState } from "react";
import { BrowserRouter } from "react-router-dom";
import App from "../src/App.jsx";

/**
 * Temporary migration bridge:
 * keeps the existing React screens working while routes are moved
 * incrementally into the Next.js App Router.
 *
 * BrowserRouter is mounted only after hydration because it depends on
 * browser history APIs and must not be rendered during server prerendering.
 */
export default function LegacyApp() {
  const [isMounted, setIsMounted] = useState(false);

  useEffect(() => {
    setIsMounted(true);
  }, []);

  if (!isMounted) {
    return (
      <main
        aria-label="در حال آماده‌سازی محیط کار"
        className="legacy-app-loading"
        dir="rtl"
      >
        <span className="legacy-app-loading-mark" aria-hidden="true" />
        <p>در حال آماده‌سازی فضای ایده‌آفرین…</p>
      </main>
    );
  }

  return (
    <BrowserRouter>
      <App />
    </BrowserRouter>
  );
}
