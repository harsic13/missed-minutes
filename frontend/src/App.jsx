import { useState, useEffect } from "react";
import TranscriptList from "./components/TranscriptList";
import ChatPanel from "./components/ChatPanel";
import UploadModal from "./components/UploadModal";
import { listTranscripts } from "./api";

export default function App() {
  const [transcripts, setTranscripts] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [showUpload, setShowUpload] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadTranscripts = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await listTranscripts();
      setTranscripts(data.items || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadTranscripts(); }, []);

  const handleUploadSuccess = () => {
    setShowUpload(false);
    loadTranscripts();
  };

  return (
    <div style={{ display: "flex", height: "100vh", fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif", background: "#f9fafb" }}>
      {/* Left sidebar: transcript list */}
      <div style={{ width: "320px", borderRight: "1px solid #e5e7eb", background: "white", display: "flex", flexDirection: "column", overflow: "hidden" }}>
        {/* Sidebar header */}
        <div style={{ padding: "16px", borderBottom: "1px solid #e5e7eb" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "8px", marginBottom: "12px" }}>
            <div style={{
              width: "32px", height: "32px", borderRadius: "8px",
              background: "#3b82f6", color: "white", display: "flex",
              alignItems: "center", justifyContent: "center", fontSize: "16px", fontWeight: 700,
            }}>M</div>
            <div>
              <div style={{ fontWeight: 700, fontSize: "15px", lineHeight: 1 }}>Missed Minutes</div>
              <div style={{ fontSize: "11px", color: "#6b7280", marginTop: "2px" }}>Employee Brain</div>
            </div>
          </div>
          <button
            onClick={() => setShowUpload(true)}
            style={{
              width: "100%", padding: "8px 0", background: "#3b82f6",
              color: "white", border: "none", borderRadius: "8px",
              cursor: "pointer", fontSize: "14px", fontWeight: 600,
            }}
          >
            + Upload Transcript
          </button>
        </div>

        {/* Transcript list */}
        <div style={{ flex: 1, overflow: "auto" }}>
          {loading ? (
            <div style={{ padding: "24px", color: "#6b7280", fontSize: "14px", textAlign: "center" }}>
              Loading transcripts...
            </div>
          ) : error ? (
            <div style={{ padding: "16px", color: "#ef4444", fontSize: "13px" }}>
              <strong>Error:</strong> {error}
              <button onClick={loadTranscripts} style={{ display: "block", marginTop: "8px", fontSize: "12px" }}>
                Retry
              </button>
            </div>
          ) : (
            <TranscriptList
              transcripts={transcripts}
              selectedId={selectedId}
              onSelect={setSelectedId}
            />
          )}
        </div>

        {/* API link footer */}
        <div style={{ padding: "10px 16px", borderTop: "1px solid #f3f4f6", fontSize: "11px", color: "#9ca3af" }}>
          <a href="http://localhost:8000/docs" target="_blank" rel="noreferrer" style={{ color: "#6b7280" }}>
            OpenAPI Docs
          </a>
          {" · "}
          <a href="http://localhost:8000/openapi.json" target="_blank" rel="noreferrer" style={{ color: "#6b7280" }}>
            openapi.json
          </a>
        </div>
      </div>

      {/* Main panel: chat */}
      <div style={{ flex: 1, display: "flex", flexDirection: "column", minWidth: 0 }}>
        <ChatPanel selectedTranscriptId={selectedId} />
      </div>

      {/* Upload modal */}
      {showUpload && (
        <UploadModal onClose={() => setShowUpload(false)} onSuccess={handleUploadSuccess} />
      )}
    </div>
  );
}
