import type { NextConfig } from "next";

/**
 * Production posture. The app ships no user accounts and no third-party
 * scripts, so the headers below are deliberately strict: the only remote
 * origins it needs are the CARTO basemap tiles behind the district map and
 * the prediction service named in NEXT_PUBLIC_API_URL.
 */

const api = process.env.NEXT_PUBLIC_API_URL ?? "";
const dev = process.env.NODE_ENV !== "production";

// Development needs two things production must never ship: 'unsafe-eval',
// because HMR and React Refresh execute modules through eval, and a
// websocket origin for the dev overlay. Without them the client bundle
// never runs, the page serves its server-rendered markup, and interactive
// components — the gauge hero first — quietly stop responding.
const csp = [
  "default-src 'self'",
  // next/font inlines its faces; Leaflet injects its own style element.
  "style-src 'self' 'unsafe-inline'",
  // Next's inline bootstrap needs 'unsafe-inline' in the script slot.
  `script-src 'self' 'unsafe-inline'${dev ? " 'unsafe-eval'" : ""}`,
  "img-src 'self' data: blob: https://*.basemaps.cartocdn.com",
  `connect-src 'self'${api ? ` ${api}` : ""}${dev ? " ws: http://localhost:* http://127.0.0.1:*" : ""}`,
  "font-src 'self' data:",
  "frame-ancestors 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "object-src 'none'",
].join("; ");

const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  productionBrowserSourceMaps: false,
  experimental: {
    // Recharts and Leaflet are the two heavy imports on /dashboard.
    optimizePackageImports: ["recharts", "react-leaflet"],
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "Content-Security-Policy", value: csp },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "X-Frame-Options", value: "DENY" },
          {
            key: "Permissions-Policy",
            value: "camera=(), microphone=(), geolocation=(), interest-cohort=()",
          },
          {
            key: "Strict-Transport-Security",
            value: "max-age=63072000; includeSubDomains; preload",
          },
        ],
      },
    ];
  },
};

export default nextConfig;
