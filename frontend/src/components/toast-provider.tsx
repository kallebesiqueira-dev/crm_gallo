"use client";

import {
  createContext,
  useCallback,
  useContext,
  useState,
} from "react";
import { useTranslations } from "next-intl";
import { X } from "lucide-react";
import { EggShape } from "@/components/dashboard/egg";
import { isDemoNote } from "@/lib/error-text";

type Variant = "default" | "success" | "error" | "warning";

interface Toast {
  id: string;
  message: string;
  variant: Variant;
}

interface ToastContextValue {
  toast: (message: string, variant?: Variant) => void;
}

const ToastContext = createContext<ToastContextValue | null>(null);

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);

  const dismiss = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const toast = useCallback(
    (message: string, variant: Variant = "default") => {
      const id = Math.random().toString(36).slice(2);
      setToasts((prev) => [...prev.slice(-4), { id, message, variant }]);
      setTimeout(() => dismiss(id), 4000);
    },
    [dismiss]
  );

  return (
    <ToastContext.Provider value={{ toast }}>
      {children}
      <div
        aria-live="polite"
        className="pointer-events-none fixed inset-x-3 bottom-4 z-[100] flex flex-col-reverse gap-2 sm:left-auto sm:right-4"
      >
        {toasts.map((t) => (
          <ToastItem key={t.id} toast={t} onDismiss={dismiss} />
        ))}
      </div>
    </ToastContext.Provider>
  );
}

function ToastItem({
  toast: t,
  onDismiss,
}: {
  toast: Toast;
  onDismiss: (id: string) => void;
}) {
  const tCommon = useTranslations("common");
  const demo = isDemoNote(t.message);
  const egg = demo ? "won" : { success: "qualified", error: "proposal_sent", warning: "won", default: "new" }[t.variant];

  return (
    <div className="gallo-pop pointer-events-auto flex w-full items-center gap-3 rounded-3xl bg-ink py-3 pl-4 pr-2 text-sm text-cream shadow-2xl sm:w-auto sm:min-w-72 sm:max-w-sm">
      <EggShape stage={egg} className="h-8 w-auto shrink-0" />
      <span className="flex-1 leading-snug">{t.message}</span>
      <button
        type="button"
        onClick={() => onDismiss(t.id)}
        aria-label={tCommon("close")}
        className="grid h-10 w-10 shrink-0 place-items-center rounded-full text-cream/70 outline-none transition-colors hover:bg-white/10 hover:text-cream focus-visible:ring-2 focus-visible:ring-sun"
      >
        <X className="h-4 w-4" />
      </button>
    </div>
  );
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error("useToast must be used inside <ToastProvider>");
  return ctx.toast;
}
