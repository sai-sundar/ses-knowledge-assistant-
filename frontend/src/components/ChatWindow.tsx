import { useEffect, useRef, useState } from "react";
import type { Message } from "../types";
import { sendChat, fetchDemoQuestions } from "../api/chat";
import MessageBubble from "./MessageBubble";
import LoadingIndicator from "./LoadingIndicator";
import DemoQuestions from "./DemoQuestions";

export default function ChatWindow() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [demoQuestions, setDemoQuestions] = useState<string[]>([]);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetchDemoQuestions().then(setDemoQuestions).catch(() => setDemoQuestions([]));
  }, []);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, loading]);

  async function submit(text: string) {
    const trimmed = text.trim();
    if (!trimmed || loading) return;

    const history = messages;
    const userMsg: Message = { role: "user", content: trimmed };
    setMessages((m) => [...m, userMsg]);
    setInput("");
    setLoading(true);

    try {
      const res = await sendChat(trimmed, history);
      setMessages((m) => [
        ...m,
        {
          role: "assistant",
          content: res.answer,
          sources: res.sources,
          found_context: res.found_context,
          query_time_ms: res.query_time_ms,
        },
      ]);
    } catch {
      setMessages((m) => [
        ...m,
        {
          role: "assistant",
          content:
            "I couldn't reach the assistant backend. Make sure the API is running on port 8000, then try again.",
          isError: true,
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  const empty = messages.length === 0;

  return (
    <div className="flex h-full flex-col">
      <div ref={scrollRef} className="scroll-thin flex-1 overflow-y-auto">
        <div className="mx-auto max-w-3xl space-y-5 px-4 py-6">
          {empty ? (
            <DemoQuestions questions={demoQuestions} onPick={submit} />
          ) : (
            messages.map((m, i) => <MessageBubble key={i} message={m} />)
          )}
          {loading && <LoadingIndicator />}
        </div>
      </div>

      <div className="border-t border-white/10 bg-[var(--color-navy-900)]/80 backdrop-blur">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            submit(input);
          }}
          className="mx-auto flex max-w-3xl items-end gap-2 px-4 py-3"
        >
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                submit(input);
              }
            }}
            rows={1}
            placeholder="Ask about SES products, operations, coverage…"
            className="max-h-32 flex-1 resize-none rounded-xl border border-white/10 bg-[var(--color-navy-850)] px-4 py-3 text-sm text-slate-100 placeholder:text-slate-500 focus:border-[var(--color-accent)]/60 focus:outline-none"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="rounded-xl bg-[var(--color-accent)] px-5 py-3 text-sm font-medium text-white transition hover:bg-[var(--color-accent-soft)] disabled:cursor-not-allowed disabled:opacity-40"
          >
            Send
          </button>
        </form>
        <p className="pb-3 text-center text-[11px] text-slate-600">
          Answers are grounded in SES public documentation. The assistant says when it doesn't know.
        </p>
      </div>
    </div>
  );
}
