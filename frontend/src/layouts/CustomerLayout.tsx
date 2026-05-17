import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

const links = [
  { to: '/customer', end: true, label: 'Dashboard' },
  { to: '/customer/chat', label: 'AI Chatbot' },
  { to: '/customer/transactions', label: 'Transactions' },
  { to: '/customer/analytics', label: 'Analytics' },
  { to: '/customer/complaints', label: 'Complaints' },
  { to: '/customer/forms', label: 'Form Guide' },
  { to: '/customer/voice', label: 'Voice Banking' },
  { to: '/customer/qr', label: 'QR Pay' },
  { to: '/customer/security', label: 'Security' },
  { to: '/customer/advisor', label: 'Advisor AI' },
  { to: '/customer/notifications', label: 'Notifications' },
]

export default function CustomerLayout() {
  const { user, logout } = useAuth()

  const setA11y = (mode: string) => {
    document.body.className = mode === 'large' ? 'accessibility-large' : mode === 'contrast' ? 'accessibility-contrast' : ''
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <h1>SmartBank AI</h1>
        <p style={{ fontSize: '0.8rem', color: 'var(--muted)', marginBottom: '1rem' }}>{user?.full_name}</p>
        {links.map((l) => (
          <NavLink key={l.to} to={l.to} end={l.end} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            {l.label}
          </NavLink>
        ))}
        <div style={{ marginTop: 'auto', paddingTop: '2rem' }}>
          <p style={{ fontSize: '0.75rem', color: 'var(--muted)', marginBottom: '0.5rem' }}>Accessibility</p>
          <button type="button" className="btn btn-ghost" style={{ width: '100%', marginBottom: '0.5rem' }} onClick={() => setA11y('large')}>Large font</button>
          <button type="button" className="btn btn-ghost" style={{ width: '100%', marginBottom: '0.5rem' }} onClick={() => setA11y('contrast')}>High contrast</button>
          <button type="button" className="btn btn-ghost" style={{ width: '100%' }} onClick={logout}>Logout</button>
        </div>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  )
}
