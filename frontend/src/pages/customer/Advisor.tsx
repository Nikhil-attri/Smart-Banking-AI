import { useEffect, useState } from 'react'
import { api } from '../../api/client'

export default function CustomerAdvisor() {
  const [advisory, setAdvisory] = useState<Record<string, unknown> | null>(null)
  const [emi, setEmi] = useState({ principal: 500000, rate: 8.5, tenure: 240 })
  const [emiResult, setEmiResult] = useState<Record<string, number> | null>(null)
  const [verify, setVerify] = useState<Record<string, unknown> | null>(null)

  useEffect(() => {
    api('/api/advanced/advisor/full').then(setAdvisory)
  }, [])

  const calcEmi = async () => {
    setEmiResult(await api('/api/advanced/advisor/emi', {
      method: 'POST',
      body: JSON.stringify({ principal: emi.principal, annual_rate: emi.rate, tenure_months: emi.tenure }),
    }))
  }

  const verifyBlockchain = async () => {
    setVerify(await api('/api/advanced/blockchain/verify/transaction/1', { method: 'POST' }))
  }

  const tips = (advisory?.tips as string[]) ?? []
  const tax = advisory?.tax as Record<string, number> | undefined
  const loan = advisory?.loan_eligibility as Record<string, unknown> | undefined

  return (
    <>
      <h2>Financial Advisor AI</h2>
      <p style={{ color: 'var(--muted)', marginBottom: '1rem' }}>EMI · Tax · Goals · Loan eligibility · Blockchain verify</p>
      <div className="grid grid-2">
        <div className="card">
          <h3>Personalized insights</h3>
          <p>Savings rate: {String(advisory?.savings_rate_percent ?? '—')}%</p>
          <ul style={{ marginTop: '0.75rem', paddingLeft: '1.25rem' }}>
            {tips.map((t) => <li key={t}>{t}</li>)}
          </ul>
          {tax && <p style={{ marginTop: '0.75rem' }}>Est. tax: ₹{tax.estimated_tax?.toLocaleString()} ({tax.regime})</p>}
          {loan && <p>Max loan: ₹{Number(loan.max_loan).toLocaleString()}</p>}
        </div>
        <div className="card">
          <h3>EMI calculator</h3>
          <label>Principal</label>
          <input type="number" value={emi.principal} onChange={(e) => setEmi({ ...emi, principal: +e.target.value })} />
          <label>Rate %</label>
          <input type="number" value={emi.rate} onChange={(e) => setEmi({ ...emi, rate: +e.target.value })} />
          <label>Tenure (months)</label>
          <input type="number" value={emi.tenure} onChange={(e) => setEmi({ ...emi, tenure: +e.target.value })} />
          <button type="button" className="btn btn-primary" onClick={calcEmi}>Calculate</button>
          {emiResult && <p style={{ marginTop: '0.75rem' }}>EMI: ₹{emiResult.emi?.toLocaleString()} / month</p>}
          <button type="button" className="btn btn-ghost" style={{ marginTop: '1rem' }} onClick={verifyBlockchain}>Verify on blockchain</button>
          {verify && <p style={{ fontSize: '0.8rem', marginTop: '0.5rem' }}>Hash: {String(verify.hash).slice(0, 24)}…</p>}
        </div>
      </div>
    </>
  )
}
