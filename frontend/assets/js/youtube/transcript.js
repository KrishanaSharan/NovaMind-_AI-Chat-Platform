const YT_API = "http://localhost:8000/api/youtube";

async function summarizeVideo(url, requirement, model, aiModel) {
  const res = await fetch(`${YT_API}/summarize`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      youtube_url: url,
      user_requirement: requirement,
      model: model,
      ai_model: aiModel,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Server error (${res.status})`);
  }
  return res.json();
}

async function captureVideoFrames(url, timestamps) {
  if (!timestamps || timestamps.length === 0) return [];
  const res = await fetch(`${YT_API}/capture-frames`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      youtube_url: url,
      timestamps: timestamps,
    }),
  });
  if (!res.ok) return [];
  const data = await res.json();
  return data.images || [];
}
