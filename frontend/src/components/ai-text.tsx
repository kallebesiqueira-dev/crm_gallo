import { toBlocks } from "@/lib/plain-text";

/** An AI answer as clean paragraphs and lists, never raw Markdown. */
export function AiText({ children }: { children: string }) {
  return (
    <div className="space-y-2.5">
      {toBlocks(children).map((block, i) => {
        if (block.kind === "text")
          return (
            <p key={i} className="whitespace-pre-line">
              {block.lines.join("\n")}
            </p>
          );
        const List = block.ordered ? "ol" : "ul";
        return (
          <List key={i} className="space-y-1.5">
            {block.items.map((item, n) => (
              <li key={n} className="flex gap-2.5">
                {block.ordered ? (
                  <span className="shrink-0 font-semibold tabular-nums">{n + 1}.</span>
                ) : (
                  <span aria-hidden className="mt-[0.42em] h-2 w-1.5 shrink-0 rounded-[50%_50%_50%_50%/60%_60%_40%_40%] bg-sun" />
                )}
                <span className="min-w-0">{item}</span>
              </li>
            ))}
          </List>
        );
      })}
    </div>
  );
}

/** Three little eggs hopping while the answer is on its way. */
export function ThinkingEggs({ label }: { label: string }) {
  return (
    <span className="flex items-center gap-1.5 py-1">
      {["-0.2s", "-0.1s", "0s"].map((delay) => (
        <span
          key={delay}
          style={{ animationDelay: delay }}
          className="h-2.5 w-2 animate-bounce rounded-[50%_50%_50%_50%/60%_60%_40%_40%] bg-sun motion-reduce:animate-none"
        />
      ))}
      <span className="sr-only">{label}</span>
    </span>
  );
}
