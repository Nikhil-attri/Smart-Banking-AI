import { useEffect, useState } from 'react'
import { api } from '../../api/client'

export default function AdminSystem() {
  const [models, setModels] = useState<{ models: { name: string; type: string }[] } | null>(null)
  const [events, setEvents] = useState<Record<string, unknown>[]>([])

  useEffect(() => {
    api('/api/admin/ai/models').then(setModels)
    api('/api/admin/security/events').then(setEvents)
  }, [])

  return (
    <>
      <h2>System & AI Monitoring</h2>
      <div className="grid grid-2">
        <div className="card">
          <h3>AI Models</h3>
          <ul style={{ marginTop: '0.75rem' }}>
            {(models?.models ?? []).map((m) => (
              <li key={m.name} style={{ marginBottom: '0.5rem' }}>{m.name} — {m.type}</li>
            ))}
          </ul>
        </div>
        <div className="card">
          <h3>Security events</h3>
          {events.slice(0, 10).map((e) => (
            <p key={String(e.id)} style={{ fontSize: '0.85rem', marginTop: '0.5rem' }}>
              [{String(e.severity)}] {String(e.message)}
            </p>
          ))}
        </div>
      </div>
    </>
  )
}
