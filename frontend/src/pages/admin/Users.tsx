import { useEffect, useState } from 'react'
import { api } from '../../api/client'

export default function AdminUsers() {
  const [users, setUsers] = useState<{ id: number; email: string; full_name: string; role: string }[]>([])

  useEffect(() => {
    api('/api/admin/users').then(setUsers)
  }, [])

  return (
    <>
      <h2>User Management</h2>
      <p style={{ color: 'var(--muted)', marginBottom: '1rem' }}>RBAC · Customers · Employees · Admins</p>
      <div className="card">
        <table>
          <thead><tr><th>Name</th><th>Email</th><th>Role</th></tr></thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id}>
                <td>{u.full_name}</td>
                <td>{u.email}</td>
                <td><span className="badge badge-success">{u.role}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
