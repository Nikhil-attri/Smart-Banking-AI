import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { authApi, User } from '../api/client'
import { useAuth } from '../context/AuthContext'

const DEMOS = [
  { email: 'customer@bank.demo', password: 'demo123', role: 'customer', label: 'Customer' },
  { email: 'employee@bank.demo', password: 'demo123', role: 'employee', label: 'Employee' },
  { email: 'admin@bank.demo', password: 'demo123', role: 'admin', label: 'Admin' },
]

export default function LoginPage() {
  const [email, setEmail] = useState('customer@bank.demo')
  const [password, setPassword] = useState('demo123')
  const [otp, setOtp] = useState('')
  const [needsOtp, setNeedsOtp] = useState(false)
  const [demoOtp, setDemoOtp] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { login } = useAuth()
  const navigate = useNavigate()

  const finishLogin = (token: string, user: User) => {
    login(token, user)
    navigate(user.role === 'customer' ? '/customer' : user.role === 'employee' ? '/employee' : '/admin')
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      if (needsOtp) {
        const res = await authApi.verifyOtp(email, otp)
        finishLogin(res.access_token, res.user)
      } else {
        const res = await authApi.login(email, password)
        if (res.requires_otp) {
          const otpRes = await authApi.sendOtp(email)
          setDemoOtp(otpRes.demo_otp || '')
          setNeedsOtp(true)
        } else {
          finishLogin(res.access_token, res.user)
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="login-page">
      <div className="card login-card">
        <h1 style={{ marginBottom: '0.25rem' }}>AI Banking Ecosystem</h1>
        <p style={{ color: 'var(--muted)', marginBottom: '1.5rem' }}>
          Customer · Employee · Admin · Fraud AI · Voice · Multilingual
        </p>
        <div className="portal-tabs">
          {DEMOS.map((d) => (
            <button
              key={d.role}
              type="button"
              className={`portal-tab ${email === d.email ? 'active' : ''}`}
              onClick={() => { setEmail(d.email); setPassword(d.password); setNeedsOtp(false) }}
            >
              {d.label}
            </button>
          ))}
        </div>
        <form onSubmit={handleSubmit}>
          <label>Email</label>
          <input value={email} onChange={(e) => setEmail(e.target.value)} type="email" required />
          {!needsOtp && (
            <>
              <label>Password</label>
              <input value={password} onChange={(e) => setPassword(e.target.value)} type="password" required />
            </>
          )}
          {needsOtp && (
            <>
              <label>OTP {demoOtp && `(demo: ${demoOtp})`}</label>
              <input value={otp} onChange={(e) => setOtp(e.target.value)} placeholder="6-digit OTP" required />
            </>
          )}
          {error && <p style={{ color: 'var(--danger)', marginBottom: '1rem' }}>{error}</p>}
          <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={loading}>
            {loading ? 'Signing in...' : needsOtp ? 'Verify OTP' : 'Sign in'}
          </button>
        </form>
        <p style={{ marginTop: '1rem', fontSize: '0.8rem', color: 'var(--muted)' }}>
          Biometric · Face · Voice · Device recognition supported via API
        </p>
      </div>
    </div>
  )
}
