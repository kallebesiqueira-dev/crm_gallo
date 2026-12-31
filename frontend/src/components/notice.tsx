import type { ReactNode } from "react";
import { EggShape } from "@/components/dashboard/egg";
import { isDemoNote } from "@/lib/error-text";
import { cn } from "@/lib/utils";

/** One line about what just happened. What the demo keeps closed is not an error. */
export function Notice({
  children,
  tone = "error",
  className,
}: {
  children: ReactNode;
  tone?: "error" | "success";
  className?: string;
}) {
  const demo = isDemoNote(children);
  return (
    <div
      role={demo || tone === "success" ? "status" : "alert"}
      className={cn(
        "flex items-center gap-3 rounded-2xl px-4 py-3 text-sm",
        demo
          ? "bg-sun/20 text-foreground"
          : tone === "success"
            ? "bg-emerald-500/10 text-emerald-800 dark:text-emerald-300"
            : "bg-destructive/10 text-destructive",
        className,
      )}
    >
      {demo && <EggShape stage="won" className="h-7 w-auto shrink-0" />}
      <span className="min-w-0">{children}</span>
    </div>
  );
}
