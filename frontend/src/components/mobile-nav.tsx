"use client";

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { usePathname } from "next/navigation";
import { useTranslations } from "next-intl";
import { Menu, X } from "lucide-react";
import { NavBrand, NavPlan, NavSections } from "@/components/sidebar";

/**
 * Mobile navigation — a slide-in drawer + hamburger, shown only below `md`
 * (the desktop Sidebar is `hidden md:flex`). Reuses the same NAV source of
 * truth as the sidebar so the two never drift. Closes on navigation, backdrop
 * click and Esc; locks background scroll while open.
 *
 * The drawer is rendered through a portal to `document.body` on purpose: the
 * top bar it lives in uses `backdrop-blur`, which makes that ancestor a
 * containing block for `position: fixed` — without the portal the `fixed
 * inset-0` overlay would be trapped inside the 64px-tall header instead of
 * covering the viewport.
 */
export function MobileNav() {
  const [open, setOpen] = useState(false);
  const [mounted, setMounted] = useState(false);
  const pathname = usePathname();
  const tNav = useTranslations("nav");
  const tApp = useTranslations("app");

  useEffect(() => setMounted(true), []);

  // Close on route change.
  useEffect(() => {
    setOpen(false);
  }, [pathname]);

  // Esc to close + lock background scroll while the drawer is open.
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [open]);

  return (
    <>
      <button
        type="button"
        data-tour="nav"
        onClick={() => setOpen(true)}
        aria-label={tNav("openMenu")}
        aria-expanded={open}
        className="-ml-1 grid h-11 w-9 place-items-center rounded-full text-muted-foreground transition-colors hover:bg-accent hover:text-foreground md:hidden"
      >
        <Menu className="h-5 w-5" />
      </button>

      {mounted &&
        open &&
        createPortal(
          <div
            className="fixed inset-0 z-[90] h-[100dvh] md:hidden"
            role="dialog"
            aria-modal="true"
            aria-label={tApp("name")}
          >
            <div
              className="absolute inset-0 bg-foreground/40 backdrop-blur-sm"
              onClick={() => setOpen(false)}
              aria-hidden="true"
            />
            <div className="absolute inset-y-0 left-0 flex w-80 max-w-[86vw] flex-col rounded-r-[2rem] bg-card shadow-xl">
              <div className="flex items-center justify-between gap-2 px-4 pb-3 pt-[max(1rem,env(safe-area-inset-top))]">
                <NavBrand />
                <button
                  type="button"
                  onClick={() => setOpen(false)}
                  aria-label={tNav("closeMenu")}
                  className="grid h-11 w-11 shrink-0 place-items-center rounded-full text-muted-foreground outline-none transition-colors hover:bg-accent hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
              <NavSections onNavigate={() => setOpen(false)} />
              <div className="p-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] pt-0">
                <NavPlan onNavigate={() => setOpen(false)} />
              </div>
            </div>
          </div>,
          document.body,
        )}
    </>
  );
}
