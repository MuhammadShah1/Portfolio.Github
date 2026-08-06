import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import ToolCallTrace from "../components/ToolCallTrace";
import type { ChatResponse } from "../types";

export default function PlaygroundPage() {
  const [message, setMessage] = useState("What is 42 * 17?");
  const [systemPrompt, setSystemPrompt] = useState("");
  const [provider, setProvider] = useState("auto");
  const [history, setHistory] = useState<{ message: string; response: ChatResponse }[]>([]);

  const tools = useQuery({ queryKey: ["tools"], queryFn: api.listTools });

  const send = useMutation({
    mutationFn: () => api.chat(message, provider, systemPrompt || undefined),
    onSuccess: (response) => {
      setHistory((h) => [...h, { message, response }]);
      setMessage("");
    },
  });

  return (
    <div className="playground">
      <section className="panel">
        <h2>Tool-Use Playground</h2>
        <p className="muted">
          Sends your message straight through the same provider + tool-registry scaffolding the eval
          harness uses, so you can watch tool calls happen in real time.
        </p>

        <div className="playground-tools">
          {tools.data?.map((t) => (
            <span key={t.name} className="tool-chip" title={t.description}>
              {t.name}
            </span>
          ))}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (message.trim()) send.mutate();
          }}
        >
          <label>
            System prompt (optional)
            <textarea
              value={systemPrompt}
              onChange={(e) => setSystemPrompt(e.target.value)}
              rows={2}
              placeholder="e.g. Glossary: latency: the time delay between a request and its response."
            />
          </label>
          <label>
            Message
            <textarea
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              rows={2}
              required
            />
          </label>
          <div className="playground-controls">
            <label className="provider-select">
              Provider
              <select value={provider} onChange={(e) => setProvider(e.target.value)}>
                <option value="auto">auto</option>
                <option value="mock">mock</option>
                <option value="anthropic">anthropic</option>
              </select>
            </label>
            <button type="submit" disabled={send.isPending}>
              {send.isPending ? "Sending…" : "Send"}
            </button>
          </div>
        </form>
        {send.isError && <p className="error-text">{(send.error as Error).message}</p>}
      </section>

      <section className="panel">
        <h3>Conversation</h3>
        {history.length === 0 && <p className="muted">No messages yet.</p>}
        <div className="chat-history">
          {history
            .slice()
            .reverse()
            .map((turn, idx) => (
              <div key={idx} className="chat-exchange">
                <div className="chat-bubble chat-user">{turn.message}</div>
                <div className="chat-bubble chat-assistant">
                  <div>{turn.response.final_text}</div>
                  <div className="chat-meta">
                    {turn.response.provider} / {turn.response.model} ·{" "}
                    {turn.response.latency_ms.toFixed(2)} ms
                  </div>
                  {turn.response.turns.flatMap((t) => t.tool_calls).length > 0 && (
                    <ToolCallTrace calls={turn.response.turns.flatMap((t) => t.tool_calls)} />
                  )}
                </div>
              </div>
            ))}
        </div>
      </section>
    </div>
  );
}
