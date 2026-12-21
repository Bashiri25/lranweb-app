"use client";

import { BrowserRouter } from "react-router-dom";
import App from "../src/App.jsx";

/**
 * Temporary migration bridge:
 * keeps the existing React screens working while routes are moved
 * incrementally into the Next.js App Router.
 */
export default function LegacyApp() {
  return (
    <BrowserRouter>
      <App />
    </BrowserRouter>
  );
}
