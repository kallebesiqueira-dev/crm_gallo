import { describe, expect, it } from "vitest";
import { toBlocks } from "@/lib/plain-text";

describe("toBlocks", () => {
  it("drops Markdown and keeps the words", () => {
    expect(toBlocks("## Planos\n**Free** custa *zero* e `nada` mais.")).toEqual([
      { kind: "text", lines: ["Planos", "Free custa zero e nada mais."] },
    ]);
  });
  it("reads bullets and numbers as lists", () => {
    expect(toBlocks("Veja:\n* **Um**: a\n- dois\n\n1. x\n2) y")).toEqual([
      { kind: "text", lines: ["Veja:"] },
      { kind: "list", ordered: false, items: ["Um: a", "dois"] },
      { kind: "list", ordered: true, items: ["x", "y"] },
    ]);
  });
  it("leaves e-mails, sums and snake_case alone", () => {
    const text = "Escreva a joao_da_silva@x.com: 2 * 3 * 4 = 24";
    expect(toBlocks(text)).toEqual([{ kind: "text", lines: [text] }]);
  });
  it("hides a bold mark that is still streaming", () => {
    expect(toBlocks("O **Prem")).toEqual([{ kind: "text", lines: ["O Prem"] }]);
  });
});
