/** The LinkedIn mark, without its box. */
export function LinkedInIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className={className} aria-hidden="true">
      <path d="M5.34 3.5a2.09 2.09 0 1 1 0 4.18 2.09 2.09 0 0 1 0-4.18ZM3.54 9.25h3.6V20.8h-3.6V9.25ZM9.4 9.25h3.45v1.58h.05c.48-.91 1.66-1.87 3.41-1.87 3.65 0 4.32 2.4 4.32 5.52v6.32h-3.6v-5.6c0-1.34-.02-3.06-1.86-3.06-1.87 0-2.16 1.46-2.16 2.96v5.7H9.4V9.25Z" />
    </svg>
  );
}
