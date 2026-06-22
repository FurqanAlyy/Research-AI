import { useState } from 'react';

const TABS = [
  { id: 'summary', label: 'Summary', icon: '📝' },
  { id: 'papers', label: 'Similar Papers', icon: '🔗' },
  { id: 'web', label: 'Web Results', icon: '🌐' },
];

export default function ResultsPanel({ results }) {
  const [activeTab, setActiveTab] = useState('summary');

  const counts = {
    summary: results.summary ? 1 : 0,
    papers: results.papers.length,
    web: results.webResults.length,
  };

  return (
    <>
      <div className="results-tabs">
        {TABS.map(tab => (
          <button
            key={tab.id}
            className={`tab-btn${activeTab === tab.id ? ' active' : ''}`}
            onClick={() => setActiveTab(tab.id)}
          >
            {tab.icon} {tab.label}
            {counts[tab.id] > 0 && <span className="tab-badge">{counts[tab.id]}</span>}
          </button>
        ))}
      </div>

      <div className="results-content">
        {activeTab === 'summary' && <SummaryTab summary={results.summary} />}
        {activeTab === 'papers' && <PapersTab papers={results.papers} />}
        {activeTab === 'web' && <WebTab results={results.webResults} />}
      </div>
    </>
  );
}

function SummaryTab({ summary }) {
  if (!summary) {
    return (
      <div className="empty-results">
        <div className="empty-icon">📝</div>
        <p>Ask to &ldquo;summarize&rdquo; your paper to see a summary here.</p>
      </div>
    );
  }
  return <div className="results-summary">{summary}</div>;
}

function PapersTab({ papers }) {
  if (!papers.length) {
    return (
      <div className="empty-results">
        <div className="empty-icon">🔗</div>
        <p>Ask to &ldquo;find similar papers&rdquo; to see recommendations here.</p>
      </div>
    );
  }
  return (
    <>
      {papers.map((p, i) => (
        <div key={i} className="results-paper-card">
          <div className="results-paper-title">{p.title}</div>
          <div className="results-paper-meta">
            {p.authors?.slice(0, 2).join(', ')}{p.authors?.length > 2 ? ' et al.' : ''} · {p.year} · {p.category}
          </div>
          <div className="results-paper-abstract">{p.abstract}</div>
          {p.similarity != null && (
            <span className="results-sim-badge">{(p.similarity * 100).toFixed(0)}% match</span>
          )}
        </div>
      ))}
    </>
  );
}

function WebTab({ results }) {
  if (!results.length) {
    return (
      <div className="empty-results">
        <div className="empty-icon">🌐</div>
        <p>Type &ldquo;search web for [topic]&rdquo; to see web results here.</p>
      </div>
    );
  }
  return (
    <>
      {results.map((r, i) => (
        <div key={i} className="results-web-card">
          <a className="results-web-title" href={r.url} target="_blank" rel="noreferrer">
            {r.title}
          </a>
          <div className="results-web-url">{r.url}</div>
          <div className="results-web-snippet">{r.snippet}</div>
        </div>
      ))}
    </>
  );
}
