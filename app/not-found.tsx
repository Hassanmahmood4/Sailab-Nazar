import Link from "next/link";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Page not found",
  robots: { index: false, follow: false },
};

export default function NotFound() {
  return (
    <section className="mx-auto flex min-h-[70vh] max-w-[1400px] flex-col justify-center px-5 py-20 sm:px-8">
      <p className="mark text-ink-soft">404 · no reading here</p>
      <h1 className="display mt-4 max-w-[18ch] text-[clamp(2rem,5vw,3.5rem)] font-extrabold">
        That page is not on the gauge.
      </h1>
      <p className="mt-5 max-w-[52ch] text-[1rem] leading-relaxed text-ink-soft">
        The address you followed does not match a page on this site. The
        forecast for any covered district is one step away.
      </p>
      <div className="mt-9 flex flex-wrap items-center gap-x-7 gap-y-4">
        <Link
          href="/dashboard"
          className="rounded-[8px] border border-ink bg-river px-6 py-3 text-[1rem] font-semibold text-ink transition-colors duration-150 ease-[var(--ease-out-quart)] hover:bg-ink hover:text-bone"
        >
          Check flood risk
        </Link>
        <Link
          href="/"
          className="rounded-[4px] text-[0.9375rem] font-medium text-ink-soft transition-colors duration-150 hover:text-ink"
        >
          Back to the landing page
        </Link>
      </div>
    </section>
  );
}
