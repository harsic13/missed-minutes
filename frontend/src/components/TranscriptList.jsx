import { useState } from "react";
import { summarizeTranscript, getFollowups } from "../api";

const MEETING_TYPE_COLORS = {
  standup: "#dbeafe",
  planning: "#dcfce7",
  retro: "#fef3c7",
  demo: "#f3e8ff",
  review: "#fee2e2",
  other: "#f3f4f6",
};

export default function TranscriptList({ transcripts, selectedId, onSelect }) {
  const [panels, setPanels] = useState({}); // { [resource_id]: { summary?, followups?, loading? } }

  const getPanel = (id) => panels[id] || {};
  const setPanel = (id, data) =>
    setPanels((prev) => ({ ...prev, [id]: { ...prev[id], ...data } }));

  const handleSummarize = async (resource_id) => {
    setPanel(resource_id, { summary: null, followups: null, loading: "summarize" });
    try {
      const data = await summarizeTranscript(resource_id);
      setPanel(resource_id, { summary: data.summary, loading: null });
    } catch (err) {
      setPanel(resource_id, { error: err.message, loading: null });
    }
  };

  const handleFollowups = async (resource_id) => {
    setPanel(resource_id, { summary: null, followups: null, loading: "followups" });
    try {
      const data = await getFollowups(resource_id);
      setPanel(resource_id, { followups: data.followups, loading: null });
    } catch (err) {
      setPanel(resource_id, { error: err.message, loading: null });
    }
  };

  if (transcripts.length === 0) {
    return (
      <div style={{ padding: "24px 16px", color: "#6b7280", fontSize: "14px", textAlign: "center" }}>
        <p style={{ marginBottom: "8px" }}>No transcripts uploaded yet.</p>
        <p style={{ fontSize: "12px" }}>Click "+ Upload Transcript" to add your first meeting.</p>
      </div>
    );
  }

  return (
    <div>
      {transcripts.map((t) => {
        const isSelected = selectedId === t.resource_id;
        const panel = getPanel(t.resource_id);
        const typeColor = MEETING_TYPE_COLORS[t.meeting_type] || MEETING_TYPE_COLORS.other;

        return (
          <div
            key={t.resource_id}
            style={{
              borderBottom: "1px solid #f3f4f6",
              backgroundColor: isSelected ? "#eff6ff" : "white",
              cursor: "pointer",
              transition: "background-color 0.15s",
            }}
            onClick={() => onSelect(isSelected ? null : t.resource_id)}
          >
            <div style={{ padding: "12px 16px" }}>
              <div style={{ fontWeight: 600, fontSize: "14px", color: "#111827", marginBottom: "4px" }}>
                {t.title || "(untitled)"}
              </div>
              <div style={{ display: "flex", gap: "6px", alignItems: "center" }}>
                <span style={{
                  fontSize: "11px", padding: "2px 7px", borderRadius: "10px",
                  background: typeColor, color: "#374151", fontWeight: 500,
                }}>
                  {t.meeting_type || "meeting"}
                </span>
                {t.meeting_date && (
                  <span style={{ fontSize: "12px", color: "#6b7280" }}>{t.meeting_date}</span>
                )}
              </div>
            </div>

            {isSelected && (
              <div style={{ padding: "0 16px 12px" }}>
                <div style={{ display: "flex", gap: "8px", marginBottom: "10px" }}>
                  <button
                    onClick={(e) => { e.stopPropagation(); handleSummarize(t.resource_id); }}
                    disabled={!!panel.loading}
                    style={btnStyle("#3b82f6")}
                  >
                    {panel.loading === "summarize" ? "Summarizing..." : "Summarize"}
                  </button>
                  <button
                    onClick={(e) => { e.stopPropagation(); handleFollowups(t.resource_id); }}
                    disabled={!!panel.loading}
                    style={btnStyle("#10b981")}
                  >
                    {panel.loading === "followups" ? "Extracting..." : "Follow-ups"}
                  </button>
                </div>

                {panel.error && (
                  <div style={resultBox("#fee2e2", "#7f1d1d")}>
                    <strong>Error:</strong> {panel.error}
                  </div>
                )}

                {panel.summary && (
                  <div style={resultBox("#f0f9ff", "#1e3a5f")}>
                    <strong style={{ fontSize: "12px", display: "block", marginBottom: "6px" }}>
                      Summary
                    </strong>
                    <p style={{ whiteSpace: "pre-wrap", margin: 0, fontSize: "13px", lineHeight: "1.5" }}>
                      {panel.summary}
                    </p>
                  </div>
                )}

                {panel.followups && (
                  <div style={resultBox("#f0fdf4", "#14532d")}>
                    <strong style={{ fontSize: "12px", display: "block", marginBottom: "6px" }}>
                      Action Items & Follow-ups
                    </strong>
                    <p style={{ whiteSpace: "pre-wrap", margin: 0, fontSize: "13px", lineHeight: "1.5" }}>
                      {panel.followups}
                    </p>
                  </div>
                )}

                <div style={{ fontSize: "10px", color: "#9ca3af", marginTop: "6px", wordBreak: "break-all" }}>
                  ID: {t.resource_id}
                </div>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

function btnStyle(bg) {
  return {
    flex: 1, padding: "6px 0", background: bg, color: "white",
    border: "none", borderRadius: "6px", cursor: "pointer",
    fontSize: "12px", fontWeight: 600,
  };
}

function resultBox(bg, color) {
  return {
    background: bg, color, padding: "10px 12px", borderRadius: "6px",
    marginBottom: "8px", fontSize: "13px",
  };
}
