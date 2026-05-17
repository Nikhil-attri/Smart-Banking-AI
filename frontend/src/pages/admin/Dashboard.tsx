import { useEffect, useState } from 'react'
import { api } from '../../api/client'

export default function AdminDashboard() {
  const [analytics, setAnalytics] = useState<Record<string, unknown> | null>(null)
  const [health, setHealth] = useState<Record<string, unknown> | null>(null)

  useEffect(() => {
    api('/api/admin/analytics').then(setAnalytics)
    api('/api/admin/system/health').then(setHealth)
  }, [])

  const users = analytics?.users as Record<string, number> | undefined

  return (
    <>
      <h2>Admin Analytics</h2>
      <div className="grid grid-3">
        <div className="card"><div className="stat-label">Customers</div><div className="stat-value">{users?.customers ?? 0}</div></div>
        <div className="card"><div className="stat-label">Employees</div><div className="stat-value">{users?.employees ?? 0}</div></div>
        <div className="card"><div className="stat-label">API traffic (24h)</div><div className="stat-value">{String(analytics?.api_traffic_24h ?? 0)}</div></div>
        <div className="card"><div className="stat-label">System</div><div className="stat-value">{String(health?.api ?? '—')}</div></div>
      </div>
    </>
  )
}
