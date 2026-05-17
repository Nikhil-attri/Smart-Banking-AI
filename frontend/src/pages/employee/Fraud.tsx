import { useEffect, useState } from 'react'
import { api } from '../../api/client'

export default function EmployeeFraud() {
  const [data, setData] = useState<{
    flagged_transactions: { id: number; amount: number; score: number; merchant: string }[]
    avg_fraud_score: number
    heatmap: Record<string, number>
  } | null>(null)

  useEffect(() => {
    api('/api/employee/fraud/monitor').then(setData)
  }, [])

  return (
    <>
      <h2>Fraud & Security Monitoring</h2>
      <p style={{ color: 'var(--muted)', marginBottom: '1rem' }}>Random Forest + Isolation Forest · Real-time risk</p>
      <div className="grid grid-2">
        <div className="card">
          <div className="stat-label">Avg fraud score</div>
          <div className="stat-value">{data?.avg_fraud_score ?? 0}</div>
        </div>
        <div className="card">
          <h3>Risk heatmap</h3>
          {data && Object.entries(data.heatmap).map(([k, v]) => (
            <p key={k}>{k}: {v} alerts</p>
          ))}
        </div>
      </div>
      <div className="card" style={{ marginTop: '1rem' }}>
        <h3>Flagged transactions</h3>
        <table>
          <thead><tr><th>ID</th><th>Merchant</th><th>Amount</th><th>Score</th></tr></thead>
          <tbody>
            {(data?.flagged_transactions ?? []).map((t) => (
              <tr key={t.id}>
                <td>{t.id}</td>
                <td>{t.merchant}</td>
                <td>₹{t.amount}</td>
                <td><span className="badge badge-danger">{t.score?.toFixed(2)}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
