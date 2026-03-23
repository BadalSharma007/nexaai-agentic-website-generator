'use client'

import { useState, useRef, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { Bot, Download, Trash2, LogOut, Play, Square, Send, Eye, Clock, CheckCircle, AlertCircle, XCircle } from 'lucide-react'

type User = { id: number; email: string }
type Project = { id: number; name: string; status: string; created_at: string }
type EventData = {
  type: string; message?: string; page?: string; iteration?: number; score?: number;
  approved?: boolean; breakdown?: Record<string, number>; improvements?: string[];
  chars?: number; report?: any; features?: any; timestamp?: string; project_id?: number;
  screenshot_url?: string;
}

const API = 'http://localhost:8000'

export default function DashboardPage() {
  const router = useRouter()
  const [user, setUser] = useState<User | null>(null)
  const [projects, setProjects] = useState<Project[]>([])

  // Form
  const [reqName, setReqName] = useState('')
  const [requirement, setRequirement] = useState('')
  const [referenceUrl, setReferenceUrl] = useState('')
  const [maxIter, setMaxIter] = useState(3)
  const [threshold, setThreshold] = useState(65)

  // Pipeline
  const [phase, setPhase] = useState<'idle' | 'running' | 'waiting_feedback' | 'done' | 'error'>('idle')
  const [logs, setLogs] = useState<EventData[]>([])
  const [statusMsg, setStatusMsg] = useState('')
  const [errorMsg, setErrorMsg] = useState('')
  const [activeProject, setActiveProject] = useState<Project | null>(null)
  const [latestScreenshot, setLatestScreenshot] = useState('')
  const [feedbackText, setFeedbackText] = useState('')
  const [feedbackCountdown, setFeedbackCountdown] = useState(0)
  const [previewUrl, setPreviewUrl] = useState('')
  const logRef = useRef<HTMLDivElement>(null)
  const esRef = useRef<EventSource | null>(null)

  useEffect(() => {
    const stored = localStorage.getItem('nexa_user')
    if (!stored) { router.push('/login'); return }
    const u = JSON.parse(stored)
    setUser(u)
    fetchProjects(u.id)
  }, [router])

  const fetchProjects = async (uid: number) => {
    try { const r = await fetch(`${API}/api/projects?user_id=${uid}`); if (r.ok) setProjects(await r.json()) } catch {}
  }

  const handleLogout = () => { localStorage.removeItem('nexa_user'); router.push('/login') }

  useEffect(() => { if (logRef.current) logRef.current.scrollTop = logRef.current.scrollHeight }, [logs])

  // Countdown
  useEffect(() => {
    if (phase === 'waiting_feedback' && feedbackCountdown > 0) {
      const t = setTimeout(() => setFeedbackCountdown(c => c - 1), 1000)
      return () => clearTimeout(t)
    }
    if (feedbackCountdown === 0 && phase === 'waiting_feedback') setPhase('running')
  }, [phase, feedbackCountdown])

  const handleGenerate = async () => {
    if (!requirement.trim() || !user) return
    setPhase('running'); setLogs([]); setStatusMsg('Starting pipeline...'); setErrorMsg(''); setLatestScreenshot(''); setPreviewUrl('')
    try {
      const pName = reqName || `Project ${new Date().toLocaleTimeString()}`
      const res = await fetch(`${API}/api/generate`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: user.id, name: pName, requirement: requirement.trim(), reference_url: referenceUrl.trim(), max_iterations: maxIter, threshold }),
      })
      if (!res.ok) { const err = await res.json(); throw new Error(err.error || 'Failed') }
      const { project_id } = await res.json()
      setActiveProject({ id: project_id, name: pName, status: 'running', created_at: new Date().toISOString() })
      fetchProjects(user.id)
      listenToStream(project_id)
    } catch (err: any) { setErrorMsg(err.message); setPhase('error') }
  }

  const handleCancel = async () => {
    if (!activeProject) return
    try { await fetch(`${API}/api/projects/${activeProject.id}/cancel`, { method: 'POST' }) } catch {}
    setPhase('error'); setStatusMsg('Generation cancelled by user.')
    if (esRef.current) { esRef.current.close(); esRef.current = null }
  }

  const listenToStream = (pid: number) => {
    if (esRef.current) esRef.current.close()
    const es = new EventSource(`${API}/api/status?project_id=${pid}`)
    esRef.current = es
    es.onmessage = (e) => {
      try {
        const d: EventData = JSON.parse(e.data)
        if (d.type === 'stream_end') { es.close(); esRef.current = null; return }
        setLogs(prev => [...prev, d])
        if (d.screenshot_url) setLatestScreenshot(`${API}${d.screenshot_url}?t=${Date.now()}`)
        switch (d.type) {
          case 'step': setStatusMsg(d.message || ''); break
          case 'page_start': setStatusMsg(`Starting ${d.page} page...`); setPreviewUrl(`http://localhost:3000/preview${d.page === 'landing' ? '' : '/' + d.page}`); break
          case 'generating': setStatusMsg(`Generating ${d.page} (iter ${d.iteration})...`); break
          case 'generating_progress': setStatusMsg(d.message || `Writing code... (${d.chars} chars)`); break
          case 'reviewing': setStatusMsg(`AI reviewing ${d.page}...`); break
          case 'review': break
          case 'page_approved': setStatusMsg(`${d.page} approved ✓ (score: ${d.score})`); break
          case 'waiting_feedback': setPhase('waiting_feedback'); setStatusMsg(`Score ${d.score} — waiting for feedback...`); setFeedbackCountdown(10); break
          case 'retrying': setPhase('running'); setStatusMsg(d.message || 'Continuing...'); break
          case 'done': setPhase('done'); setStatusMsg('All pages generated!'); if (user) fetchProjects(user.id); es.close(); esRef.current = null; break
          case 'error':
            setErrorMsg(d.message || 'Unknown error')
            if (!d.page) { setPhase('error'); if (user) fetchProjects(user.id); es.close(); esRef.current = null }
            break
        }
      } catch {}
    }
  }

  const submitFeedback = async () => {
    if (!activeProject || !feedbackText.trim()) return
    await fetch(`${API}/api/projects/${activeProject.id}/feedback`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ project_id: activeProject.id, feedback: feedbackText }),
    })
    setFeedbackText(''); setPhase('running'); setStatusMsg('Feedback sent!')
  }

  const handleDelete = async (pid: number) => {
    if (!confirm('Delete this project?')) return
    await fetch(`${API}/api/projects/${pid}`, { method: 'DELETE' })
    if (activeProject?.id === pid) { setActiveProject(null); setPhase('idle') }
    if (user) fetchProjects(user.id)
  }

  if (!user) return <div style={{ minHeight: '100vh', background: '#0a0a0f' }} />

  const s = {
    card: { background: 'rgba(17,24,39,0.6)', border: '1px solid rgba(255,255,255,0.08)', borderRadius: 16, padding: 24 } as React.CSSProperties,
    input: { width: '100%', background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 10, padding: '12px 14px', color: '#f9fafb', fontSize: 14, outline: 'none' } as React.CSSProperties,
    label: { display: 'block', marginBottom: 6, fontSize: 12, fontWeight: 600, color: '#9ca3af', textTransform: 'uppercase' as const, letterSpacing: '0.05em' } as React.CSSProperties,
    btn: (bg: string) => ({ padding: '12px 24px', borderRadius: 10, border: 'none', background: bg, color: '#fff', fontSize: 14, fontWeight: 600, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 8 }) as React.CSSProperties,
  }

  const getIcon = (type: string) => {
    if (type === 'done' || type === 'page_approved') return <CheckCircle size={14} color="#10b981" />
    if (type === 'error') return <XCircle size={14} color="#ef4444" />
    if (type === 'generating' || type === 'generating_progress') return <Clock size={14} color="#8b5cf6" />
    return <AlertCircle size={14} color="#6366f1" />
  }

  return (
    <div style={{ minHeight: '100vh', background: '#0a0a0f', color: '#f9fafb', fontFamily: 'Inter, system-ui, sans-serif' }}>
      {/* Top Bar */}
      <header style={{ borderBottom: '1px solid rgba(255,255,255,0.08)', background: 'rgba(10,10,15,0.9)', backdropFilter: 'blur(12px)', position: 'sticky', top: 0, zIndex: 50 }}>
        <div style={{ maxWidth: 1400, margin: '0 auto', padding: '0 24px', height: 64, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <div style={{ width: 36, height: 36, borderRadius: 10, background: 'linear-gradient(135deg, #6366f1, #8b5cf6)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <Bot size={20} color="#fff" />
            </div>
            <span style={{ fontSize: 18, fontWeight: 700 }}>NexaAI Dashboard</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
            <span style={{ fontSize: 13, color: '#9ca3af' }}>{user.email}</span>
            <button onClick={handleLogout} style={{ ...s.btn('rgba(255,255,255,0.05)'), padding: '8px 16px', fontSize: 13 }}>
              <LogOut size={14} /> Sign Out
            </button>
          </div>
        </div>
      </header>

      <div style={{ maxWidth: 1400, margin: '0 auto', padding: 24, display: 'grid', gridTemplateColumns: '380px 1fr', gap: 24, minHeight: 'calc(100vh - 64px)' }}>
        {/* LEFT SIDEBAR */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          {/* Create Form */}
          <div style={s.card}>
            <h2 style={{ fontSize: 16, fontWeight: 700, marginBottom: 20, display: 'flex', alignItems: 'center', gap: 8 }}>
              <Play size={16} color="#6366f1" /> New Project
            </h2>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              <div>
                <label style={s.label}>Project Name</label>
                <input style={s.input} placeholder="My Awesome Website" value={reqName} onChange={e => setReqName(e.target.value)} />
              </div>
              <div>
                <label style={s.label}>Website Requirements *</label>
                <textarea rows={4} style={{ ...s.input, resize: 'vertical' }} placeholder="Describe the website you want to generate..." value={requirement} onChange={e => setRequirement(e.target.value)} />
              </div>
              <div>
                <label style={s.label}>Reference URL (optional)</label>
                <input style={s.input} placeholder="https://example.com" value={referenceUrl} onChange={e => setReferenceUrl(e.target.value)} />
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                <div>
                  <label style={s.label}>Max Iterations</label>
                  <input type="number" min={1} max={5} style={s.input} value={maxIter} onChange={e => setMaxIter(+e.target.value)} />
                </div>
                <div>
                  <label style={s.label}>Quality Threshold</label>
                  <input type="number" min={30} max={100} style={s.input} value={threshold} onChange={e => setThreshold(+e.target.value)} />
                </div>
              </div>
              <button onClick={handleGenerate} disabled={phase === 'running' || !requirement.trim()} style={{ ...s.btn(phase === 'running' ? '#374151' : 'linear-gradient(135deg, #6366f1, #8b5cf6)'), justifyContent: 'center', cursor: phase === 'running' ? 'not-allowed' : 'pointer', boxShadow: phase === 'running' ? 'none' : '0 4px 15px rgba(99,102,241,0.3)' }}>
                <Play size={16} /> {phase === 'running' ? 'Generating...' : 'Start Agent'}
              </button>
              {phase === 'running' && (
                <button onClick={handleCancel} style={{ ...s.btn('#dc2626'), justifyContent: 'center' }}>
                  <Square size={16} /> Stop Generation
                </button>
              )}
            </div>
          </div>

          {/* Projects List */}
          <div style={{ ...s.card, flex: 1, overflow: 'auto' }}>
            <h2 style={{ fontSize: 16, fontWeight: 700, marginBottom: 16 }}>My Projects ({projects.length})</h2>
            {projects.length === 0 && <p style={{ fontSize: 13, color: '#6b7280' }}>No projects yet. Create one above!</p>}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {projects.map(p => (
                <div key={p.id} style={{ padding: 12, borderRadius: 10, background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <div style={{ fontSize: 14, fontWeight: 600 }}>{p.name}</div>
                    <div style={{ fontSize: 11, color: '#6b7280', marginTop: 2 }}>
                      {p.status} • {new Date(p.created_at).toLocaleDateString()}
                    </div>
                  </div>
                  <div style={{ display: 'flex', gap: 8 }}>
                    {p.status === 'completed' && (
                      <button onClick={() => window.location.href = `${API}/api/projects/${p.id}/download`} style={{ background: 'rgba(16,185,129,0.1)', border: '1px solid rgba(16,185,129,0.2)', borderRadius: 8, padding: '6px 10px', cursor: 'pointer', color: '#10b981', display: 'flex', alignItems: 'center', gap: 4, fontSize: 12 }}>
                        <Download size={12} /> Download
                      </button>
                    )}
                    <button onClick={() => handleDelete(p.id)} style={{ background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.2)', borderRadius: 8, padding: '6px 10px', cursor: 'pointer', color: '#ef4444', display: 'flex', alignItems: 'center' }}>
                      <Trash2 size={12} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* RIGHT MAIN AREA */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          {/* Status Bar */}
          {phase !== 'idle' && (
            <div style={{ ...s.card, padding: '16px 24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                {phase === 'running' && <div style={{ width: 8, height: 8, borderRadius: 4, background: '#6366f1', animation: 'pulse 1.5s infinite' }} />}
                {phase === 'done' && <CheckCircle size={16} color="#10b981" />}
                {phase === 'error' && <XCircle size={16} color="#ef4444" />}
                <span style={{ fontSize: 14, fontWeight: 500 }}>{statusMsg}</span>
              </div>
              <span style={{ fontSize: 12, color: '#6b7280', textTransform: 'uppercase' }}>{phase}</span>
            </div>
          )}

          {/* Error */}
          {errorMsg && (
            <div style={{ ...s.card, padding: '12px 20px', borderColor: 'rgba(239,68,68,0.3)', background: 'rgba(239,68,68,0.05)', color: '#fca5a5', fontSize: 14 }}>
              ⚠️ {errorMsg}
            </div>
          )}

          {/* Feedback Bar */}
          {phase === 'waiting_feedback' && (
            <div style={{ ...s.card, borderColor: 'rgba(139,92,246,0.3)', background: 'rgba(139,92,246,0.05)' }}>
              <div style={{ display: 'flex', gap: 12, alignItems: 'center', marginBottom: 12 }}>
                <span style={{ fontSize: 14, fontWeight: 600 }}>💬 Provide Feedback</span>
                <span style={{ fontSize: 12, color: '#8b5cf6', background: 'rgba(139,92,246,0.15)', padding: '2px 8px', borderRadius: 999 }}>
                  {feedbackCountdown}s left
                </span>
              </div>
              <div style={{ display: 'flex', gap: 8 }}>
                <input style={{ ...s.input, flex: 1 }} placeholder="Tell the AI what to improve..." value={feedbackText} onChange={e => setFeedbackText(e.target.value)} onKeyDown={e => e.key === 'Enter' && submitFeedback()} />
                <button onClick={submitFeedback} style={s.btn('linear-gradient(135deg, #6366f1, #8b5cf6)')}>
                  <Send size={14} /> Send
                </button>
              </div>
            </div>
          )}

          {/* Live Preview + Activity - side by side */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20, flex: 1 }}>
            {/* Live Preview */}
            <div style={{ ...s.card, display: 'flex', flexDirection: 'column' }}>
              <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12, display: 'flex', alignItems: 'center', gap: 8 }}>
                <Eye size={14} color="#06b6d4" /> Live Preview
              </h3>
              <div style={{ flex: 1, borderRadius: 12, overflow: 'hidden', background: '#000', border: '1px solid rgba(255,255,255,0.06)', minHeight: 400 }}>
                {previewUrl ? (
                  <iframe src={previewUrl} style={{ width: '100%', height: '100%', border: 'none', minHeight: 400 }} />
                ) : latestScreenshot ? (
                  <img src={latestScreenshot} alt="Screenshot" style={{ width: '100%', height: '100%', objectFit: 'contain' }} />
                ) : (
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', minHeight: 400, color: '#4b5563', fontSize: 14 }}>
                    Preview will appear here when generating...
                  </div>
                )}
              </div>
            </div>

            {/* Agent Activity Log */}
            <div style={{ ...s.card, display: 'flex', flexDirection: 'column' }}>
              <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12, display: 'flex', alignItems: 'center', gap: 8 }}>
                <Bot size={14} color="#8b5cf6" /> Agent Activity
              </h3>
              <div ref={logRef} style={{ flex: 1, overflowY: 'auto', borderRadius: 12, background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(255,255,255,0.06)', padding: 16, minHeight: 400, maxHeight: 500 }}>
                {logs.length === 0 && (
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', minHeight: 200, color: '#4b5563', fontSize: 14 }}>
                    Agent logs will stream here in real-time...
                  </div>
                )}
                {logs.map((log, i) => (
                  <div key={i} style={{ display: 'flex', alignItems: 'flex-start', gap: 8, padding: '6px 0', borderBottom: '1px solid rgba(255,255,255,0.03)', fontSize: 13 }}>
                    {getIcon(log.type)}
                    <div style={{ flex: 1 }}>
                      <span style={{ color: '#9ca3af' }}>
                        {log.timestamp ? new Date(log.timestamp).toLocaleTimeString() : ''}
                      </span>
                      <span style={{ marginLeft: 8, color: log.type === 'error' ? '#fca5a5' : log.type === 'page_approved' ? '#6ee7b7' : '#e5e7eb' }}>
                        {log.message || log.type}
                      </span>
                      {log.page && <span style={{ marginLeft: 8, color: '#6366f1', fontSize: 11 }}>[{log.page}]</span>}
                      {log.score !== undefined && <span style={{ marginLeft: 8, color: '#f59e0b', fontSize: 11 }}>Score: {log.score}</span>}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Idle state welcome */}
          {phase === 'idle' && logs.length === 0 && (
            <div style={{ ...s.card, textAlign: 'center', padding: 48 }}>
              <Bot size={48} color="#6366f1" style={{ margin: '0 auto 16px' }} />
              <h2 style={{ fontSize: 20, fontWeight: 700, marginBottom: 8 }}>Welcome to NexaAI Dashboard</h2>
              <p style={{ fontSize: 14, color: '#9ca3af', maxWidth: 500, margin: '0 auto' }}>
                Create a new project on the left panel to start generating your AI-powered website. 
                Fill in your requirements and watch the agent work in real-time!
              </p>
            </div>
          )}
        </div>
      </div>

      <style jsx global>{`
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.4; }
        }
      `}</style>
    </div>
  )
}
