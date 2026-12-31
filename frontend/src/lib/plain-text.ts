export type Block = { kind: "text"; lines: string[] } | { kind: "list"; ordered: boolean; items: string[] };

/** Remove inline Markdown a model writes even when asked not to. */
function plainLine(line: string): string {
  return line
    .replace(/^\s{0,3}(?:#{1,6}|>)\s+/, "")
    .replace(/\*\*|__|`/g, "")
    .replace(/(^|[^\p{L}\p{N}])[*_](\S(?:[^*_]*\S)?)[*_](?![\p{L}\p{N}])/gu, "$1$2")
    .replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, "$1 ($2)")
    .trim();
}

/** Turn an AI answer into paragraphs and lists. Safe to call while it streams. */
export function toBlocks(text: string): Block[] {
  const blocks: Block[] = [];
  let gap = true;
  for (const raw of text.split("\n")) {
    if (!raw.trim() || /^\s*([-*_]\s*){3,}$/.test(raw) || /^\s*```/.test(raw)) {
      gap = true;
      continue;
    }
    const item = raw.match(/^\s*(?:([-*•+])|\d{1,2}[.)])\s+(.*)$/);
    const last = blocks.at(-1);
    if (item) {
      const ordered = !item[1];
      const value = plainLine(item[2]);
      if (last?.kind === "list" && last.ordered === ordered) last.items.push(value);
      else blocks.push({ kind: "list", ordered, items: [value] });
    } else if (last?.kind === "text" && !gap) last.lines.push(plainLine(raw));
    else blocks.push({ kind: "text", lines: [plainLine(raw)] });
    gap = false;
  }
  return blocks;
}
