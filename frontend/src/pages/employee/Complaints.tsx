import { useEffect, useState } from 'react'
import { api } from '../../api/client'

export default function EmployeeComplaints() {
  const [complaints, setComplaints] = useState<Record<string, unknown>[]>([])
  const [tickets, setTickets] = useState<Record<string, unknown>[]>([])

  useEffect(() => {
    api('/api/employee/complaints').then(setComplaints)
    api('/api/employee/tickets').then(setTickets)
  }, [])

  return (
    <>
      <h2>AI Ticket Management</h2>
      <div className="grid grid-2">
        <div className="card">
          <h3>Complaints</h3>
          <table>
            <thead><tr><th>Title</th><th>Urgency</th><th>Dept</th></tr></thead>
            <tbody>
              {complaints.map((c) => (
                <tr key={String(c.id)}>
                  <td>{String(c.title)}</td>
                  <td><span className="badge badge-warning">{String(c.urgency)}</span></td>
                  <td>{String(c.department)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="card">
          <h3>Tickets (SLA)</h3>
          <table>
            <thead><tr><th>ID</th><th>Priority</th><th>Status</th></tr></thead>
            <tbody>
              {tickets.map((t) => (
                <tr key={String(t.id)}>
                  <td>TKT-{String(t.id)}</td>
                  <td>{String(t.priority)}</td>
                  <td>{String(t.status)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  )
}
