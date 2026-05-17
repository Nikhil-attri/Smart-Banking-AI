import { useEffect, useState } from 'react'
import { api } from '../../api/client'

interface Complaint {
  id: number
  title: string
  category: string | null
  urgency: string
  status: string
  department: string | null
  ai_suggestion: string | null
}

export default function CustomerComplaints() {
  const [list, setList] = useState<Complaint[]>([])
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')

  const load = () => api<Complaint[]>('/api/complaints').then(setList)

  useEffect(() => { load() }, [])

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    await api('/api/complaints', { method: 'POST', body: JSON.stringify({ title, description }) })
    setTitle('')
    setDescription('')
    load()
  }

  return (
    <>
      <h2>AI Complaint Management</h2>
      <p style={{ color: 'var(--muted)', marginBottom: '1rem' }}>Auto classification · Priority · Department routing</p>
      <div className="grid grid-2">
        <div className="card">
          <h3>New complaint</h3>
          <form onSubmit={submit}>
            <label>Title</label>
            <input value={title} onChange={(e) => setTitle(e.target.value)} required />
            <label>Description</label>
            <textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={4} required />
            <button type="submit" className="btn btn-primary">Submit</button>
          </form>
        </div>
        <div className="card">
          <h3>My complaints</h3>
          {list.map((c) => (
            <div key={c.id} style={{ borderBottom: '1px solid var(--border)', padding: '0.75rem 0' }}>
              <strong>{c.title}</strong>
              <span className={`badge badge-${c.urgency === 'critical' ? 'danger' : 'warning'}`} style={{ marginLeft: '0.5rem' }}>{c.urgency}</span>
              <p style={{ fontSize: '0.85rem', color: 'var(--muted)' }}>{c.category} → {c.department} · {c.status}</p>
              {c.ai_suggestion && <p style={{ fontSize: '0.8rem', marginTop: '0.25rem' }}>AI: {c.ai_suggestion}</p>}
            </div>
          ))}
        </div>
      </div>
    </>
  )
}
