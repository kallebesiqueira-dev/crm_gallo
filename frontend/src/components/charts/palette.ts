/** Chart colours: the dawn, plus the cool tones of the hour before it. */
export const CHART_COLORS = {
  dusk: "#6a3df0",
  sun: "#f0a020",
  coral: "#f0492a",
  sage: "#2f9e78",
  sky: "#3a86c8",
  plum: "#a13c8e",
  shell: "#d9b08c",
  ash: "#8d8294",
} as const;

export const STAGE_COLORS: Record<string, string> = {
  new: CHART_COLORS.shell,
  contacted: CHART_COLORS.sky,
  qualified: CHART_COLORS.plum,
  proposal_sent: CHART_COLORS.coral,
  negotiation: CHART_COLORS.dusk,
  won: CHART_COLORS.sun,
  lost: CHART_COLORS.ash,
};

export const CURRENCY_COLORS: Record<string, string> = {
  EUR: CHART_COLORS.dusk,
  CHF: CHART_COLORS.coral,
  USD: CHART_COLORS.sage,
  GBP: CHART_COLORS.sun,
};

const ORDER = Object.values(CHART_COLORS);

export function rotatingColor(i: number): string {
  return ORDER[i % ORDER.length];
}
