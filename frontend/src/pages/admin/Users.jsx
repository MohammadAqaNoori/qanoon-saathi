import { useEffect, useState } from 'react'
import { api } from '../../lib/api'
import { useAuth } from '../../auth/AuthContext'
import { fmtDate } from '../../lib/format'
import { Alert, Badge, Button, Input, PageHeader, Panel, Select, Spinner } from '../../components/ui'

export default function Users() {
  const { user: me } = useAuth()
  const [f, setF] = useState({ q: '', role: '' })
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const load = () => { const q = new URLSearchParams(Object.entries(f).filter(([, v]) => v)); return api.get(`/admin/users?${q}`).then(setData).catch((e) => setError(e.message)) }
  useEffect(() => { const t = setTimeout(load, 250); return () => clearTimeout(t) }, [f])
  async function patch(u, body, confirmText) {
    if (confirmText && !window.confirm(confirmText)) return
    setError('')
    try { await api.patch(`/admin/users/${u.id}`, body); load() } catch (e) { setError(e.message) }
  }
  return (
    <>
      <PageHeader title="Users" />
      <div className="mb-4 grid max-w-xl gap-3 sm:grid-cols-[1fr_160px]"><Input label="Search" placeholder="Name or email" value={f.q} onChange={(e) => setF({ ...f, q: e.target.value })} />
        <Select label="Role" value={f.role} onChange={(e) => setF({ ...f, role: e.target.value })}><option value="">All</option><option value="citizen">Citizen</option><option value="lawyer">Lawyer</option><option value="admin">Admin</option></Select></div>
      {error && <div className="mb-3"><Alert tone="error">{error}</Alert></div>}
      {!data ? <Spinner /> : (
        <Panel className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead><tr className="border-b border-line text-left text-muted"><th className="px-5 py-3 font-medium">Name</th><th className="px-3 py-3 font-medium">Role</th><th className="px-3 py-3 font-medium">Joined</th><th className="px-3 py-3 font-medium">Status</th><th className="px-5 py-3" /></tr></thead>
            <tbody className="divide-y divide-line-soft">{data.results.map((u) => (
              <tr key={u.id}><td className="px-5 py-3"><p className="font-medium">{u.name}</p><p className="text-xs text-muted">{u.email}</p></td>
                <td className="px-3 py-3 capitalize">{u.role}</td><td className="px-3 py-3 text-muted">{fmtDate(u.joined)}</td>
                <td className="px-3 py-3">{u.is_active ? (u.verified ? <Badge tone="ok">Active</Badge> : <Badge tone="brass">Unverified</Badge>) : <Badge tone="danger">Suspended</Badge>}</td>
                <td className="px-5 py-3 text-right">{u.id !== me.id && <span className="flex justify-end gap-1">
                  {u.is_active ? <Button size="sm" variant="ghost" onClick={() => patch(u, { is_active: false }, `Suspend ${u.name}? They will be signed out immediately.`)}>Suspend</Button> : <Button size="sm" variant="secondary" onClick={() => patch(u, { is_active: true })}>Restore</Button>}
                  {u.role === 'citizen' && <Button size="sm" variant="ghost" onClick={() => patch(u, { make_admin: true }, `Make ${u.name} an administrator?`)}>Make admin</Button>}
                  {u.role === 'admin' && <Button size="sm" variant="ghost" onClick={() => patch(u, { make_admin: false }, `Remove admin rights from ${u.name}?`)}>Remove admin</Button>}</span>}</td></tr>
            ))}</tbody>
          </table>
          <p className="border-t border-line-soft px-5 py-3 text-xs text-muted">{data.total} {data.total === 1 ? 'user' : 'users'}</p>
        </Panel>
      )}
    </>
  )
}
