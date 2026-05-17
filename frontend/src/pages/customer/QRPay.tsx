import { useEffect, useState } from 'react'
import { api } from '../../api/client'

export default function CustomerQRPay() {
  const [accounts, setAccounts] = useState<{ id: number; balance: number }[]>([])
  const [accountId, setAccountId] = useState(0)
  const [vpa, setVpa] = useState('merchant@upi')
  const [name, setName] = useState('Demo Store')
  const [amount, setAmount] = useState('500')
  const [result, setResult] = useState<string | null>(null)
  const [history, setHistory] = useState<{ reference: string; amount: number; merchant: string }[]>([])

  useEffect(() => {
    api<{ id: number; balance: number }[]>('/api/customer/accounts').then((a) => {
      setAccounts(a)
      if (a[0]) setAccountId(a[0].id)
    })
    api<typeof history>('/api/mobile/qr/history').then(setHistory).catch(() => {})
  }, [])

  const pay = async () => {
    setResult(null)
    try {
      const res = await api<{ reference: string; new_balance: number }>('/api/mobile/qr/pay', {
        method: 'POST',
        body: JSON.stringify({
          account_id: accountId,
          merchant_vpa: vpa,
          merchant_name: name,
          amount: parseFloat(amount),
        }),
      })
      setResult(`Paid! Ref ${res.reference}. Balance ₹${res.new_balance.toLocaleString()}`)
      const h = await api<typeof history>('/api/mobile/qr/history')
      setHistory(h)
    } catch (e) {
      setResult(e instanceof Error ? e.message : 'Payment failed')
    }
  }

  return (
    <>
      <h2>QR Payment</h2>
      <p style={{ color: 'var(--muted)', marginBottom: '1rem' }}>UPI QR scan · Fraud-checked · Instant receipt</p>
      <div className="grid grid-2">
        <div className="card">
          <div style={{ width: 160, height: 160, background: 'var(--surface2)', margin: '0 auto 1rem', display: 'flex', alignItems: 'center', justifyContent: 'center', borderRadius: 8 }}>
            <span style={{ fontSize: '0.75rem', color: 'var(--muted)', textAlign: 'center' }}>QR CODE<br />{vpa}</span>
          </div>
          <label>Merchant VPA</label>
          <input value={vpa} onChange={(e) => setVpa(e.target.value)} />
          <label>Merchant name</label>
          <input value={name} onChange={(e) => setName(e.target.value)} />
          <label>Amount (₹)</label>
          <input value={amount} onChange={(e) => setAmount(e.target.value)} type="number" />
          <label>Account</label>
          <select value={accountId} onChange={(e) => setAccountId(Number(e.target.value))}>
            {accounts.map((a) => (
              <option key={a.id} value={a.id}>Balance ₹{a.balance.toLocaleString()}</option>
            ))}
          </select>
          <button type="button" className="btn btn-primary" style={{ width: '100%', marginTop: '0.5rem' }} onClick={pay}>Pay now</button>
          {result && <p style={{ marginTop: '1rem', color: result.startsWith('Paid') ? 'var(--success)' : 'var(--danger)' }}>{result}</p>}
        </div>
        <div className="card">
          <h3>Recent QR payments</h3>
          {history.length === 0 ? <p style={{ color: 'var(--muted)', marginTop: '0.5rem' }}>No payments yet</p> : history.map((h) => (
            <p key={h.reference} style={{ marginTop: '0.5rem', fontSize: '0.9rem' }}>₹{h.amount} — {h.merchant} ({h.reference})</p>
          ))}
        </div>
      </div>
    </>
  )
}
