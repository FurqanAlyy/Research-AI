export default function Header({ ready, uploading }) {
  return (
    <header className="header">
      <div className="header-logo">
        <span className="logo-icon">🔬</span>
        ResearchAI
      </div>
      <div className="header-status">
        <span className={`status-dot ${uploading ? 'uploading' : ready ? 'ready' : ''}`} />
        {uploading ? 'Processing…' : ready ? 'Paper loaded' : 'Upload a PDF to begin'}
      </div>
    </header>
  );
}
