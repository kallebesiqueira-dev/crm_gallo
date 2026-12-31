import Link from "next/link";
import { type LucideIcon } from "lucide-react";
import { Button } from "@/components/ui/button";
import { EggShape } from "@/components/dashboard/egg";
import { cn } from "@/lib/utils";

interface EmptyStateProps {
  icon?: LucideIcon;
  title: string;
  description?: string;
  actionLabel?: string;
  actionHref?: string;
  /** For a card among others, not a whole screen. */
  compact?: boolean;
}

/** Nothing here yet: an egg still in its shell, with the thing it will hold. */
export function EmptyState({ icon: Icon, title, description, actionLabel, actionHref, compact }: EmptyStateProps) {
  return (
    <div className={cn("flex flex-col items-center justify-center gap-4 px-4 text-center", compact ? "py-8" : "py-16")}>
      <div className="relative">
        <EggShape
          stage="new"
          className={cn("w-auto drop-shadow-[0_10px_10px_rgba(23,13,31,0.18)]", compact ? "h-14" : "h-24")}
        />
        {Icon && (
          <Icon
            aria-hidden
            className={cn(
              "absolute left-1/2 top-[60%] -translate-x-1/2 -translate-y-1/2 text-ink/60",
              compact ? "h-5 w-5" : "h-8 w-8",
            )}
          />
        )}
      </div>
      <div className="max-w-sm">
        <p className={cn("text-balance", compact ? "text-sm text-muted-foreground" : "font-display text-xl font-semibold tracking-tight")}>
          {title}
        </p>
        {description && <p className="mt-1 text-sm text-muted-foreground">{description}</p>}
      </div>
      {actionLabel && actionHref && (
        <Button asChild>
          <Link href={actionHref}>{actionLabel}</Link>
        </Button>
      )}
    </div>
  );
}
