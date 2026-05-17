import { useEffect, useState } from 'react'
import { api } from '../../api/client'

export default function CustomerAnalytics() {
  const [spending, setSpending] = useState<{
    by_category: Record<string, number>
    total_spent: number
    change_percent: number
    insights: string[]
  } | null>(null)

  useEffect(() => {
    api<typeof spending>('/api/customer/analytics/spending?days=30').then(setSpending)
  }, [])

  const cats = spending?.by_category ?? {}
  const max = Math.max(...Object.values(cats), 1)

  return (
    <>
      <h2>Smart Transaction Analyzer</h2>
      <p style={{ color: 'var(--muted)', marginBottom: '1rem' }}>Expense tracking · Subscriptions · Budget insights</p>
      <div className="grid grid-3">
        <div className="card">
          <div className="stat-label">Total spent (30d)</div>
          <div className="stat-value">₹{(spending?.total_spent ?? 0).toLocaleString()}</div>
        </div>
        <div className="card">
          <div className="stat-label">vs last period</div>
          <div className="stat-value" style={{ color: (spending?.change_percent ?? 0) > 0 ? 'var(--danger)' : 'var(--success)' }}>
            {(spending?.change_percent ?? 0) > 0 ? '+' : ''}{spending?.change_percent ?? 0}%
          </div>
        </div>
        <div className="card">
          <div className="stat-label">Budget suggestion</div>
          <div className="stat-value">₹{(spending as { budget_suggestion?: number })?.budget_suggestion?.toLocaleString() ?? '—'}</div>
        </div>
      </div>
      <div className="card" style={{ marginTop: '1rem' }}>
        <h3>Spending by category</h3>
        <div className="chart-bar">
          {Object.entries(cats).map(([cat, amt]) => (
            <div key={cat} style={{ flex: 1, textAlign: 'center' }}>
              <span style={{ height: `${(amt / max) * 100}%`, display: 'block' }} title={`₹${amt}`} />
              <small style={{ color: 'var(--muted)' }}>{cat}</small>
            </div>
          ))}
        </div>
      </div>
      {spending?.insights?.length ? (
        <div className="card" style={{ marginTop: '1rem' }}>
          <h3>AI insights</h3>
          <ul style={{ marginTop: '0.5rem', paddingLeft: '1.25rem' }}>
            {spending.insights.map((i, idx) => (
              <li key={idx} style={{ marginBottom: '0.35rem' }}>{i}</li>
            ))}
          </ul>
        </div>
      ) : null}
    </>
  )
}
