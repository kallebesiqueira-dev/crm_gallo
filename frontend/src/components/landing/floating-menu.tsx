"use client";

import { useEffect, useRef, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { useLocale, useTranslations } from "next-intl";
import { OpenDemo } from "@/components/landing/open-demo";
import { cn } from "@/lib/utils";

/**
 * The menu between the top of the page and the footer: a small pill that opens under
 * the pointer, on keyboard focus, or with a tap.
 */
export function FloatingMenu() {
  const t = useTranslations("landing");
  const locale = useLocale();
  const root = useRef<HTMLDivElement>(null);
  const [shown, setShown] = useState(false);
  const [open, setOpen] = useState(false);
  // Where a tap or key opened it. Scrolling on from there closes it again.
  const from = useRef<number | null>(null);
  const unfold = () => {
    from.current = scrollY;
    setOpen(true);
  };

  useEffect(() => {
    const read = () => {
      const footer = document.querySelector("footer")?.getBoundingClientRect().top ?? Infinity;
      const past = scrollY > innerHeight * 0.75 && footer > innerHeight;
      setShown(past);
      if (!past || (from.current !== null && Math.abs(scrollY - from.current) > 60)) {
        from.current = null;
        setOpen(false);
      }
    };
    const away = (event: PointerEvent) => {
      if (event.target instanceof Node && !root.current?.contains(event.target)) setOpen(false);
    };
    read();
    addEventListener("scroll", read, { passive: true });
    addEventListener("pointerdown", away);
    return () => {
      removeEventListener("scroll", read);
      removeEventListener("pointerdown", away);
    };
  }, []);

  const link =
    "whitespace-nowrap rounded-full px-3 py-2.5 outline-none transition-colors hover:bg-cream hover:text-ink focus-visible:ring-2 focus-visible:ring-sun sm:px-4";

  return (
    <div
      ref={root}
      inert={!shown}
      onPointerEnter={(e) => e.pointerType === "mouse" && setOpen(true)}
      onPointerLeave={(e) => e.pointerType === "mouse" && setOpen(false)}
      onFocus={unfold}
      onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && setOpen(false)}
      className={cn(
        "fixed left-3 top-[max(0.75rem,env(safe-area-inset-top))] z-40 w-fit max-w-[calc(100vw-1rem)] sm:left-6 rounded-full bg-ink/90 p-1.5 text-sm font-medium text-cream ring-1 ring-cream/15 shadow-[0_1rem_2.5rem_-0.75rem_rgba(23,13,31,0.6)] backdrop-blur-xl transition-[translate,opacity] duration-500 ease-[cubic-bezier(.22,1,.36,1)] motion-reduce:transition-none",
        !shown && "-translate-y-24 opacity-0",
      )}
    >
      <nav className="flex items-center" aria-label="Gallo CRM">
        <button
          type="button"
          aria-expanded={open}
          aria-label="Menu"
          onClick={unfold}
          className="flex shrink-0 items-center gap-3 rounded-full pr-3 outline-none focus-visible:ring-2 focus-visible:ring-sun"
        >
          <Image src="/landing/mark.webp" alt="" width={96} height={96} className="h-10 w-10 rounded-full" />
          <span aria-hidden className="grid gap-1.5">
            <span className={cn("h-0.5 w-5 rounded-full bg-cream transition-transform duration-500", open && "translate-y-1 rotate-45")} />
            <span className={cn("h-0.5 w-5 rounded-full bg-cream transition-transform duration-500", open && "-translate-y-1 -rotate-45")} />
          </span>
        </button>
        <div
          inert={!open}
          className={cn(
            "grid transition-[grid-template-columns,opacity] duration-500 ease-[cubic-bezier(.22,1,.36,1)] motion-reduce:transition-none",
            open ? "grid-cols-[1fr] opacity-100" : "grid-cols-[0fr] opacity-0",
          )}
        >
          <div className="flex min-w-0 items-center overflow-hidden">
            <a href="#inside" className={link}>
              {t("menuProduct")}
            </a>
            <a href="#pricing" className={link}>
              {t("menuPlans")}
            </a>
            <Link href={`/${locale}/login`} className={link}>
              {t("signIn")}
            </Link>
            <OpenDemo tone="cream" size="sm" className="ml-1 hidden shrink-0 sm:inline-flex" />
          </div>
        </div>
      </nav>
    </div>
  );
}
