import axios from 'axios';

const baseURL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

// 90s timeout to absorb Render free-tier cold starts (~30–60s) plus
// HuggingFace Inference cold starts (~5–20s).
export const api = axios.create({ baseURL, timeout: 90_000 });

export async function uploadFiles(userId, files) {
  const form = new FormData();
  form.append('user_id', userId);
  for (const f of files) form.append('files', f);
  const { data } = await api.post('/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

export async function askQuestion(userId, question, topK = 4) {
  const { data } = await api.post('/ask', {
    user_id: userId,
    question,
    top_k: topK,
    stream: false,
  });
  return data;
}

/**
 * Streamed ask using fetch (SSE-style events from backend).
 * Calls callbacks: onSources(list), onToken(string), onDone(), onError(string).
 */
export async function askQuestionStream(userId, question, callbacks, topK = 4) {
  const { onSources, onToken, onDone, onError } = callbacks;
  const resp = await fetch(`${baseURL}/ask`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      user_id: userId,
      question,
      top_k: topK,
      stream: true,
    }),
  });

  if (!resp.ok) {
    const text = await resp.text();
    onError?.(text || `HTTP ${resp.status}`);
    return;
  }

  const reader = resp.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    let idx;
    while ((idx = buffer.indexOf('\n\n')) !== -1) {
      const raw = buffer.slice(0, idx);
      buffer = buffer.slice(idx + 2);
      const lines = raw.split('\n');
      let event = 'message';
      let data = '';
      for (const line of lines) {
        if (line.startsWith('event:')) event = line.slice(6).trim();
        else if (line.startsWith('data:')) data += line.slice(5).trim();
      }
      try {
        if (event === 'sources') onSources?.(JSON.parse(data));
        else if (event === 'token') onToken?.(JSON.parse(data).t);
        else if (event === 'error') onError?.(JSON.parse(data).error);
        else if (event === 'done') onDone?.();
      } catch {
        /* ignore malformed event */
      }
    }
  }
  onDone?.();
}
