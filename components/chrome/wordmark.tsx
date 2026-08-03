/**
 * Wordmark. The glyph is a staff-gauge segment: three painted bands with the
 * waterline cutting across the lowest one. Same object the hero is built from.
 */
export function Wordmark({ className = "" }: { className?: string }) {
  return (
    <span className={`inline-flex items-center gap-2.5 ${className}`}>
      <svg
        width="16"
        height="24"
        viewBox="0 0 16 24"
        aria-hidden="true"
        className="shrink-0"
      >
        <rect x="0.5" y="0.5" width="15" height="23" fill="none" stroke="currentColor" />
        <rect x="0.5" y="16" width="15" height="7.5" fill="var(--color-river)" />
        <path d="M0 16h4l4-2 4 2h4" fill="none" stroke="currentColor" strokeWidth="1" />
        <path d="M0 4.5h5M0 9.5h5M0 14.5h5" stroke="currentColor" strokeWidth="1" />
      </svg>
      <span className="display text-[1.0625rem] font-extrabold tracking-tight">
        Sailab Nazar
      </span>
    </span>
  );
}
