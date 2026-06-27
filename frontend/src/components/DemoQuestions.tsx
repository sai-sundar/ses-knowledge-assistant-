interface Props {
  questions: string[];
  onPick: (q: string) => void;
}

export default function DemoQuestions({ questions, onPick }: Props) {
  if (questions.length === 0) return null;
  return (
    <div className="mx-auto max-w-2xl px-4 py-10 text-center">
      <div className="mb-1 text-lg font-semibold text-slate-100">
        Ask about SES operations
      </div>
      <p className="mb-6 text-sm text-slate-400">
        Grounded in SES's public documentation. Try one of these:
      </p>
      <div className="grid gap-2.5 sm:grid-cols-2">
        {questions.map((q) => (
          <button
            key={q}
            onClick={() => onPick(q)}
            className="rounded-xl border border-white/10 bg-[var(--color-navy-850)] px-4 py-3 text-left text-sm text-slate-200 transition hover:border-[var(--color-accent)]/60 hover:bg-[var(--color-navy-800)]"
          >
            {q}
          </button>
        ))}
      </div>
    </div>
  );
}
