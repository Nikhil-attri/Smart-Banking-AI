import { useEffect, useState } from 'react'
import { api } from '../../api/client'
import { useEmployeeAlerts } from '../../hooks/useWebSocket'

export default function EmployeeDashboard() {
  const [data, setData] = useState<{
    summary: Record<string, number>
    ai_summary: string
  } | null>(null)

  useEffect(() => {
    api('/api/employee/dashboard').then(setData)
  }, [])

  const s = data?.summary ?? {}
  const { lastAlert, connected } = useEmployeeAlerts(true)

  return (
    <>
      <h2>Employee AI Dashboard {connected ? <span className="badge badge-success">Live</span> : null}</h2>
      <p style={{ color: 'var(--muted)', marginBottom: '1.5rem' }}>{data?.ai_summary}</p>
      {lastAlert && <p className="card" style={{ marginBottom: '1rem', fontSize: '0.85rem' }}>Alert: {JSON.stringify(lastAlert)}</p>}
      <div className="grid grid-3">
        <div className="card"><div className="stat-label">Open complaints</div><div className="stat-value">{s.open_complaints ?? 0}</div></div>
        <div className="card"><div className="stat-label">Open tickets</div><div className="stat-value">{s.open_tickets ?? 0}</div></div>
        <div className="card"><div className="stat-label">Flagged txns</div><div className="stat-value">{s.flagged_transactions ?? 0}</div></div>
        <div className="card"><div className="stat-label">Security alerts</div><div className="stat-value">{s.security_alerts ?? 0}</div></div>
      </div>
    </>
  )
}
