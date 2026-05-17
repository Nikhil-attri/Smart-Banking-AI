import { useState } from 'react'
import { api } from '../../api/client'

export default function CustomerSecurity() {
  const [sms, setSms] = useState('URGENT: Your SBI account blocked. Verify at http://fake-bank.xyz/login')
  const [url, setUrl] = useState('http://fake-bank-verify.xyz/login')
  const [smsResult, setSmsResult] = useState<Record<string, unknown> | null>(null)
  const [urlResult, setUrlResult] = useState<Record<string, unknown> | null>(null)

  const checkSms = async () => {
    setSmsResult(await api('/api/security/check-sms', { method: 'POST', body: JSON.stringify({ text: sms }) }))
  }
  const checkUrl = async () => {
    setUrlResult(await api('/api/security/check-url', { method: 'POST', body: JSON.stringify({ url }) }))
  }

  return (
    <>
      <h2>Security Center</h2>
      <p style={{ color: 'var(--muted)', marginBottom: '1rem' }}>Scam SMS · Phishing links · Threat intelligence</p>
      <div className="grid grid-2">
        <div className="card">
          <h3>Scam SMS detector</h3>
          <textarea value={sms} onChange={(e) => setSms(e.target.value)} rows={4} />
          <button type="button" className="btn btn-primary" onClick={checkSms}>Analyze SMS</button>
          {smsResult && (
            <div style={{ marginTop: '1rem' }}>
              <span className={`badge ${smsResult.is_scam ? 'badge-danger' : 'badge-success'}`}>
                {String(smsResult.action)} — score {String(smsResult.risk_score)}
              </span>
              <p style={{ fontSize: '0.85rem', marginTop: '0.5rem' }}>Flags: {(smsResult.flags as string[])?.join(', ')}</p>
            </div>
          )}
        </div>
        <div className="card">
          <h3>Phishing URL checker</h3>
          <input value={url} onChange={(e) => setUrl(e.target.value)} />
          <button type="button" className="btn btn-primary" style={{ marginTop: '0.5rem' }} onClick={checkUrl}>Check URL</button>
          {urlResult && (
            <div style={{ marginTop: '1rem' }}>
              <span className={`badge ${urlResult.is_phishing ? 'badge-danger' : 'badge-success'}`}>
                {String(urlResult.action)} — score {String(urlResult.risk_score)}
              </span>
            </div>
          )}
        </div>
      </div>
    </>
  )
}
