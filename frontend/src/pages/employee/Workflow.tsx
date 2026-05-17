import { useEffect, useState } from 'react'
import { api } from '../../api/client'
import { useEmployeeAlerts } from '../../hooks/useWebSocket'

export default function EmployeeWorkflow() {
  const [tasks, setTasks] = useState<Record<string, unknown>[]>([])
  const [title, setTitle] = useState('')
  const { lastAlert, connected } = useEmployeeAlerts(true)

  const load = () => api<Record<string, unknown>[]>('/api/workflow/tasks').then(setTasks)

  useEffect(() => { load() }, [])

  const create = async () => {
    if (!title.trim()) return
    await api('/api/workflow/tasks', {
      method: 'POST',
      body: JSON.stringify({ title, task_type: 'general', priority: 'medium' }),
    })
    setTitle('')
    load()
  }

  const complete = async (id: number) => {
    await api(`/api/workflow/tasks/${id}/complete`, { method: 'PATCH' })
    load()
  }

  return (
    <>
      <h2>Workflow Automation</h2>
      <p style={{ color: 'var(--muted)', marginBottom: '1rem' }}>
        AI task prioritization · Auto-escalation · Real-time alerts {connected ? '🟢' : '🔴'}
      </p>
      {lastAlert && (
        <div className="card" style={{ borderColor: 'var(--warning)' }}>
          <strong>Live alert:</strong> {JSON.stringify(lastAlert)}
        </div>
      )}
      <div className="card" style={{ marginBottom: '1rem' }}>
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="New task title" />
        <button type="button" className="btn btn-primary" onClick={create}>Create task</button>
      </div>
      <div className="card">
        <table>
          <thead><tr><th>Task</th><th>Priority</th><th>AI score</th><th></th></tr></thead>
          <tbody>
            {tasks.map((t) => (
              <tr key={String(t.id)}>
                <td>{String(t.title)}</td>
                <td>{String(t.priority)}</td>
                <td>{String(t.ai_score)}</td>
                <td>
                  {t.status !== 'completed' && (
                    <button type="button" className="btn btn-ghost" onClick={() => complete(Number(t.id))}>Done</button>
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
