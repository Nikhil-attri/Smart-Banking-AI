import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

const links = [
  { to: '/employee', end: true, label: 'Dashboard' },
  { to: '/employee/complaints', label: 'Complaints & Tickets' },
  { to: '/employee/fraud', label: 'Fraud Monitor' },
  { to: '/employee/workflow', label: 'Workflow' },
]

export default function EmployeeLayout() {
  const { user, logout } = useAuth()
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <h1>Employee AI Hub</h1>
        <p style={{ fontSize: '0.8rem', color: 'var(--muted)', marginBottom: '1rem' }}>{user?.full_name}</p>
        {links.map((l) => (
          <NavLink key={l.to} to={l.to} end={l.end} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            {l.label}
          </NavLink>
        ))}
        <button type="button" className="btn btn-ghost" style={{ marginTop: 'auto' }} onClick={logout}>Logout</button>
      </aside>
      <main className="main"><Outlet /></main>
    </div>
  )
}
