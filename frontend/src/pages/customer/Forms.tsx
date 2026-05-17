import { useState } from 'react'
import { api } from '../../api/client'

const FORMS = ['account_opening', 'loan_application']
const FIELDS: Record<string, string[]> = {
  account_opening: ['full_name', 'pan', 'aadhaar', 'signature'],
  loan_application: ['income', 'employment', 'loan_amount'],
}

export default function CustomerForms() {
  const [formType, setFormType] = useState('account_opening')
  const [field, setField] = useState('')
  const [guidance, setGuidance] = useState('')

  const loadField = async (f: string) => {
    setField(f)
    const res = await api<{ explanation: string }>('/api/customer/forms/guidance', {
      method: 'POST',
      body: JSON.stringify({ form_type: formType, field_name: f, language: 'en' }),
    })
    setGuidance(typeof res.explanation === 'string' ? res.explanation : JSON.stringify(res.explanation))
  }

  return (
    <>
      <h2>Smart Form Guidance</h2>
      <p style={{ color: 'var(--muted)', marginBottom: '1rem' }}>Camera scan · Field help · Voice · Multilingual</p>
      <div className="grid grid-2">
        <div className="card">
          <label>Form type</label>
          <select value={formType} onChange={(e) => setFormType(e.target.value)}>
            {FORMS.map((f) => (
              <option key={f} value={f}>{f.replace('_', ' ')}</option>
            ))}
          </select>
          <p style={{ marginTop: '1rem', color: 'var(--muted)', fontSize: '0.9rem' }}>
            Point your camera at the form — fields will be highlighted (CV module in production).
          </p>
          <div style={{ marginTop: '1rem' }}>
            {(FIELDS[formType] || []).map((f) => (
              <button key={f} type="button" className={`btn btn-ghost ${field === f ? 'active' : ''}`} style={{ marginRight: '0.5rem', marginBottom: '0.5rem' }} onClick={() => loadField(f)}>
                {f}
              </button>
            ))}
          </div>
        </div>
        <div className="card">
          <h3>Field guidance</h3>
          {guidance ? <p style={{ marginTop: '0.75rem' }}>{guidance}</p> : <p style={{ color: 'var(--muted)', marginTop: '0.75rem' }}>Select a field for AI explanation</p>}
          <p style={{ marginTop: '1rem', fontSize: '0.85rem', color: 'var(--muted)' }}>Checklist: all fields + signature before submit</p>
        </div>
      </div>
    </>
  )
}
