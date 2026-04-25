export default function ErrorBanner({ message, onClose }) {
  if (!message) return null;
  return (
    <div className="error-banner">
      <span>⚠️ {message}</span>
      <button className="link" onClick={onClose}>
        dismiss
      </button>
    </div>
  );
}
