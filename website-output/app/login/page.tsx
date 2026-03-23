'use client'
import { useState } from 'react'
import { Bot } from 'lucide-react'

export default function LoginPage() {
  const [isLogin, setIsLogin] = useState(true)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    const endpoint = isLogin ? '/api/login' : '/api/signup'
    
    try {
      const res = await fetch(`http://localhost:8000${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password })
      })
      const data = await res.json()
      
      if (!res.ok) {
        throw new Error(data.detail || 'An error occurred')
      }
      
      localStorage.setItem('nexa_user', JSON.stringify(data))
      window.location.href = '/dashboard'
    } catch (err: any) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{
      minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center',
      background: 'linear-gradient(135deg, #0a0a0f 0%, #0f0f1a 100%)', color: '#f9fafb',
      fontFamily: 'Inter, system-ui, sans-serif'
    }}>
      <div style={{
        background: 'rgba(17,24,39,0.8)', border: '1px solid rgba(99,102,241,0.2)',
        borderRadius: 20, padding: '48px 40px', width: '100%', maxWidth: 440,
        boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.5)',
        backdropFilter: 'blur(12px)'
      }}>
        <div style={{ textAlign: 'center', marginBottom: 32 }}>
          <div style={{
            width: 56, height: 56, borderRadius: 16, margin: '0 auto 16px',
            background: 'linear-gradient(135deg, #6366f1, #8b5cf6)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            boxShadow: '0 8px 30px rgba(99,102,241,0.3)'
          }}>
            <Bot size={28} color="#fff" />
          </div>
          <h1 style={{ fontSize: 28, fontWeight: 800, margin: 0 }}>NexaAI</h1>
          <p style={{ color: '#9ca3af', marginTop: 8, fontSize: 14 }}>
            {isLogin ? 'Sign in to your account' : 'Create a new account'}
          </p>
        </div>

        {error && (
          <div style={{
            background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.3)',
            borderRadius: 10, padding: 12, marginBottom: 20, color: '#fca5a5', fontSize: 14, textAlign: 'center'
          }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div style={{ marginBottom: 20 }}>
            <label style={{ display: 'block', marginBottom: 8, fontSize: 13, fontWeight: 600, color: '#d1d5db' }}>Email Address</label>
            <input 
              type="email" required value={email} onChange={e => setEmail(e.target.value)}
              placeholder="you@example.com"
              style={{
                width: '100%', background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(99,102,241,0.2)',
                borderRadius: 10, padding: '14px 16px', color: '#f9fafb', fontSize: 15, outline: 'none'
              }}
            />
          </div>
          <div style={{ marginBottom: 28 }}>
            <label style={{ display: 'block', marginBottom: 8, fontSize: 13, fontWeight: 600, color: '#d1d5db' }}>Password</label>
            <input 
              type="password" required value={password} onChange={e => setPassword(e.target.value)}
              placeholder="••••••••"
              style={{
                width: '100%', background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(99,102,241,0.2)',
                borderRadius: 10, padding: '14px 16px', color: '#f9fafb', fontSize: 15, outline: 'none'
              }}
            />
          </div>
          <button type="submit" disabled={loading} style={{
            width: '100%', padding: 16, borderRadius: 12, border: 'none',
            background: loading ? '#4b5563' : 'linear-gradient(135deg, #6366f1, #8b5cf6)', color: '#fff',
            fontSize: 16, fontWeight: 600, cursor: loading ? 'not-allowed' : 'pointer',
            boxShadow: '0 4px 15px rgba(99,102,241,0.3)'
          }}>
            {loading ? 'Please wait...' : (isLogin ? 'Sign In' : 'Sign Up')}
          </button>
        </form>

        <p style={{ textAlign: 'center', marginTop: 24, fontSize: 14, color: '#9ca3af' }}>
          {isLogin ? "Don't have an account? " : "Already have an account? "}
          <button 
            type="button" 
            onClick={() => { setIsLogin(!isLogin); setError('') }}
            style={{ background: 'none', border: 'none', color: '#8b5cf6', fontWeight: 600, padding: 0, cursor: 'pointer', fontSize: 14 }}
          >
            {isLogin ? 'Sign Up' : 'Sign In'}
          </button>
        </p>
      </div>
    </div>
  )
}
