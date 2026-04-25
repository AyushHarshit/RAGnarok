import { useState } from 'react';
import FileUploader from '../components/FileUploader.jsx';
import ChatBox from '../components/ChatBox.jsx';
import ErrorBanner from '../components/ErrorBanner.jsx';
import useUserId from '../hooks/useUserId.js';

export default function App() {
  const [userId] = useUserId();
  const [files, setFiles] = useState([]);
  const [error, setError] = useState('');

  function handleUploaded(newFiles) {
    setFiles((prev) => [...prev, ...newFiles]);
    setError('');
  }

  return (
    <div className="app">
      <header className="header">
        <h1>⚡ RAGnarok</h1>
        <div className="muted small">
          user&nbsp;id: <code>{userId}</code>
        </div>
      </header>

      <ErrorBanner message={error} onClose={() => setError('')} />

      <main className="grid">
        <FileUploader
          userId={userId}
          uploadedFiles={files}
          onUploaded={handleUploaded}
          onError={setError}
        />
        <ChatBox
          userId={userId}
          hasDocuments={files.length > 0}
          onError={setError}
        />
      </main>

      <footer className="footer muted small">
        Answers come <strong>only</strong> from your uploaded documents. Powered
        locally by FAISS, SentenceTransformers, and Ollama.
      </footer>
    </div>
  );
}
