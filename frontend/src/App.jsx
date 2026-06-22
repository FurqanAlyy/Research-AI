import { useState } from 'react';
import Header from './components/Header.jsx';
import PDFUpload from './components/PDFUpload.jsx';
import ChatPanel from './components/ChatPanel.jsx';
import ResultsPanel from './components/ResultsPanel.jsx';

export default function App() {
  const [session, setSession] = useState(null);
  const [messages, setMessages] = useState([]);
  const [results, setResults] = useState({ summary: null, papers: [], webResults: [] });
  const [loading, setLoading] = useState(false);

  function handleUpload(sessionData) {
    setSession(sessionData);
    setResults({ summary: null, papers: [], webResults: [] });
    setMessages([{ role: 'assistant', type: 'welcome', data: sessionData }]);
  }

  async function handleSendMessage(query) {
    if (!session || !query.trim() || loading) return;

    setMessages(prev => [...prev, { role: 'user', type: 'text', content: query }]);
    setLoading(true);

    try {
      const res = await fetch('/api/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: session.session_id, query }),
      });
      const data = await res.json();

      if (!res.ok) throw new Error(data.error || 'Query failed');

      setMessages(prev => [...prev, { role: 'assistant', ...data }]);

      if (data.type === 'summary') {
        setResults(prev => ({ ...prev, summary: data.content }));
      } else if (data.type === 'papers') {
        setResults(prev => ({ ...prev, papers: data.papers || [] }));
      } else if (data.type === 'web_results') {
        setResults(prev => ({ ...prev, webResults: data.results || [] }));
      }
    } catch (err) {
      setMessages(prev => [
        ...prev,
        { role: 'assistant', type: 'error', content: err.message },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app">
      <Header ready={!!session} uploading={loading} />
      <main className="main-content">
        <aside className="panel upload-panel">
          <p className="panel-title">PDF Document</p>
          <PDFUpload onUpload={handleUpload} session={session} onQuickAction={handleSendMessage} loading={loading} />
        </aside>

        <section className="panel chat-panel">
          <p className="panel-title">Research Chat</p>
          <ChatPanel
            messages={messages}
            onSendMessage={handleSendMessage}
            loading={loading}
            hasSession={!!session}
          />
        </section>

        <aside className="panel results-panel">
          <ResultsPanel results={results} />
        </aside>
      </main>
    </div>
  );
}
