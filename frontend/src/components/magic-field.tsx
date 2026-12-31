"use client";

import { useEffect, useRef } from "react";

const REACH = 260; // how far around the pointer an edge still lights up, in px
const WAVE_SECONDS = 1.1;

/**
 * Lights for the cards inside it, after MagicBento from React Bits: the edges
 * near the pointer glow, across neighbours too; the card under it gets a soft
 * light; a click sends a ring over all of them. Every `.magic` element takes
 * part, and those with `data-tilt` (degrees) also lean towards the pointer.
 * The drawing is CSS (globals.css); this only moves the numbers.
 */
export function MagicField({ className, children }: { className?: string; children: React.ReactNode }) {
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const field = root.current;
    if (!field || matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    const pointer = { x: 0, y: 0, on: false };
    const light = { x: 0, y: 0, near: 0 };
    const wave = { x: 0, y: 0, age: -1, reach: 0 };
    let cards: { el: HTMLElement; box: DOMRect; hot: number; tilt: number; rx: number; ry: number }[] = [];
    let stale = true;
    let raf = 0;
    let last = 0;

    const measure = () => {
      const before = new Map(cards.map((card) => [card.el, card]));
      cards = Array.from(field.querySelectorAll<HTMLElement>(".magic, [data-tilt]"), (el) => ({
        ...(before.get(el) ?? { hot: 0, rx: 0, ry: 0 }),
        el,
        box: el.getBoundingClientRect(),
        tilt: Number(el.dataset.tilt ?? 0),
      })).filter((card) => card.box.width > 0);
      stale = false;
    };

    const frame = (now: number) => {
      raf = 0;
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      if (stale) measure();
      const ease = (seconds: number) => 1 - Math.exp(-dt / seconds);

      light.x += (pointer.x - light.x) * ease(0.05);
      light.y += (pointer.y - light.y) * ease(0.05);
      light.near += (Number(pointer.on) - light.near) * ease(pointer.on ? 0.12 : 0.35);
      let busy =
        Math.abs(Number(pointer.on) - light.near) > 0.004 ||
        Math.abs(pointer.x - light.x) + Math.abs(pointer.y - light.y) > 0.3;

      let radius = 0;
      let alpha = 0;
      if (wave.age >= 0) {
        wave.age += dt;
        const left = Math.max(0, 1 - wave.age / WAVE_SECONDS);
        radius = wave.reach * (1 - left ** 2.2);
        alpha = left ** 1.3;
        if (left) busy = true;
        else wave.age = -1;
      }

      for (const card of cards) {
        const { box, el } = card;
        if (box.bottom < 0 || box.top > innerHeight) continue;
        const inside =
          pointer.on && pointer.x >= box.left && pointer.x <= box.right && pointer.y >= box.top && pointer.y <= box.bottom;
        card.hot += (Number(inside) - card.hot) * ease(inside ? 0.14 : 0.3);
        if (Math.abs(Number(inside) - card.hot) > 0.004) busy = true;
        const set = (name: string, value: string) => el.style.setProperty(name, value);
        if (card.tilt) {
          const x = inside ? (pointer.x - box.left) / box.width - 0.5 : 0;
          const y = inside ? (pointer.y - box.top) / box.height - 0.5 : 0;
          card.rx += (-2 * y * card.tilt - card.rx) * ease(0.12);
          card.ry += (2 * x * card.tilt - card.ry) * ease(0.12);
          if (Math.abs(-2 * y * card.tilt - card.rx) + Math.abs(2 * x * card.tilt - card.ry) > 0.02) busy = true;
          set("--rx", `${card.rx.toFixed(2)}deg`);
          set("--ry", `${card.ry.toFixed(2)}deg`);
        }
        set("--mx", `${(light.x - box.left).toFixed(1)}px`);
        set("--my", `${(light.y - box.top).toFixed(1)}px`);
        set("--near", light.near.toFixed(3));
        set("--hot", card.hot.toFixed(3));
        set("--wx", `${(wave.x - box.left).toFixed(1)}px`);
        set("--wy", `${(wave.y - box.top).toFixed(1)}px`);
        set("--wr", `${radius.toFixed(1)}px`);
        set("--wa", alpha.toFixed(3));
      }
      if (busy) raf = requestAnimationFrame(frame);
      // Data may arrive and move the cards while everything is at rest.
      else stale = true;
    };

    const wake = () => {
      if (raf) return;
      last = performance.now();
      raf = requestAnimationFrame(frame);
    };
    const move = (event: PointerEvent) => {
      if (event.pointerType === "touch") return;
      const box = field.getBoundingClientRect();
      pointer.x = event.clientX;
      pointer.y = event.clientY;
      pointer.on = pointer.x > box.left - REACH / 2 && pointer.y > box.top - REACH / 2;
      if (light.near < 0.01) Object.assign(light, { x: pointer.x, y: pointer.y });
      wake();
    };
    const leave = () => {
      pointer.on = false;
      wake();
    };
    const click = (event: MouseEvent) => {
      // A key press on a button is a click too, but has no place to start from.
      if (!event.detail || !(event.target instanceof Element) || !event.target.closest(".magic")) return;
      Object.assign(wave, { x: event.clientX, y: event.clientY, age: 0, reach: Math.hypot(innerWidth, innerHeight) });
      stale = true;
      wake();
    };
    const shift = () => {
      stale = true;
      if (light.near > 0.01 || wave.age >= 0) wake();
    };

    addEventListener("pointermove", move, { passive: true });
    addEventListener("scroll", shift, { passive: true, capture: true });
    addEventListener("resize", shift, { passive: true });
    document.documentElement.addEventListener("pointerleave", leave);
    field.addEventListener("click", click);
    return () => {
      cancelAnimationFrame(raf);
      removeEventListener("pointermove", move);
      removeEventListener("scroll", shift, { capture: true });
      removeEventListener("resize", shift);
      document.documentElement.removeEventListener("pointerleave", leave);
      field.removeEventListener("click", click);
    };
  }, []);

  return (
    <div ref={root} className={className}>
      {children}
    </div>
  );
}
