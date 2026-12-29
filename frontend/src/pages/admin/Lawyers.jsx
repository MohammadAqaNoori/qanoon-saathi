import { useEffect, useState } from 'react'
import { BadgeCheck } from 'lucide-react'
import { api } from '../../lib/api'
import { categoryLabel } from '../../lib/constants'
import { fmtDate } from '../../lib/format'
import { Alert, Badge, Button, EmptyState, PageHeader, Panel, Spinner, Textarea, cx } from '../../components/ui'

function Row({ l, onDone }) {
  const [rejecting, setRejecting] = useState(false)
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  async function decide(decision) {
    setBusy(decision); setError('')
    try { await api.post(`/admin/lawyers/${l.id}/decision`, { decision, reason: reason || null }); onDone(l.id) } catch (e) { setError(e.message); setBusy('') }
  }
  return (
    <li className="px-5 py-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div><p className="font-medium">{l.name}</p><p className="text-sm text-muted">{l.email}{l.phone ? ` · ${l.phone}` : ''}</p></div>
        <span className="text-xs text-muted">Applied {fmtDate(l.applied)}</span>
      </div>
      <dl className="mt-3 grid gap-x-6 gap-y-1 text-sm sm:grid-cols-3">
        <div><dt className="text-muted">Bar council</dt><dd className="font-medium">{l.bar_council}</dd></div>
        <div><dt className="text-muted">Licence number</dt><dd className="font-medium">{l.bar_council_no}</dd></div>
        <div><dt className="text-muted">City · experience</dt><dd className="font-medium">{l.city} · {l.experience_years} yrs</dd></div>
      </dl>
      <div className="mt-2 flex flex-wrap gap-1.5">{l.practice_areas.map((a) => <Badge key={a} tone="brand">{categoryLabel(a)}</Badge>)}</div>
      {error && <div className="mt-3"><Alert tone="error">{error}</Alert></div>}
      {l.status !== 'approved' && (
        <div className="mt-4">
          {rejecting ? (
            <div className="max-w-md space-y-2"><Textarea label="Reason (sent to the lawyer)" rows={2} maxLength={500} value={reason} onChange={(e) => setReason(e.target.value)} />
              <div className="flex gap-2"><Button size="sm" variant="danger" loading={busy === 'reject'} disabled={!reason.trim()} onClick={() => decide('reject')}>Send rejection</Button><Button size="sm" variant="ghost" onClick={() => setRejecting(false)}>Cancel</Button></div></div>
          ) : <div className="flex gap-2"><Button size="sm" loading={busy === 'approve'} onClick={() => decide('approve')}><BadgeCheck className="size-4" aria-hidden /> Verify</Button>{l.status === 'pending' && <Button size="sm" variant="secondary" onClick={() => setRejecting(true)}>Reject</Button>}</div>}
        </div>
      )}
      {l.rejection_reason && <p className="mt-2 text-sm text-danger">Rejected: {l.rejection_reason}</p>}
    </li>
  )
}

export default function Lawyers() {
  const [status, setStatus] = useState('pending')
  const [list, setList] = useState(null)
  useEffect(() => { setList(null); api.get(`/admin/lawyers?status=${status}`).then(setList) }, [status])
  return (
    <>
      <PageHeader title="Lawyer verification">Check each licence number against the bar council record before you verify. Only verified lawyers appear in the directory.</PageHeader>
      <div role="tablist" className="mb-5 flex gap-1 border-b border-line">
        {['pending', 'approved', 'rejected'].map((k) => <button key={k} role="tab" aria-selected={status === k} onClick={() => setStatus(k)} className={cx('-mb-px border-b-2 px-4 py-2.5 text-sm font-medium capitalize', status === k ? 'border-brand text-brand' : 'border-transparent text-muted hover:text-ink')}>{k}</button>)}
      </div>
      {!list ? <Spinner /> : <Panel>{list.length ? <ul className="divide-y divide-line-soft">{list.map((l) => <Row key={l.id} l={l} onDone={(id) => setList((x) => x.filter((y) => y.id !== id))} />)}</ul> : <EmptyState title={`No ${status} applications`} />}</Panel>}
    </>
  )
}
