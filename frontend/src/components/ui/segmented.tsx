import type { ComponentType, ReactNode } from "react";
import { cn } from "@/lib/utils";

/** The one switch between views of a screen: a white pill with the open view in ink. */
export function Segmented<T extends string>({
  options,
  value,
  onChange,
  label,
  className,
}: {
  options: { value: T; label: ReactNode; count?: number; icon?: ComponentType<{ className?: string }> }[];
  value: T;
  onChange: (value: T) => void;
  label?: string;
  className?: string;
}) {
  return (
    <div
      role="group"
      aria-label={label}
      className={cn("flex w-fit max-w-full overflow-x-auto rounded-full bg-card p-1 [scrollbar-width:none]", className)}
    >
      {options.map(({ value: v, label: text, count, icon: Icon }) => (
        <button
          key={v}
          type="button"
          aria-pressed={v === value}
          onClick={() => onChange(v)}
          className={cn(
            "inline-flex h-10 shrink-0 items-center gap-2 rounded-full px-4 text-sm font-medium outline-none transition-colors focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring sm:h-9",
            v === value ? "bg-foreground text-background" : "text-muted-foreground hover:text-foreground",
          )}
        >
          {Icon && <Icon className="h-4 w-4" />}
          {text}
          {count !== undefined && <span className="tabular-nums opacity-70">{count}</span>}
        </button>
      ))}
    </div>
  );
}
