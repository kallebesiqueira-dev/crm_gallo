/** One number that matters, with its name above it. */
export function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="magic rounded-3xl bg-card p-5">
      <div className="text-sm text-muted-foreground">{label}</div>
      <div className="mt-2 font-display text-2xl font-semibold tabular-nums tracking-tight sm:text-3xl">{value}</div>
    </div>
  );
}
