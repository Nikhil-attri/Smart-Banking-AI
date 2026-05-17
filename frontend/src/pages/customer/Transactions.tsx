import { useEffect, useState } from 'react'
import { api } from '../../api/client'

interface Txn {
  id: number
  amount: number
  type: string
  category: string | null
  merchant: string | null
  fraud_score: number | null
  is_flagged: boolean
  created_at: string
}

export default function CustomerTransactions() {
  const [txns, setTxns] = useState<Txn[]>([])

  useEffect(() => {
    api<Txn[]>('/api/customer/transactions?limit=30').then(setTxns)
  }, [])

  return (
    <>
      <h2>Transactions</h2>
      <p style={{ color: 'var(--muted)', marginBottom: '1rem' }}>AI categorization and fraud scoring on each transaction</p>
      <div className="card">
        <table>
          <thead>
            <tr>
              <th>Date</th>
              <th>Merchant</th>
              <th>Category</th>
              <th>Amount</th>
              <th>Fraud</th>
            </tr>
          </thead>
          <tbody>
            {txns.map((t) => (
              <tr key={t.id}>
                <td>{new Date(t.created_at).toLocaleDateString()}</td>
                <td>{t.merchant || '—'}</td>
                <td>{t.category || '—'}</td>
                <td style={{ color: t.type === 'credit' ? 'var(--success)' : 'var(--text)' }}>
                  {t.type === 'credit' ? '+' : '-'}₹{t.amount.toLocaleString()}
                </td>
                <td>
                  {t.is_flagged ? (
                    <span className="badge badge-danger">Flagged {t.fraud_score?.toFixed(2)}</span>
                  ) : (
                    <span className="badge badge-success">OK</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
