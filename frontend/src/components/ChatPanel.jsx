import { useEffect, useRef, useState } from 'react';

export default function ChatPanel({ messages, onSendMessage, loading, hasSession }) {
  const [input, setInput] = useState('');
  const bottomRef = useRef(null);
  const textareaRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  function submit() {
    const q = input.trim();
    if (!q || loading || !hasSession) return;
    setInput('');
    onSendMessage(q);
  }

  function onKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  }

  return (
    <>
      <div className="messages-list">
        {messages.length === 0 ? (
          <div className="empty-chat">
            <div className="empty-icon">💬</div>
            <h3>Start a conversation</h3>
            <p>Upload a PDF on the left to begin asking questions about it.</p>
          </div>
        ) : (
          messages.map((msg, i) => <Message key={i} msg={msg} />)
        )}

        {loading && (
          <div className="message assistant">
            <div className="message-bubble">
              <div className="thinking">
                <div className="thinking-dot" />
                <div className="thinking-dot" />
                <div className="thinking-dot" />
              </div>
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      <div className="chat-input-area">
        <textarea
          ref={textareaRef}
          className="chat-input"
          placeholder={hasSession ? 'Ask a question, or type "summarize"…' : 'Upload a PDF first to start chatting'}
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={onKeyDown}
          disabled={!hasSession || loading}
          rows={1}
        />
        <button className="send-btn" onClick={submit} disabled={!hasSession || loading || !input.trim()} title="Send">
          ↑
        </button>
      </div>
    </>
  );
}

function Message({ msg }) {
  if (msg.role === 'user') {
    return (
      <div className="message user">
        <div className="message-bubble">{msg.content}</div>
      </div>
    );
  }

  // Error messages get the bubble directly (no inner wrapper)
  if (msg.type === 'error') {
    return (
      <div className="message assistant">
        <div className="message-bubble error">⚠️ {msg.content}</div>
      </div>
    );
  }

  return (
    <div className="message assistant">
      <div className="message-bubble">
        {msg.type === 'welcome' && <WelcomeMsg data={msg.data} />}
        {msg.type === 'summary' && <SummaryMsg content={msg.content} topic={msg.topic} />}
        {msg.type === 'answer' && <AnswerMsg question={msg.question} sections={msg.sections} />}
        {msg.type === 'papers' && <PapersMsg papers={msg.papers} message={msg.message} />}
        {msg.type === 'web_results' && <WebMsg query={msg.query} results={msg.results} />}
      </div>
    </div>
  );
}

function WelcomeMsg({ data }) {
  return (
    <div className="welcome-msg">
      <h4>📄 {data.filename}</h4>
      <div className="meta-chips">
        <span className="meta-chip">📄 {data.page_count} pages</span>
        <span className="meta-chip">📝 ~{data.word_count?.toLocaleString()} words</span>
        {data.topic && <span className="meta-chip">🏷️ {data.topic}</span>}
      </div>
      <ul className="welcome-tips">
        <li>💡 Ask any question about the paper</li>
        <li>📝 Type <strong>"summarize"</strong> for a summary</li>
        <li>🔗 Type <strong>"find similar papers"</strong> for recommendations</li>
        <li>🌐 Type <strong>"search web for [topic]"</strong> to search online</li>
      </ul>
    </div>
  );
}

function SummaryMsg({ content, topic }) {
  return (
    <div className="summary-msg">
      <h4>📝 Summary{topic ? ` · ${topic}` : ''}</h4>
      <div className="summary-text">{content}</div>
    </div>
  );
}

function AnswerMsg({ question, sections }) {
  if (!sections || sections.length === 0) {
    return <div className="answer-msg"><p style={{ color: 'var(--text-muted)', fontSize: 13 }}>No relevant sections found.</p></div>;
  }
  return (
    <div className="answer-msg">
      <h4>Relevant sections</h4>
      {sections.map((s, i) => (
        <div key={i} className="answer-section">
          {s.text}
          {s.score != null && (
            <div className="section-score">Relevance: {(s.score * 100).toFixed(0)}%</div>
          )}
        </div>
      ))}
    </div>
  );
}

function PapersMsg({ papers, message }) {
  if (message && (!papers || papers.length === 0)) {
    return <div className="papers-msg"><p style={{ color: 'var(--text-muted)', fontSize: 13 }}>{message}</p></div>;
  }
  return (
    <div className="papers-msg">
      <h4>🔗 Similar papers ({papers.length})</h4>
      {papers.map((p, i) => (
        <div key={i} className="paper-card">
          <div className="paper-title">{p.title}</div>
          <div className="paper-meta">
            {p.authors?.slice(0, 2).join(', ')}{p.authors?.length > 2 ? ' et al.' : ''} · {p.year} · {p.category}
          </div>
          <div className="paper-abstract">{p.abstract}</div>
          {p.similarity != null && (
            <span className="similarity-badge">
              {(p.similarity * 100).toFixed(0)}% match
            </span>
          )}
        </div>
      ))}
    </div>
  );
}

function WebMsg({ query, results }) {
  return (
    <div className="web-msg">
      <h4>🌐 Web results for &ldquo;{query}&rdquo;</h4>
      {results.map((r, i) => (
        <div key={i} className="web-result">
          <a className="web-result-title" href={r.url} target="_blank" rel="noreferrer">
            {r.title}
          </a>
          <div className="web-result-url">{r.url}</div>
          <div className="web-result-snippet">{r.snippet}</div>
        </div>
      ))}
    </div>
  );
}
