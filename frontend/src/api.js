const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const res = await fetch(`${BASE_URL}${path}`, options);
  if (!res.ok) {
    const text = await res.text();
    let message = text;
    try {
      const json = JSON.parse(text);
      message = json.detail || text;
    } catch {}
    throw new Error(message);
  }
  return res.json();
}

// --- Transcripts ---

export async function uploadTranscript({ text, title, meeting_date, meeting_type, filename }) {
  return request("/transcripts/upload", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, title, meeting_date, meeting_type, filename }),
  });
}

export async function listTranscripts(cursor = null, limit = 20) {
  const params = new URLSearchParams({ limit: String(limit) });
  if (cursor) params.append("cursor", cursor);
  return request(`/transcripts?${params}`);
}

export async function getTranscript(resource_id) {
  return request(`/transcripts/${resource_id}`);
}

export async function summarizeTranscript(resource_id) {
  return request(`/transcripts/${resource_id}/summarize`, { method: "POST" });
}

export async function getFollowups(resource_id) {
  return request(`/transcripts/${resource_id}/followups`);
}

// --- Chat ---

export async function sendChatMessage({ message, session_id }) {
  return request("/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, session_id }),
  });
}
