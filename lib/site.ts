/**
 * Canonical origin of the deployed site.
 *
 * `NEXT_PUBLIC_SITE_URL` is inlined at build time, and a host can define it
 * as an empty string — Vercel does when the variable exists without a
 * value. `??` does not catch that, so `new URL("")` threw during page-data
 * collection and took the whole build down. Fall back on anything that is
 * not a usable absolute URL, rather than trusting the variable to be sane.
 */

const FALLBACK = "https://sailab-nazar.vercel.app";

function resolve(): string {
  const configured = process.env.NEXT_PUBLIC_SITE_URL?.trim();
  if (!configured) return FALLBACK;

  try {
    return new URL(configured).origin;
  } catch {
    return FALLBACK;
  }
}

export const SITE_URL = resolve();
