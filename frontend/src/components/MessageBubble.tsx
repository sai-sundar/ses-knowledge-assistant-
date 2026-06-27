import type { Message } from "../types";
import SourceCard from "./SourceCard";

function CopyButton({ text }: { text: string }) {
  return (
    <button
      onClick={() => navigator.clipboard.writeText(text)}
      className="text-[11px] text-slate-500 transition hover:text-slate-300"
      title="Copy answer"
    >
      Copy
    </button>
  );
}

export default function MessageBubble({ message }: { message: Message }) {
  const isUser = message.role === "user";

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="max-w-[80%] rounded-2xl rounded-br-sm bg-[var(--color-accent)] px-4 py-2.5 text-sm text-white shadow-lg shadow-[var(--color-accent)]/20">
          {message.content}
        </div>
      </div>
    );
  }

  return (
    <div className="flex justify-start">
      <div className="max-w-[88%] space-y-3">
        <div
          className={`rounded-2xl rounded-bl-sm border px-4 py-3 text-sm leading-relaxed shadow-lg ${
            message.isError
              ? "border-red-500/30 bg-red-950/40 text-red-200"
              : "border-white/10 bg-[var(--color-navy-850)] text-slate-100"
          }`}
        >
          <div className="whitespace-pre-wrap">{message.content}</div>

          {message.found_context === false && !message.isError && (
            <div className="mt-2 inline-flex items-center gap-1.5 rounded-md bg-amber-500/10 px-2 py-1 text-[11px] font-medium text-amber-300">
              No grounded source — answer withheld to avoid hallucination
            </div>
          )}

          <div className="mt-2 flex items-center gap-3 border-t border-white/5 pt-2">
            {!message.isError && <CopyButton text={message.content} />}
            {typeof message.query_time_ms === "number" && message.query_time_ms > 0 && (
              <span className="text-[11px] text-slate-500">
                answered in {message.query_time_ms} ms
              </span>
            )}
          </div>
        </div>

        {message.sources && message.sources.length > 0 && (
          <div className="space-y-2">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              Sources
            </div>
            <div className="grid gap-2 sm:grid-cols-2">
              {message.sources.map((s, i) => (
                <SourceCard key={`${s.url}-${i}`} source={s} />
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
