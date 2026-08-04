import type { Metadata, Viewport } from "next";
import { Archivo, Martian_Mono } from "next/font/google";
import { SiteHeader } from "@/components/chrome/site-header";
import "./globals.css";

const archivo = Archivo({
  subsets: ["latin"],
  axes: ["wdth"],
  variable: "--font-archivo",
  display: "swap",
});

const martian = Martian_Mono({
  subsets: ["latin"],
  variable: "--font-martian",
  display: "swap",
});

const SITE = process.env.NEXT_PUBLIC_SITE_URL ?? "https://sailab-nazar.vercel.app";

const DESCRIPTION =
  "Flood risk forecasts for every district in Pakistan, built from river gauge readings, rainfall, and terrain.";

export const metadata: Metadata = {
  metadataBase: new URL(SITE),
  title: {
    default: "Sailab Nazar — flood risk by district, Pakistan",
    template: "%s · Sailab Nazar",
  },
  description: DESCRIPTION,
  applicationName: "Sailab Nazar",
  keywords: [
    "flood risk",
    "Pakistan",
    "Indus",
    "river gauge",
    "monsoon",
    "forecast",
    "district",
  ],
  alternates: { canonical: "/" },
  openGraph: {
    type: "website",
    siteName: "Sailab Nazar",
    title: "Sailab Nazar — flood risk by district, Pakistan",
    description: DESCRIPTION,
    url: SITE,
    locale: "en_PK",
  },
  twitter: {
    card: "summary_large_image",
    title: "Sailab Nazar — flood risk by district, Pakistan",
    description: DESCRIPTION,
  },
  robots: {
    index: true,
    follow: true,
    googleBot: { index: true, follow: true, "max-image-preview": "large" },
  },
};

export const viewport: Viewport = {
  themeColor: "#eef4f8",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={`${archivo.variable} ${martian.variable}`}>
      <body className="min-h-dvh antialiased">
        <a
          href="#main"
          className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-[8px] focus:border focus:border-ink focus:bg-bone-raised focus:px-4 focus:py-2 focus:text-sm focus:font-medium"
        >
          Skip to content
        </a>
        <SiteHeader />
        {/* The footer is not global chrome. It is the landing page's closing
            argument — scene, call to action, and sources — and /dashboard is a
            tool that should end at the answer. See app/page.tsx. */}
        <main id="main">{children}</main>
      </body>
    </html>
  );
}
