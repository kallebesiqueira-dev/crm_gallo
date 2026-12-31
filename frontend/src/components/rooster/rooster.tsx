"use client";

import { useEffect, useRef, type CSSProperties, type ReactNode } from "react";
import { cn } from "@/lib/utils";
import { createActor, createRig, SCENES, type Mood, type Scene } from "@/components/rooster/rig";

const pictures = new Map<string, Promise<HTMLImageElement>>();
function load(src: string) {
  let picture = pictures.get(src);
  if (!picture) {
    picture = new Promise((resolve, reject) => {
      const image = new Image();
      image.onload = () => resolve(image);
      image.onerror = () => {
        pictures.delete(src);
        reject(new Error(src));
      };
      image.src = src;
    });
    pictures.set(src, picture);
  }
  return picture;
}

/**
 * The Gallo mascot, alive: looks at the pointer, blinks, crows, talks. The
 * still picture shows first and stays when there is no WebGL or when the
 * person prefers reduced motion. `crow` makes him crow each time it changes.
 */
export function Rooster({
  scene = "bust",
  mood = "idle",
  crow = 0,
  eager = false,
  alt = "",
  className,
  children,
}: {
  scene?: keyof typeof SCENES;
  mood?: Mood;
  crow?: number;
  eager?: boolean;
  alt?: string;
  className?: string;
  /** Drawn behind him. Follows the hands through `--weigh` (-1 to 1). */
  children?: ReactNode;
}) {
  const root = useRef<HTMLSpanElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const actor = useRef<ReturnType<typeof createActor> | null>(null);
  const setup: Scene = SCENES[scene];

  useEffect(() => {
    const box = root.current;
    const surface = canvas.current;
    if (!box || !surface || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const life = createActor();
    actor.current = life;
    let rig: ReturnType<typeof createRig> = null;
    let gone = false;
    let raf = 0;
    let last = 0;
    let rest: ReturnType<typeof setTimeout> | undefined;
    let visible = true;

    const frame = (now: number) => {
      raf = requestAnimationFrame(frame);
      const dt = (now - last) / 1000;
      if (dt < 0.015) return;
      last = now;
      const pose = life.step(Math.min(dt, 0.05));
      rig?.draw(pose);
      box.style.setProperty("--weigh", (pose.weigh / 22).toFixed(3));
    };
    const play = () => {
      cancelAnimationFrame(raf);
      if (!rig || !visible || document.hidden) return;
      last = performance.now();
      raf = requestAnimationFrame(frame);
    };
    const fit = () => {
      const scale = Math.min(2, window.devicePixelRatio || 1);
      const width = Math.min(1400, Math.round(surface.clientWidth * scale));
      surface.width = width;
      surface.height = Math.round((width * setup.view.h) / setup.view.w);
    };
    const resize = new ResizeObserver(fit);
    load(setup.src)
      .then((image) => {
        if (gone) return;
        fit();
        rig = createRig(surface, image, setup);
        if (!rig) return;
        resize.observe(surface);
        box.dataset.live = "";
        play();
      })
      .catch(() => {});

    const move = (event: PointerEvent) => {
      if (event.pointerType !== "mouse") return;
      const area = box.getBoundingClientRect();
      const dx = event.clientX - (area.left + area.width * ((700 - setup.view.x) / setup.view.w));
      const dy = event.clientY - (area.top + area.height * ((245 - setup.view.y) / setup.view.h));
      const far = Math.hypot(dx, dy) || 1;
      const reach = Math.min(1, far / 320);
      life.lookAt({ x: (dx / far) * reach, y: (dy / far) * reach });
      clearTimeout(rest);
      rest = setTimeout(() => life.lookAt(null), 3000);
    };
    const lost = () => {
      rig = null;
      delete box.dataset.live;
      cancelAnimationFrame(raf);
    };
    const seen = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      play();
    });
    seen.observe(box);
    window.addEventListener("pointermove", move, { passive: true });
    document.addEventListener("visibilitychange", play);
    surface.addEventListener("webglcontextlost", lost);
    return () => {
      gone = true;
      cancelAnimationFrame(raf);
      clearTimeout(rest);
      seen.disconnect();
      resize.disconnect();
      window.removeEventListener("pointermove", move);
      document.removeEventListener("visibilitychange", play);
      surface.removeEventListener("webglcontextlost", lost);
      delete box.dataset.live;
      // Browsers keep only a few live contexts. Under StrictMode the canvas is
      // still on the page here and the next run draws on it again.
      const drawn = rig;
      setTimeout(() => {
        if (drawn && !surface.isConnected) surface.getContext("webgl")?.getExtension("WEBGL_lose_context")?.loseContext();
      });
    };
  }, [setup]);

  useEffect(() => actor.current?.setMood(mood), [mood]);
  useEffect(() => {
    if (crow) actor.current?.crow();
  }, [crow]);

  // The still may cover less than the view: it leaves no room to move.
  const { art, view, round } = setup;
  const still: CSSProperties = round
    ? { inset: 0, width: "100%", height: "100%" }
    : {
        left: `${((art.x - view.x) / view.w) * 100}%`,
        top: `${((art.y - view.y) / view.h) * 100}%`,
        width: `${(art.w / view.w) * 100}%`,
        height: `${(art.h / view.h) * 100}%`,
      };

  return (
    <span
      ref={root}
      className={cn("group/rooster pointer-events-none relative block", className)}
      style={{ aspectRatio: `${view.w} / ${view.h}` }}
    >
      {children}
      {/* Swapped for the canvas in place, which next/image would wrap. */}
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={setup.still}
        alt={alt}
        fetchPriority={eager ? "high" : "auto"}
        className="absolute max-w-none group-data-[live]/rooster:opacity-0"
        style={still}
      />
      <canvas
        ref={canvas}
        aria-hidden
        className="absolute inset-0 h-full w-full opacity-0 group-data-[live]/rooster:opacity-100"
      />
    </span>
  );
}

/** For the top of the landing: he weighs a plain egg against a golden one. */
export function RoosterWithEggs({ alt, crow, className }: { alt: string; crow: number; className?: string }) {
  const egg = "absolute max-w-none will-change-transform";
  return (
    <Rooster scene="hands" alt={alt} crow={crow} eager className={className}>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src="/landing/pearl.webp"
        alt=""
        className={egg}
        style={{
          left: "3.4%",
          top: "53.5%",
          width: "18%",
          transform: "translateY(calc(var(--weigh, 0) * -8.2%)) rotate(calc(var(--weigh, 0) * 6deg))",
        }}
      />
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src="/landing/egg.webp"
        alt=""
        className={egg}
        style={{
          left: "76.7%",
          top: "46.5%",
          width: "20.4%",
          transform: "translateY(calc(var(--weigh, 0) * 7.2%)) rotate(calc(var(--weigh, 0) * -5deg))",
        }}
      />
    </Rooster>
  );
}

/** For the sign-in pages: a golden egg in one hand, the other calls you over. */
export function RoosterCalling({ className }: { className?: string }) {
  return (
    <Rooster scene="come" eager className={className}>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src="/landing/egg.webp"
        alt=""
        className="absolute max-w-none will-change-transform"
        style={{
          left: "2.4%",
          top: "47%",
          width: "19.6%",
          transform: "translateY(calc(var(--weigh, 0) * -7.4%)) rotate(calc(var(--weigh, 0) * 5deg))",
        }}
      />
    </Rooster>
  );
}
