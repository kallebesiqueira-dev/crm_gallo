"use client";

import { useEffect, useRef, useState } from "react";
import dynamic from "next/dynamic";

const TechText = dynamic(() => import("@/components/reactbits/TechText"), { ssr: false });

/**
 * The name across the whole footer. Letters come apart under the pointer and can be dragged.
 * While it is on screen the chat button steps aside, so nothing covers it.
 */
export function GiantName() {
  const root = useRef<HTMLDivElement>(null);
  const [setup, setSetup] = useState<{ small: boolean; font: string } | null>(null);

  useEffect(() => {
    const box = root.current;
    if (!box) return;
    const near = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting) return;
        near.disconnect();
        setSetup({ small: innerWidth < 768, font: getComputedStyle(box).fontFamily });
      },
      { rootMargin: "300px" },
    );
    near.observe(box);
    const seen = new IntersectionObserver(
      ([entry]) => document.documentElement.toggleAttribute("data-name-shown", entry.isIntersecting),
      { threshold: 0.35 },
    );
    seen.observe(box);
    return () => {
      near.disconnect();
      seen.disconnect();
      document.documentElement.removeAttribute("data-name-shown");
    };
  }, []);

  return (
    <div
      ref={root}
      className="relative h-[clamp(8rem,24vw,24rem)] font-display"
    >
      <div
        aria-hidden
        className="absolute inset-0 -z-10 bg-[radial-gradient(60%_90%_at_50%_115%,#ff993d_0%,#ff5b3a_32%,#6a3df0_64%,transparent)] opacity-70"
      />
      {setup ? (
        <TechText
          text="Gallo CRM"
          fontFamily={setup.font}
          fontWeight={700}
          fontSize={setup.small ? 90 : 330}
          letterSpacing={-0.05}
          color="#fbf5ec"
          accentColor="#ffb23e"
          reveal="area"
          reach={setup.small ? 90 : 190}
          labels={!setup.small}
          intro="assemble"
          bounce={0.5}
        />
      ) : (
        <span className="sr-only">Gallo CRM</span>
      )}
    </div>
  );
}
