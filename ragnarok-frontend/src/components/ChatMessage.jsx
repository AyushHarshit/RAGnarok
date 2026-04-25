export default function ChatMessage({ role, content, sources, streaming }) {
  const isUser = role === 'user';
  return (
    <div className={`msg ${isUser ? 'msg-user' : 'msg-assistant'}`}>
      <div className="msg-role">{isUser ? 'You' : 'Assistant'}</div>
      <div className="msg-content">
        {content || (streaming ? <em className="muted">Thinking…</em> : null)}
        {streaming && content && <span className="cursor">▌</span>}
      </div>
      {sources && sources.length > 0 && (
        <details className="sources">
          <summary>Sources ({sources.length})</summary>
          <ul>
            {sources.map((s, i) => (
              <li key={i}>
                <strong>{s.filename}</strong>{' '}
                <span className="muted">score {s.score.toFixed(3)}</span>
                <div className="snippet">{s.snippet}</div>
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}
