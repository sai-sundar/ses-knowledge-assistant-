export interface Source {
  title: string;
  url: string;
  excerpt: string;
  relevance_score: number;
}

export interface ChatResponse {
  answer: string;
  sources: Source[];
  found_context: boolean;
  query_time_ms: number;
}

export interface Message {
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
  found_context?: boolean;
  query_time_ms?: number;
  isError?: boolean;
}
