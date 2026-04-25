import { useRef, useState } from 'react';
import { uploadFiles } from '../services/api.js';

const MAX_FILES = 5;
const ACCEPT = '.pdf,.csv,.txt,.json,.md,.markdown';

export default function FileUploader({ userId, uploadedFiles, onUploaded, onError }) {
  const [pending, setPending] = useState([]);
  const [busy, setBusy] = useState(false);
  const inputRef = useRef(null);

  const remaining = MAX_FILES - uploadedFiles.length;

  function onPick(e) {
    const picked = Array.from(e.target.files || []);
    const merged = [...pending, ...picked].slice(0, remaining);
    setPending(merged);
    if (inputRef.current) inputRef.current.value = '';
  }

  function removePending(i) {
    setPending(pending.filter((_, idx) => idx !== i));
  }

  async function submit() {
    if (!pending.length) return;
    setBusy(true);
    try {
      const data = await uploadFiles(userId, pending);
      onUploaded(data.files);
      setPending([]);
    } catch (err) {
      onError(err?.response?.data?.detail || err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card">
      <h2>1. Upload documents</h2>
      <p className="muted">
        PDF, CSV, TXT, JSON, or Markdown — up to {MAX_FILES} files. {remaining}{' '}
        slot{remaining === 1 ? '' : 's'} left.
      </p>

      <div className="uploader">
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPT}
          multiple
          onChange={onPick}
          disabled={busy || remaining <= 0}
        />
        <button
          onClick={submit}
          disabled={busy || pending.length === 0 || remaining <= 0}
        >
          {busy ? 'Uploading…' : `Upload ${pending.length || ''}`}
        </button>
      </div>

      {pending.length > 0 && (
        <div className="filelist">
          <h4>Pending</h4>
          {pending.map((f, i) => (
            <div className="filerow" key={`${f.name}-${i}`}>
              <span>{f.name}</span>
              <button
                className="link"
                onClick={() => removePending(i)}
                disabled={busy}
              >
                remove
              </button>
            </div>
          ))}
        </div>
      )}

      {uploadedFiles.length > 0 && (
        <div className="filelist">
          <h4>Uploaded</h4>
          {uploadedFiles.map((f) => (
            <div className="filerow" key={f.document_id}>
              <span>📄 {f.filename}</span>
              <span className="muted">{f.chunks} chunks</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
