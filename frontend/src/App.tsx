import React, { useState, useRef, useEffect, useCallback } from 'react';
import { uploadFiles, getSession, sendChat } from './utils/api';
import './App.css';

type AppState = 'upload' | 'processing' | 'results' | 'error';

const SUGGESTIONS = [
  "Does this candidate have a relevant degree?",
  "Can they lead a backend team?",
  "What cloud experience do they have?",
  "Are they eligible to work in the US?",
  "How many years of experience do they have?",
];

export default function App() {
  const [appState, setAppState] = useState<AppState>('upload');
  const [resume, setResume] = useState<File | null>(null);
  const [jd, setJd] = useState<File | null>(null);
  const [sessionId, setSessionId] = useState('');
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState('');
  const [activeTab, setActiveTab] = useState<'analysis' | 'chat'>('analysis');
  const [messages, setMessages] = useState<any[]>([]);
  const [chatInput, setChatInput] = useState('');
  const [chatLoading, setChatLoading] = useState(false);
  const [procStep, setProcStep] = useState(0);
  const chatEndRef = useRef<HTMLDivElement>(null);
  const pollRef = useRef<any>(null);

  const steps = ['Extracting text...', 'Generating embeddings...', 'Building vector index...', 'Analyzing match...', 'Preparing insights...'];

  useEffect(() => { chatEndRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages]);

  const pollSession = useCallback((sid: string) => {
    let stepIdx = 0;
    pollRef.current = setInterval(async () => {
      stepIdx = (stepIdx + 1) % steps.length;
      setProcStep(stepIdx);
      try {
        const data = await getSession(sid);
        if (data.status === 'ready') {
          clearInterval(pollRef.current);
          setResult(data);
          setMessages([{ role: 'assistant', content: "👋 Hi! I'm your AI recruiter assistant powered by Gemini + RAG. Ask me anything about this candidate!" }]);
          setAppState('results');
        } else if (data.status === 'error') {
          clearInterval(pollRef.current);
          setError(data.error || 'Processing failed');
          setAppState('error');
        }
      } catch { clearInterval(pollRef.current); setError('Connection lost'); setAppState('error'); }
    }, 2500);
  }, []);

  const handleAnalyze = async () => {
    if (!resume || !jd) return;
    setAppState('processing'); setProcStep(0);
    try {
      const { session_id } = await uploadFiles(resume, jd);
      setSessionId(session_id);
      pollSession(session_id);
    } catch (e: any) {
      setError(e?.response?.data?.detail || 'Upload failed');
      setAppState('error');
    }
  };

  const handleChat = async (text?: string) => {
    const msg = text || chatInput.trim();
    if (!msg || chatLoading) return;
    setChatInput('');
    setMessages(p => [...p, { role: 'user', content: msg }]);
    setChatLoading(true);
    try {
      const data = await sendChat(sessionId, msg);
      setMessages(p => [...p, { role: 'assistant', content: data.answer, chunks: data.retrieved_chunks }]);
    } catch {
      setMessages(p => [...p, { role: 'assistant', content: '⚠️ Error generating response. Please try again.' }]);
    } finally { setChatLoading(false); }
  };

  const handleReset = () => {
    if (pollRef.current) clearInterval(pollRef.current);
    setAppState('upload'); setResume(null); setJd(null);
    setResult(null); setError(''); setMessages([]); setActiveTab('analysis');
  };

  const score = result?.match_analysis?.score || 0;
  const scoreColor = score >= 70 ? '#6ee7b7' : score >= 50 ? '#fbbf24' : '#f87171';

  return (
    <div className="app">
      {/* Header */}
      <header className="header">
        <div className="header-inner">
          <div className="logo">
            <div className="logo-dot" />
            <span>ResumeRAG</span>
          </div>
          <div className="header-right">
            <span className="badge">Gemini + RAG</span>
            {result && <button className="btn-ghost" onClick={handleReset}>↩ New Analysis</button>}
          </div>
        </div>
      </header>

      <main className="main">

        {/* ── UPLOAD ── */}
        {appState === 'upload' && (
          <div className="upload-page">
            <div className="hero">
              <p className="hero-label">AI-Powered Screening</p>
              <h1>Screen resumes<br /><span className="gradient-text">intelligently.</span></h1>
              <p className="hero-sub">Upload a resume and job description to get an instant match score, key insights, and an AI chat assistant powered by RAG + Gemini.</p>
            </div>

            <div className="upload-cards">
              <DropZone label="Resume" icon="📄" file={resume} onFile={setResume} />
              <div className="upload-divider">vs</div>
              <DropZone label="Job Description" icon="📋" file={jd} onFile={setJd} />
            </div>

            <button className="btn-primary" disabled={!resume || !jd} onClick={handleAnalyze}>
              <span>Analyze Match</span>
              <span className="btn-arrow">→</span>
            </button>

            <div className="flow-steps">
              {['Upload files', 'AI embeds & indexes', 'Get match score', 'Chat via RAG'].map((s, i) => (
                <div key={i} className="flow-step"><span className="flow-num">{i + 1}</span>{s}</div>
              ))}
            </div>
          </div>
        )}

        {/* ── PROCESSING ── */}
        {appState === 'processing' && (
          <div className="center-page">
            <div className="proc-ring">
              <svg viewBox="0 0 100 100" className="proc-svg">
                <circle cx="50" cy="50" r="42" fill="none" stroke="#1a1a26" strokeWidth="8" />
                <circle cx="50" cy="50" r="42" fill="none" stroke="#6ee7b7" strokeWidth="8"
                  strokeDasharray="263" strokeDashoffset="200"
                  strokeLinecap="round" transform="rotate(-90 50 50)" className="proc-arc" />
              </svg>
              <span className="proc-icon">🧠</span>
            </div>
            <h2>Analyzing Documents</h2>
            <p className="proc-status">{steps[procStep]}</p>
            <p className="proc-note">Usually takes 20–40 seconds</p>
          </div>
        )}

        {/* ── ERROR ── */}
        {appState === 'error' && (
          <div className="center-page">
            <div className="error-icon">⚠️</div>
            <h2>Something went wrong</h2>
            <p className="muted">{error}</p>
            <button className="btn-primary" onClick={handleReset}>Try Again</button>
          </div>
        )}

        {/* ── RESULTS ── */}
        {appState === 'results' && result && (
          <div className="results-page">
            <div className="tabs">
              <button className={`tab ${activeTab === 'analysis' ? 'active' : ''}`} onClick={() => setActiveTab('analysis')}>📊 Match Analysis</button>
              <button className={`tab ${activeTab === 'chat' ? 'active' : ''}`} onClick={() => setActiveTab('chat')}>💬 Ask Questions</button>
            </div>

            {activeTab === 'analysis' && (
              <div className="analysis">
                {/* Score hero */}
                <div className="score-hero">
                  <div className="score-ring-wrap">
                    <svg viewBox="0 0 140 140" width="140" height="140">
                      <circle cx="70" cy="70" r="54" fill="none" stroke="#1a1a26" strokeWidth="12" />
                      <circle cx="70" cy="70" r="54" fill="none" stroke={scoreColor} strokeWidth="12"
                        strokeDasharray={`${2 * Math.PI * 54}`}
                        strokeDashoffset={`${2 * Math.PI * 54 * (1 - score / 100)}`}
                        strokeLinecap="round" transform="rotate(-90 70 70)"
                        style={{ transition: 'stroke-dashoffset 1.2s ease' }} />
                    </svg>
                    <div className="score-inner">
                      <span className="score-num" style={{ color: scoreColor }}>{score}%</span>
                      <span className="score-lbl">Match</span>
                    </div>
                  </div>
                  <div className="score-info">
                    {result.parsed_resume?.name && <p className="candidate-name">{result.parsed_resume.name}</p>}
                    <p className="assessment">{result.match_analysis?.overall_assessment}</p>
                  </div>
                </div>

                {/* Insights grid */}
                <div className="insights-grid">
                  <div className="card">
                    <h3 className="card-title green">✅ Strengths</h3>
                    <ul>{result.match_analysis?.strengths?.map((s: string, i: number) => <li key={i} className="insight strength">{s}</li>)}</ul>
                  </div>
                  <div className="card">
                    <h3 className="card-title red">❌ Gaps</h3>
                    <ul>{result.match_analysis?.gaps?.map((g: string, i: number) => <li key={i} className="insight gap">{g}</li>)}</ul>
                  </div>
                  <div className="card">
                    <h3 className="card-title blue">🎯 Matched Skills</h3>
                    <div className="pills">{result.match_analysis?.matched_skills?.map((s: string, i: number) => <span key={i} className="pill matched">{s}</span>)}</div>
                    {result.match_analysis?.missing_skills?.length > 0 && <>
                      <h3 className="card-title warn" style={{marginTop:'16px'}}>⚠️ Missing Skills</h3>
                      <div className="pills">{result.match_analysis?.missing_skills?.map((s: string, i: number) => <span key={i} className="pill missing">{s}</span>)}</div>
                    </>}
                  </div>
                  {result.parsed_resume?.education?.length > 0 && (
                    <div className="card">
                      <h3 className="card-title">🎓 Education</h3>
                      {result.parsed_resume.education.map((e: any, i: number) => (
                        <div key={i} className="detail-row"><strong>{e.degree}{e.field ? ` in ${e.field}` : ''}</strong><span className="muted">{e.institution}{e.year ? ` · ${e.year}` : ''}</span></div>
                      ))}
                    </div>
                  )}
                  {result.parsed_resume?.experience?.length > 0 && (
                    <div className="card">
                      <h3 className="card-title">💼 Experience</h3>
                      {result.parsed_resume.experience.slice(0, 3).map((e: any, i: number) => (
                        <div key={i} className="detail-row"><strong>{e.role}</strong><span className="muted">{e.company} · {e.duration}</span></div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )}

            {activeTab === 'chat' && (
              <div className="chat">
                <div className="chat-messages">
                  {messages.map((m, i) => (
                    <div key={i} className={`msg ${m.role}`}>
                      <div className="msg-avatar">{m.role === 'user' ? '👤' : '🤖'}</div>
                      <div className="msg-body">
                        <p>{m.content}</p>
                        {m.chunks && <span className="rag-tag">↳ {m.chunks} chunks retrieved via RAG</span>}
                      </div>
                    </div>
                  ))}
                  {chatLoading && (
                    <div className="msg assistant">
                      <div className="msg-avatar">🤖</div>
                      <div className="msg-body"><div className="typing"><span/><span/><span/></div></div>
                    </div>
                  )}
                  <div ref={chatEndRef} />
                </div>
                {messages.length <= 1 && (
                  <div className="suggestions">
                    {SUGGESTIONS.map((s, i) => <button key={i} className="suggestion" onClick={() => handleChat(s)}>{s}</button>)}
                  </div>
                )}
                <div className="chat-input">
                  <textarea value={chatInput} onChange={e => setChatInput(e.target.value)}
                    onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleChat(); }}}
                    placeholder="Ask about the candidate... (Enter to send)" rows={2} disabled={chatLoading} />
                  <button className="send-btn" onClick={() => handleChat()} disabled={!chatInput.trim() || chatLoading}>→</button>
                </div>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}

function DropZone({ label, icon, file, onFile }: any) {
  const [drag, setDrag] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  return (
    <div className={`dropzone ${drag ? 'drag' : ''} ${file ? 'has-file' : ''}`}
      onDragOver={e => { e.preventDefault(); setDrag(true); }}
      onDragLeave={() => setDrag(false)}
      onDrop={e => { e.preventDefault(); setDrag(false); const f = e.dataTransfer.files[0]; if (f) onFile(f); }}
      onClick={() => inputRef.current?.click()}>
      <input ref={inputRef} type="file" accept=".pdf,.txt" style={{ display: 'none' }} onChange={e => { const f = e.target.files?.[0]; if (f) onFile(f); }} />
      <div className="dz-icon">{file ? '✅' : icon}</div>
      <p className="dz-label">{label}</p>
      {file ? <p className="dz-file">{file.name}</p> : <p className="dz-hint">PDF or TXT · Drop or click</p>}
    </div>
  );
}
