"use client";

import { useEffect } from "react";

// Cards, rows and list entries come in on their own. The dashboard has its own order.
const PIECES = ".magic:not(.magic-in), tbody tr, li";
const WINDOW_MS = 3000; // data that arrives this soon after opening a page still comes in softly
const STEP_MS = 60;
const MOST = 28;

/** Opening a page of the app brings its pieces in one after the other. */
export function PageEntrance() {
  useEffect(() => {
    const main = document.querySelector("main > div");
    if (!main || matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    let page = "";
    let until = 0;
    let nextAt = 0;
    let count = 0;
    let done = new WeakSet<Element>();

    const pieces = () => {
      let root: Element = main;
      while (root.childElementCount === 1) root = root.children[0];
      const own = Array.from(root.querySelectorAll(PIECES));
      // Titles, filters and other parts that hold no piece move as one.
      const rest = Array.from(root.children).filter(
        (part) => !part.matches(PIECES) && !part.matches(".magic-in") && !part.querySelector(`${PIECES}, .magic-in`),
      );
      return [...rest, ...own];
    };

    const enter = () => {
      const now = performance.now();
      if (location.pathname !== page) {
        page = location.pathname;
        until = now + WINDOW_MS;
        nextAt = now;
        count = 0;
        done = new WeakSet();
      }
      if (now > until) return;
      const fresh = pieces()
        .filter((el) => !done.has(el) && !el.closest(".magic-in, .animate-pulse"))
        .map((el) => ({ el, box: el.getBoundingClientRect() }))
        .filter(({ box }) => box.height > 0 && box.top < innerHeight && box.bottom > 0)
        .sort((a, b) => a.box.top - b.box.top || a.box.left - b.box.left);
      for (const { el } of fresh) {
        done.add(el);
        if (++count > MOST) continue;
        nextAt = Math.max(nextAt, now) + STEP_MS;
        el.animate(
          [{ opacity: 0, transform: "translateY(18px)" }, { opacity: 1, transform: "none" }],
          { duration: 800, delay: nextAt - now, easing: "cubic-bezier(.22,1,.36,1)", fill: "backwards" },
        );
      }
    };

    // Runs before the browser paints, so nothing flashes in place first.
    const watch = new MutationObserver(enter);
    watch.observe(main, { childList: true, subtree: true });
    // Whoever starts working is not kept waiting.
    const stop = () => {
      if (location.pathname === page) until = 0;
    };
    main.addEventListener("pointerdown", stop);
    enter();
    return () => {
      watch.disconnect();
      main.removeEventListener("pointerdown", stop);
    };
  }, []);

  return null;
}
