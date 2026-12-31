"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
} from "react";
import { useTranslations } from "next-intl";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { useFocusTrap } from "@/lib/use-focus-trap";

type ConfirmTone = "default" | "danger";

interface ConfirmOptions {
  title?: string;
  description?: string;
  confirmLabel?: string;
  cancelLabel?: string;
  tone?: ConfirmTone;
}

type Resolver = (value: boolean) => void;

const ConfirmContext = createContext<((opts?: ConfirmOptions) => Promise<boolean>) | null>(null);

export function useConfirm() {
  const ctx = useContext(ConfirmContext);
  if (!ctx) throw new Error("useConfirm must be used within <ConfirmProvider>");
  return ctx;
}

/** Replaces native confirm() with a themed, i18n-friendly modal. */
export function ConfirmProvider({ children }: { children: React.ReactNode }) {
  const tCommon = useTranslations("common");
  const [open, setOpen] = useState(false);
  const [opts, setOpts] = useState<ConfirmOptions>({});
  const resolverRef = useRef<Resolver | null>(null);
  const confirmBtnRef = useRef<HTMLButtonElement>(null);
  const dialogRef = useRef<HTMLDivElement>(null);

  const confirm = useCallback((options: ConfirmOptions = {}) => {
    setOpts(options);
    setOpen(true);
    return new Promise<boolean>((resolve) => {
      resolverRef.current = resolve;
    });
  }, []);

  const close = useCallback((value: boolean) => {
    setOpen(false);
    resolverRef.current?.(value);
    resolverRef.current = null;
  }, []);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") close(false);
      if (e.key === "Enter") close(true);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, close]);

  useFocusTrap(dialogRef, open, { initialFocus: confirmBtnRef });

  return (
    <ConfirmContext.Provider value={confirm}>
      {children}
      {open && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-[70] grid place-items-center bg-ink/50 p-4 backdrop-blur-sm"
          onClick={(e) => {
            if (e.target === e.currentTarget) close(false);
          }}
        >
          <div ref={dialogRef} className="gallo-pop w-full max-w-md rounded-[2rem] bg-card p-7 shadow-2xl">
            <h2 className="font-display text-2xl font-semibold leading-tight tracking-tight">{opts.title ?? tCommon("confirmTitle")}</h2>
            {opts.description && (
              <p className="mt-2 text-sm text-muted-foreground">{opts.description}</p>
            )}
            <div className="mt-6 flex justify-end gap-2">
              <Button variant="ghost" onClick={() => close(false)}>
                {opts.cancelLabel ?? tCommon("cancel")}
              </Button>
              <Button
                ref={confirmBtnRef}
                variant={opts.tone === "danger" ? "destructive" : "default"}
                  onClick={() => close(true)}
                className={cn(opts.tone === "danger" && "min-w-24")}
              >
                {opts.confirmLabel ?? tCommon("confirm")}
              </Button>
            </div>
          </div>
        </div>
      )}
    </ConfirmContext.Provider>
  );
}
