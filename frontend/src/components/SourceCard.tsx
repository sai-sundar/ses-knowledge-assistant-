import type { Source } from "../types";

export default function SourceCard({ source }: { source: Source }) {
  // Map relevance (0..1) to a small confidence bar width.
  const pct = Math.max(8, Math.min(100, Math.round(source.relevance_score * 100)));
  return (
    <a
      href={source.url}
      target="_blank"
      rel="noopener noreferrer"
      className="group block rounded-lg border border-white/10 bg-[var(--color-navy-850)] px-3 py-2.5 transition hover:border-[var(--color-accent)]/60 hover:bg-[var(--color-navy-800)]"
    >
      <div className="flex items-center justify-between gap-2">
        <span className="truncate text-sm font-medium text-slate-100 group-hover:text-white">
          {source.title}
        </span>
        <span className="shrink-0 text-[10px] uppercase tracking-wide text-slate-500">
          {pct}% match
        </span>
      </div>
      <p className="mt-1 line-clamp-2 text-xs leading-relaxed text-slate-400">
        {source.excerpt}
      </p>
      <div className="mt-2 h-1 w-full overflow-hidden rounded-full bg-white/5">
        <div
          className="h-full rounded-full bg-gradient-to-r from-[var(--color-accent)] to-[var(--color-accent-soft)]"
          style={{ width: `${pct}%` }}
        />
      </div>
    </a>
  );
}
