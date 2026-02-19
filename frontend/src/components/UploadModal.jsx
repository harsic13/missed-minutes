import { useState } from "react";
import { uploadTranscript } from "../api";

const MEETING_TYPES = [
  { value: "standup", label: "Standup" },
  { value: "planning", label: "Sprint Planning" },
  { value: "retro", label: "Retrospective" },
  { value: "demo", label: "Product Demo" },
  { value: "review", label: "Requirements Review" },
  { value: "other", label: "Other" },
];

export default function UploadModal({ onClose, onSuccess }) {
  const [form, setForm] = useState({
    title: "",
    meeting_date: new Date().toISOString().split("T")[0],
    meeting_type: "standup",
    text: "",
  });
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const set = (key, value) => setForm((prev) => ({ ...prev, [key]: value }));

  const handleFileChange = (e) => {
    const f = e.target.files[0];
    if (!f) return;
    setFile(f);
    const reader = new FileReader();
    reader.onload = (ev) => set("text", ev.target.result);
    reader.readAsText(f);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.title.trim()) { setError("Meeting title is required."); return; }
    if (!form.text.trim()) { setError("Transcript content is required."); return; }
    setLoading(true);
    setError(null);
    try {
      const result = await uploadTranscript({ ...form, filename: file?.name });
      onSuccess(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={styles.overlay}>
      <div style={styles.modal}>
        <div style={styles.header}>
          <h2 style={{ margin: 0, fontSize: "18px" }}>Upload Transcript</h2>
          <button onClick={onClose} style={styles.closeBtn}>✕</button>
        </div>

        <form onSubmit={handleSubmit} style={styles.form}>
          <label style={styles.label}>Meeting Title *</label>
          <input
            value={form.title}
            onChange={(e) => set("title", e.target.value)}
            placeholder="e.g. Sprint 23 Planning"
            style={styles.input}
            required
          />

          <div style={{ display: "flex", gap: "12px" }}>
            <div style={{ flex: 1 }}>
              <label style={styles.label}>Meeting Date *</label>
              <input
                type="date"
                value={form.meeting_date}
                onChange={(e) => set("meeting_date", e.target.value)}
                style={styles.input}
                required
              />
            </div>
            <div style={{ flex: 1 }}>
              <label style={styles.label}>Meeting Type *</label>
              <select
                value={form.meeting_type}
                onChange={(e) => set("meeting_type", e.target.value)}
                style={styles.input}
              >
                {MEETING_TYPES.map((t) => (
                  <option key={t.value} value={t.value}>{t.label}</option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label style={styles.label}>Upload .txt file</label>
            <input type="file" accept=".txt" onChange={handleFileChange} />
            <p style={{ margin: "4px 0 0", fontSize: "12px", color: "#6b7280" }}>
              Or paste the transcript text below
            </p>
          </div>

          <div>
            <label style={styles.label}>Transcript Content *</label>
            <textarea
              value={form.text}
              onChange={(e) => set("text", e.target.value)}
              placeholder="Paste transcript text here..."
              rows={9}
              style={{ ...styles.input, resize: "vertical", fontFamily: "monospace", fontSize: "13px" }}
              required
            />
          </div>

          {error && <p style={{ color: "#ef4444", fontSize: "14px", margin: 0 }}>{error}</p>}

          <div style={{ display: "flex", gap: "8px", justifyContent: "flex-end" }}>
            <button type="button" onClick={onClose} style={styles.cancelBtn}>Cancel</button>
            <button type="submit" disabled={loading} style={styles.submitBtn}>
              {loading ? "Uploading & Indexing..." : "Upload & Index"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

const styles = {
  overlay: {
    position: "fixed", inset: 0, background: "rgba(0,0,0,0.55)",
    display: "flex", alignItems: "center", justifyContent: "center", zIndex: 50,
  },
  modal: {
    background: "white", borderRadius: "10px", padding: "24px",
    width: "520px", maxHeight: "88vh", overflow: "auto",
    boxShadow: "0 20px 60px rgba(0,0,0,0.3)",
  },
  header: {
    display: "flex", justifyContent: "space-between", alignItems: "center",
    marginBottom: "20px",
  },
  closeBtn: {
    background: "none", border: "none", fontSize: "18px", cursor: "pointer",
    color: "#6b7280", padding: "4px 8px",
  },
  form: { display: "flex", flexDirection: "column", gap: "14px" },
  label: { display: "block", marginBottom: "4px", fontSize: "13px", fontWeight: 600, color: "#374151" },
  input: {
    width: "100%", padding: "8px 10px", border: "1px solid #d1d5db",
    borderRadius: "6px", fontSize: "14px", boxSizing: "border-box",
  },
  cancelBtn: {
    padding: "8px 16px", background: "#f3f4f6", border: "1px solid #d1d5db",
    borderRadius: "6px", cursor: "pointer", fontSize: "14px",
  },
  submitBtn: {
    padding: "8px 20px", background: "#3b82f6", color: "white",
    border: "none", borderRadius: "6px", cursor: "pointer", fontSize: "14px", fontWeight: 600,
  },
};
