import Link from "next/link";
import { Wordmark } from "./wordmark";

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-40 border-b border-rule bg-bone/92 backdrop-blur-[2px]">
      <div className="mx-auto flex h-14 max-w-[1400px] items-center justify-between px-5 sm:px-8">
        <Link
          href="/"
          className="rounded-[4px] text-ink transition-opacity duration-150 hover:opacity-70"
        >
          <Wordmark />
          <span className="sr-only">Home</span>
        </Link>

        <nav className="flex items-center gap-1.5 sm:gap-5">
          <Link
            href="/#how-it-works"
            className="hidden rounded-[4px] px-1 py-2 text-[0.8125rem] text-ink-soft transition-colors duration-150 hover:text-ink sm:inline-block"
          >
            How it works
          </Link>
          <Link
            href="/#the-record"
            className="hidden rounded-[4px] px-1 py-2 text-[0.8125rem] text-ink-soft transition-colors duration-150 hover:text-ink sm:inline-block"
          >
            The record
          </Link>
          <Link
            href="/dashboard"
            className="rounded-[8px] border border-ink bg-river px-3.5 py-1.5 text-[0.8125rem] font-semibold text-ink transition-colors duration-150 hover:bg-ink hover:text-bone"
          >
            Check flood risk
          </Link>
        </nav>
      </div>
    </header>
  );
}
