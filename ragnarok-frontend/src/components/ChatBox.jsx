import { useEffect, useRef, useState } from 'react';
import ChatMessage from './ChatMessage.jsx';
import { askQuestion, askQuestionStream } from '../services/api.js';

export default function ChatBox({ userId, hasDocuments, onError }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [useStream, setUseStream] = useState(true);
  const [warmingUp, setWarmingUp] = useState(false);
  const scrollerRef = useRef(null);

  useEffect(() => {
    scrollerRef.current?.scrollTo({
      top: scrollerRef.current.scrollHeight,
      behavior: 'smooth',
    });
  }, [messages]);

  // If a request hasn't produced output within 5s, show a warming-up notice.
  // Render free tier sleeps after 15min idle; cold start can take up to ~60s.
  useEffect(() => {
    if (!busy) {
      setWarmingUp(false);
      return;
    }
    const t = setTimeout(() => setWarmingUp(true), 5000);
    return () => clearTimeout(t);
  }, [busy]);

  async function send() {
    const q = input.trim();
    if (!q || busy) return;
    if (!hasDocuments) {
      onError('Upload at least one document before asking questions.');
      return;
    }

    const userMsg = { role: 'user', content: q };
    const assistantMsg = {
      role: 'assistant',
      content: '',
      sources: [],
      streaming: true,
    };
    setMessages((m) => [...m, userMsg, assistantMsg]);
    setInput('');
    setBusy(true);

    const updateLast = (patch) =>
      setMessages((m) => {
        const copy = [...m];
        copy[copy.length - 1] = { ...copy[copy.length - 1], ...patch };
        return copy;
      });

    try {
      if (useStream) {
        await askQuestionStream(userId, q, {
          onSources: (sources) => updateLast({ sources }),
          onToken: (t) =>
            setMessages((m) => {
              const copy = [...m];
              const last = copy[copy.length - 1];
              copy[copy.length - 1] = { ...last, content: last.content + t };
              return copy;
            }),
          onDone: () => updateLast({ streaming: false }),
          onError: (err) => {
            updateLast({
              content: `⚠️ ${err}`,
              streaming: false,
            });
            onError(err);
          },
        });
      } else {
        const data = await askQuestion(userId, q);
        updateLast({
          content: data.answer,
          sources: data.sources,
          streaming: false,
        });
      }
    } catch (err) {
      const detail = err?.response?.data?.detail || err.message;
      updateLast({ content: `⚠️ ${detail}`, streaming: false });
      onError(detail);
    } finally {
      setBusy(false);
    }
  }

  function onKey(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  }

  return (
    <div className="card chat">
      <div className="chat-header">
        <h2>2. Ask questions</h2>
        <label className="muted toggle">
          <input
            type="checkbox"
            checked={useStream}
            onChange={(e) => setUseStream(e.target.checked)}
          />
          stream
        </label>
      </div>

      {warmingUp && (
        <div className="warming-banner">
          ⏳ Backend is warming up — first request after idle can take up to a
          minute on the free tier.
        </div>
      )}

      <div className="chat-scroll" ref={scrollerRef}>
        {messages.length === 0 && (
          <p className="muted">Your conversation will appear here.</p>
        )}
        {messages.map((m, i) => (
          <ChatMessage key={i} {...m} />
        ))}
      </div>

      <div className="chat-input">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={onKey}
          rows={2}
          placeholder={
            hasDocuments
              ? 'Ask something about your documents…'
              : 'Upload a document first.'
          }
          disabled={busy}
        />
        <button onClick={send} disabled={busy || !input.trim()}>
          {busy ? '…' : 'Send'}
        </button>
      </div>
    </div>
  );
}
