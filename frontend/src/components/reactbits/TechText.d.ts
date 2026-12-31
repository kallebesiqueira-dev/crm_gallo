import type { CSSProperties, ReactNode } from "react";
export default function TechText(props: {
  text?: string; fontFamily?: string; fontWeight?: number; fontSize?: number; letterSpacing?: number; color?: string; accentColor?: string;
  align?: "left" | "center" | "right"; reach?: number; softness?: number; dashLength?: number; dashGap?: number; strokeWidth?: number;
  lineStyle?: "dashed" | "solid" | "dotted"; reveal?: "area" | "letter" | "off"; specks?: number; selection?: boolean; labels?: boolean;
  draggable?: boolean; bounce?: number; sweep?: boolean; speed?: number; clickKick?: boolean;
  intro?: "none" | "type" | "assemble" | "metrics"; introDuration?: number; guides?: boolean; className?: string; style?: CSSProperties;
}): ReactNode;
