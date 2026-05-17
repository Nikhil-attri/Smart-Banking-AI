import { useEffect, useState } from 'react'
import { api } from '../../api/client'

interface N { id: number; title: string; body: string; category: string; read: boolean }

export default function CustomerNotifications() {
  const [items, setItems] = useState<N[]>([])

  const load = () => api<N[]>('/api/mobile/notifications').then(setItems)

  useEffect(() => { load() }, [])

  const markRead = async (id: number) => {
    await api(`/api/mobile/notifications/${id}/read`, { method: 'POST' })
    load()
  }

  return (
    <>
      <h2>Notifications</h2>
      <p style={{ color: 'var(--muted)', marginBottom: '1rem' }}>Push alerts · Payments · Security · Insights</p>
      {items.map((n) => (
        <div key={n.id} className="card" style={{ opacity: n.read ? 0.7 : 1 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start' }}>
            <div>
              <strong>{n.title}</strong>
              <span className="badge badge-warning" style={{ marginLeft: '0.5rem' }}>{n.category}</span>
              <p style={{ marginTop: '0.35rem', fontSize: '0.9rem' }}>{n.body}</p>
            </div>
            {!n.read && (
              <button type="button" className="btn btn-ghost" onClick={() => markRead(n.id)}>Mark read</button>
            )}
          </div>
        </div>
      ))}
    </>
  )
}
