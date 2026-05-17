import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

const links = [
  { to: '/admin', end: true, label: 'Overview' },
  { to: '/admin/users', label: 'User Management' },
  { to: '/admin/system', label: 'System & AI' },
  { to: '/admin/chatbot-ml', label: 'Chatbot ML' },
]

export default function AdminLayout() {
  const { logout } = useAuth()
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <h1>Admin Console</h1>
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
