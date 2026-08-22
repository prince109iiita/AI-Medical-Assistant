"use client";

/**
 * AI-MedAssist — SSE Hook
 *
 * Consumes Server-Sent Events from the streaming endpoint
 * using fetch + ReadableStream (supports POST + cookies).
 */

import { useState, useCallback, useRef } from "react";
import { API_URL, API_ENDPOINTS, SSE_EVENTS } from "@/lib/constants";

interface SSEMessage {
  type: string;
  content?: string;
  ttft_ms?: number;
  model?: string;
  message_id?: string;
  token_count?: number;
  latency_ms?: number;
  is_emergency?: boolean;
  category?: string;
  response?: Record<string, unknown>;
  message?: string;
}

interface UseSSEReturn {
  streamMessage: (sessionId: string, content: string) => Promise<void>;
  isStreaming: boolean;
  streamedText: string;
  metadata: { ttft_ms?: number; model?: string; token_count?: number } | null;
  error: string | null;
  cancelStream: () => void;
}

export function useSSE(): UseSSEReturn {
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamedText, setStreamedText] = useState("");
  const [metadata, setMetadata] = useState<UseSSEReturn["metadata"]>(null);
  const [error, setError] = useState<string | null>(null);
  const abortControllerRef = useRef<AbortController | null>(null);

  const cancelStream = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    setIsStreaming(false);
  }, []);

  const streamMessage = useCallback(
    async (sessionId: string, content: string) => {
      // Cancel any existing stream
      cancelStream();

      setIsStreaming(true);
      setStreamedText("");
      setMetadata(null);
      setError(null);

      const controller = new AbortController();
      abortControllerRef.current = controller;

      try {
        const response = await fetch(
          `${API_URL}${API_ENDPOINTS.CHAT.STREAM}`,
          {
            method: "POST",
            credentials: "include",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ session_id: sessionId, content }),
            signal: controller.signal,
          }
        );

        if (!response.ok) {
          throw new Error(`Stream request failed: ${response.status}`);
        }

        const reader = response.body?.getReader();
        if (!reader) throw new Error("No response body");

        const decoder = new TextDecoder();
        let buffer = "";

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });

          // Parse SSE events from the buffer
          const lines = buffer.split("\n");
          buffer = lines.pop() || ""; // Keep incomplete line in buffer

          for (const line of lines) {
            if (!line.startsWith("data: ")) continue;

            try {
              const data: SSEMessage = JSON.parse(line.slice(6));

              switch (data.type) {
                case SSE_EVENTS.TOKEN:
                  if (data.content) {
                    setStreamedText((prev) => prev + data.content);
                  }
                  break;

                case SSE_EVENTS.METADATA:
                  setMetadata({
                    ttft_ms: data.ttft_ms,
                    model: data.model,
                  });
                  break;

                case SSE_EVENTS.DONE:
                  setMetadata((prev) => ({
                    ...prev,
                    token_count: data.token_count,
                  }));
                  setIsStreaming(false);
                  break;

                case SSE_EVENTS.EMERGENCY:
                  setStreamedText(data.message || "");
                  setIsStreaming(false);
                  break;

                case SSE_EVENTS.ERROR:
                  setError(data.message || "Stream error");
                  setIsStreaming(false);
                  break;
              }
            } catch {
              // Skip malformed JSON lines
            }
          }
        }
      } catch (err) {
        if ((err as Error).name !== "AbortError") {
          setError((err as Error).message || "Stream failed");
        }
      } finally {
        setIsStreaming(false);
        abortControllerRef.current = null;
      }
    },
    [cancelStream]
  );

  return {
    streamMessage,
    isStreaming,
    streamedText,
    metadata,
    error,
    cancelStream,
  };
}
