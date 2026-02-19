import { useState, useRef, useEffect } from "react";
import { sendChatMessage } from "../api";

const SESSION_ID = `session_${Date.now()}`;

const SUGGESTED_QUESTIONS = [
  "What were the blockers discussed in the sprint planning?",
  "Who is responsible for the Redis upgrade?",
  "What decisions were made about SAML authentication?",
  "What are all follow-ups from the retrospective?",
  "Summarize what happened in the product demo",
];

export default function ChatPanel({ selectedTranscriptId }) {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content:
        "Hi! I'm your Employee Brain assistant. Ask me anything about your meetings — summaries, follow-ups, decisions, blockers.\n\nTry one of the suggested questions below, or type your own.",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const send = async (text) => {
    const msg = text.trim();
    if (!msg || loading) return;
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: msg }]);
    setLoading(true);

    try {
      const data = await sendChatMessage({ message: msg, session_id: SESSION_ID });
      const sourceNote =
        data.sources && data.sources.length
          ? `\n\n_Sources: ${data.sources.slice(0, 3).join(", ")}${data.sources.length > 3 ? " ..." : ""}_`
          : "";
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: data.answer + sourceNote },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: `Sorry, something went wrong: ${err.message}` },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send(input);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%" }}>
      {/* Header */}
      <div style={{ padding: "16px 20px", borderBottom: "1px solid #e5e7eb", background: "white" }}>
        <h2 style={{ margin: 0, fontSize: "16px", fontWeight: 700 }}>Employee Brain Chat</h2>
        <p style={{ margin: "2px 0 0", fontSize: "12px", color: "#6b7280" }}>
          Ask questions about any meeting transcript
          {selectedTranscriptId ? ` · focused on: ${selectedTranscriptId.slice(0, 12)}...` : ""}
        </p>
      </div>

      {/* Messages */}
      <div style={{ flex: 1, overflow: "auto", padding: "16px 20px", display: "flex", flexDirection: "column", gap: "10px" }}>
        {messages.map((msg, i) => (
          <div
            key={i}
            style={{
              maxWidth: "78%",
              alignSelf: msg.role === "user" ? "flex-end" : "flex-start",
              background: msg.role === "user" ? "#3b82f6" : "#f3f4f6",
              color: msg.role === "user" ? "white" : "#111827",
              padding: "10px 14px",
              borderRadius: msg.role === "user" ? "16px 16px 4px 16px" : "16px 16px 16px 4px",
              fontSize: "14px",
              lineHeight: "1.5",
              whiteSpace: "pre-wrap",
            }}
          >
            {msg.content}
          </div>
        ))}

        {loading && (
          <div style={{
            alignSelf: "flex-start", color: "#6b7280", fontSize: "14px",
            padding: "10px 14px", background: "#f3f4f6", borderRadius: "16px 16px 16px 4px",
          }}>
            Thinking...
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Suggested questions */}
      {messages.length <= 2 && (
        <div style={{ padding: "0 20px 10px", display: "flex", flexWrap: "wrap", gap: "6px" }}>
          {SUGGESTED_QUESTIONS.map((q) => (
            <button
              key={q}
              onClick={() => send(q)}
              style={{
                fontSize: "12px", padding: "5px 10px", background: "#eff6ff",
                color: "#2563eb", border: "1px solid #bfdbfe", borderRadius: "12px",
                cursor: "pointer",
              }}
            >
              {q}
            </button>
          ))}
        </div>
      )}

      {/* Input */}
      <div style={{ padding: "12px 20px 16px", borderTop: "1px solid #e5e7eb", display: "flex", gap: "8px" }}>
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask about your meetings... (Enter to send, Shift+Enter for newline)"
          rows={2}
          style={{
            flex: 1, resize: "none", padding: "10px 12px",
            borderRadius: "8px", border: "1px solid #d1d5db",
            fontSize: "14px", lineHeight: "1.4",
          }}
        />
        <button
          onClick={() => send(input)}
          disabled={loading || !input.trim()}
          style={{
            padding: "0 18px", background: loading || !input.trim() ? "#9ca3af" : "#3b82f6",
            color: "white", border: "none", borderRadius: "8px",
            cursor: loading || !input.trim() ? "not-allowed" : "pointer",
            fontSize: "14px", fontWeight: 600,
          }}
        >
          Send
        </button>
      </div>
    </div>
  );
}
