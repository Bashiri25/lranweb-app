/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  // Legacy React Router screens live under src/pages; only App Router
  // files explicitly named page.js/layout.js should be treated as routes.
  pageExtensions: ["page.js", "layout.js"],
};

module.exports = nextConfig;
