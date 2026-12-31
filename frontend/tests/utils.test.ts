import { describe, expect, it } from "vitest";
import { dayDate, isPastDay, numberLocale } from "@/lib/utils";

describe("calendar days", () => {
  it("keeps the day in every time zone", () => {
    expect(dayDate("2027-01-18").getDate()).toBe(18);
    expect(dayDate("2027-01-18T00:00:00Z").getDate()).toBe(18);
  });

  it("does not call today overdue", () => {
    const now = new Date(2027, 0, 18, 9);
    expect(isPastDay("2027-01-17", now)).toBe(true);
    expect(isPastDay("2027-01-18", now)).toBe(false);
    expect(isPastDay("2027-01-19", now)).toBe(false);
  });
});

it("formats Romansh numbers the Swiss way", () => {
  expect(numberLocale("rm")).toBe("de-CH");
  expect(numberLocale("pt")).toBe("pt");
});
