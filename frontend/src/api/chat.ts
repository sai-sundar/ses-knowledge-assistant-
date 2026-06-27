import type { ChatResponse, Message } from "../types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "";

export interface HealthStatus {
  status: string;
  doc_count: number;
  llm_provider: string;
}

export async function sendChat(
  message: string,
  history: Message[],
): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      conversation_history: history.map((m) => ({
        role: m.role,
        content: m.content,
      })),
    }),
  });
  if (!res.ok) throw new Error(`API error ${res.status}`);
  return res.json();
}

export async function fetchHealth(): Promise<HealthStatus> {
  const res = await fetch(`${API_BASE}/api/health`);
  if (!res.ok) throw new Error(`Health check failed ${res.status}`);
  return res.json();
}

export async function fetchDemoQuestions(): Promise<string[]> {
  const res = await fetch(`${API_BASE}/api/demo-questions`);
  if (!res.ok) throw new Error(`Demo questions failed ${res.status}`);
  const data = await res.json();
  return data.questions ?? [];
}
