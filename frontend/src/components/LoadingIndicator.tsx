export default function LoadingIndicator() {
  return (
    <div className="flex items-center gap-1.5 px-4 py-3 text-slate-300">
      <span className="dot h-2 w-2 rounded-full bg-[var(--color-accent-soft)]" />
      <span className="dot h-2 w-2 rounded-full bg-[var(--color-accent-soft)]" />
      <span className="dot h-2 w-2 rounded-full bg-[var(--color-accent-soft)]" />
      <span className="ml-2 text-xs text-slate-400">Searching SES documentation…</span>
    </div>
  );
}
