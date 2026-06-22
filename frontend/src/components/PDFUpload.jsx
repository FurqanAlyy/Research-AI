import { useRef, useState } from 'react';

const QUICK_ACTIONS = [
  { icon: '📝', label: 'Summarize paper', query: 'Summarize this paper' },
  { icon: '🔗', label: 'Find similar papers', query: 'Find similar papers' },
  { icon: '🌐', label: 'Web search topic', query: 'Search the web for this topic' },
];

export default function PDFUpload({ onUpload, session, onQuickAction, loading }) {
  const inputRef = useRef(null);
  const [dragOver, setDragOver] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [error, setError] = useState('');

  function pickFile(file) {
    if (!file) return;
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Only PDF files are supported.');
      return;
    }
    setError('');
    setSelectedFile(file);
  }

  async function handleUpload() {
    if (!selectedFile) return;
    setUploading(true);
    setError('');

    const form = new FormData();
    form.append('file', selectedFile);

    try {
      const res = await fetch('/api/upload', { method: 'POST', body: form });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Upload failed');
      onUpload(data);
      setSelectedFile(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  }

  function onDrop(e) {
    e.preventDefault();
    setDragOver(false);
    pickFile(e.dataTransfer.files[0]);
  }

  return (
    <>
      <div
        className={`upload-zone${dragOver ? ' drag-over' : ''}`}
        onClick={() => inputRef.current?.click()}
        onDragOver={e => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={onDrop}
      >
        <div className="upload-icon">{selectedFile ? '📄' : '📂'}</div>
        {selectedFile ? (
          <p><strong>{selectedFile.name}</strong></p>
        ) : (
          <>
            <p>Drop PDF here or <strong>click to browse</strong></p>
            <p className="file-types">PDF files only · Max 50 MB</p>
          </>
        )}
        <input
          ref={inputRef}
          type="file"
          accept=".pdf"
          style={{ display: 'none' }}
          onChange={e => pickFile(e.target.files[0])}
        />
      </div>

      {error && (
        <p style={{ color: 'var(--error)', fontSize: 12, margin: '0 14px 8px', padding: '6px 10px', background: '#fef2f2', borderRadius: 6 }}>
          {error}
        </p>
      )}

      <button
        className="upload-btn"
        onClick={handleUpload}
        disabled={!selectedFile || uploading}
      >
        {uploading ? 'Processing…' : 'Upload & Analyze'}
      </button>

      {session && (
        <div className="file-info">
          <div className="file-name">✅ {session.filename}</div>
          <div className="file-meta">
            <span>📄 {session.page_count} pages</span>
            <span>📝 ~{session.word_count?.toLocaleString()} words</span>
            {session.topic && <span>🏷️ {session.topic}</span>}
          </div>
        </div>
      )}

      {session && (
        <div className="quick-actions">
          <p>Quick actions</p>
          {QUICK_ACTIONS.map(a => (
            <button
              key={a.label}
              className="quick-btn"
              disabled={loading}
              onClick={() => onQuickAction(a.query)}
            >
              <span className="btn-icon">{a.icon}</span>
              {a.label}
            </button>
          ))}
        </div>
      )}
    </>
  );
}
