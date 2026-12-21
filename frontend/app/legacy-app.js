"use client";

import { useEffect, useState } from "react";
import { BrowserRouter } from "react-router-dom";
import App from "../src/App.jsx";

export default function LegacyApp() {
  const [isMounted, setIsMounted] = useState(false);
  useEffect(() => setIsMounted(true), []);

  if (!isMounted) {
    return (
      <main aria-label="در حال آماده‌سازی محیط کار" className="legacy-app-loading" dir="rtl">
        <span className="legacy-app-loading-mark" aria-hidden="true" />
        <p>در حال آماده‌سازی فضای ایده‌آفرین…</p>
      </main>
    );
  }

  return <BrowserRouter><App /></BrowserRouter>;
}
