import { useEffect, useState } from 'react'
import { api } from '../../lib/api'
import { fmtDate, fmtTime } from '../../lib/format'
import { Button, Input, PageHeader, Panel, Spinner } from '../../components/ui'

export default function Audit() {
  const [action, setAction] = useState('')
  const [page, setPage] = useState(0)
  const [data, setData] = useState(null)
  useEffect(() => { const t = setTimeout(() => api.get(`/admin/audit?limit=25&offset=${page * 25}${action ? `&action=${encodeURIComponent(action)}` : ''}`).then(setData), 250); return () => clearTimeout(t) }, [action, page])
  return (
    <>
      <PageHeader title="Audit log">A record of sign-ups, administrative changes and sharing events. It cannot be edited.</PageHeader>
      <div className="mb-4 max-w-xs"><Input label="Filter by action" placeholder="e.g. lawyer, law, user" value={action} onChange={(e) => { setAction(e.target.value); setPage(0) }} /></div>
      {!data ? <Spinner /> : (
        <Panel className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead><tr className="border-b border-line text-left text-muted"><th className="px-5 py-3 font-medium">When</th><th className="px-3 py-3 font-medium">Who</th><th className="px-3 py-3 font-medium">Action</th><th className="px-3 py-3 font-medium">Target</th></tr></thead>
            <tbody className="divide-y divide-line-soft">{data.results.map((a) => (
              <tr key={a.id}><td className="whitespace-nowrap px-5 py-2.5 text-muted">{fmtDate(a.at)}, {fmtTime(a.at)}</td><td className="px-3 py-2.5">{a.actor || 'system'}</td><td className="px-3 py-2.5 font-mono text-[13px]">{a.action}</td><td className="px-3 py-2.5 text-muted">{a.target}</td></tr>
            ))}</tbody>
          </table>
          <div className="flex items-center justify-between border-t border-line-soft px-5 py-3 text-sm"><span className="text-muted">{data.total} entries</span>
            <span className="flex gap-2"><Button size="sm" variant="secondary" disabled={page === 0} onClick={() => setPage(page - 1)}>Newer</Button><Button size="sm" variant="secondary" disabled={(page + 1) * 25 >= data.total} onClick={() => setPage(page + 1)}>Older</Button></span></div>
        </Panel>
      )}
    </>
  )
}
