import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api/client'

export default function CustomerDashboard() {
  const [accounts, setAccounts] = useState<{ balance: number; account_number: string }[]>([])
  const [health, setHealth] = useState<{ score: number; grade: string } | null>(null)

  useEffect(() => {
    api<{ balance: number; account_number: string }[]>('/api/customer/accounts').then(setAccounts)
    api<{ health: { score: number; grade: string } }>('/api/customer/analytics/health').then((r) => setHealth(r.health))
  }, [])

  const balance = accounts[0]?.balance ?? 0

  return (
    <>
      <h2>Welcome back</h2>
      <p style={{ color: 'var(--muted)', marginBottom: '1.5rem' }}>Your AI-powered banking dashboard</p>
      <div className="grid grid-3">
        <div className="card">
          <div className="stat-label">Available Balance</div>
          <div className="stat-value">₹{balance.toLocaleString('en-IN')}</div>
        </div>
        <div className="card">
          <div className="stat-label">Financial Health</div>
          <div className="stat-value">{health?.score ?? '—'} <span style={{ fontSize: '1rem' }}>({health?.grade})</span></div>
        </div>
        <div className="card">
          <div className="stat-label">AI Assistant</div>
          <Link to="/customer/chat" className="btn btn-primary" style={{ marginTop: '0.5rem' }}>Open Chatbot</Link>
        </div>
      </div>
      <div className="grid grid-2" style={{ marginTop: '1rem' }}>
        <div className="card">
          <h3>Quick Actions</h3>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem', marginTop: '0.75rem' }}>
            <Link to="/customer/transactions" className="btn btn-ghost">Transactions</Link>
            <Link to="/customer/analytics" className="btn btn-ghost">Spending Insights</Link>
            <Link to="/customer/complaints" className="btn btn-ghost">File Complaint</Link>
            <Link to="/customer/voice" className="btn btn-ghost">Voice Banking</Link>
            <Link to="/customer/qr" className="btn btn-ghost">QR Pay</Link>
            <Link to="/customer/advisor" className="btn btn-ghost">Advisor AI</Link>
            <Link to="/customer/security" className="btn btn-ghost">Security</Link>
          </div>
        </div>
        <div className="card">
          <h3>Security</h3>
          <p style={{ color: 'var(--muted)', fontSize: '0.9rem', marginTop: '0.5rem' }}>
            Fraud detection (Random Forest + Isolation Forest) monitors every transaction in real time.
          </p>
          <span className="badge badge-success" style={{ marginTop: '0.75rem' }}>Protected</span>
        </div>
      </div>
    </>
  )
}
