import { useId } from "react";

/** From plain shell to gold: one colour per pipeline stage. */
export const STAGE_EGG: Record<string, [light: string, dark: string]> = {
  new: ["#fff4e8", "#e2c3a6"],
  qualified: ["#ffc78a", "#ef8a35"],
  proposal_sent: ["#ff9a80", "#e0412a"],
  negotiation: ["#a78bff", "#5a2fe0"],
  won: ["#ffe39a", "#cf860f"],
  lost: ["#d9d2dc", "#8d8294"],
};

export function EggShape({ stage, className }: { stage: string; className?: string }) {
  const id = useId();
  const [light, dark] = STAGE_EGG[stage] ?? STAGE_EGG.new;
  return (
    <svg viewBox="0 0 80 100" className={className} aria-hidden>
      <defs>
        <radialGradient id={id} cx="34%" cy="30%" r="80%">
          <stop offset="0%" stopColor={light} />
          <stop offset="100%" stopColor={dark} />
        </radialGradient>
      </defs>
      <path d="M40 2C60 2 78 36 78 61c0 22-16 37-38 37S2 83 2 61C2 36 20 2 40 2Z" fill={`url(#${id})`} />
      <path d="M26 22c-8 9-13 21-14 32" fill="none" stroke="#fff" strokeOpacity=".7" strokeWidth="5" strokeLinecap="round" />
    </svg>
  );
}
