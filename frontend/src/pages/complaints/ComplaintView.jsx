import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft, FileText, Trash2 } from 'lucide-react'
import { api } from '../../lib/api'
import { Alert, Button, PageHeader, Panel, Spinner, cx } from '../../components/ui'
import { H, Recommendation } from './Shared'

export default function ComplaintView() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [c, setC] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => { api.get(`/complaints/${id}`).then(setC).catch((e) => setError(e.message)) }, [id])
  if (error) return <Alert tone="error">{error}</Alert>
  if (!c) return <Spinner />

  async function tick(i, done) {
    const prev = c
    setC({ ...c, steps: c.steps.map((s, j) => (j === i ? { ...s, done } : s)) })
    try { await api.patch(`/complaints/${id}/steps`, { index: i, done }) } catch (e) { setC(prev); setError(e.message) }
  }
  async function remove() {
    if (!window.confirm('Delete this guide? Your saved application stays in Documents.')) return
    await api.del(`/complaints/${id}`); navigate('/app/complaints')
  }
  const done = c.steps.filter((s) => s.done).length

  return (
    <>
      <Link to="/app/complaints" className="mb-4 inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink"><ArrowLeft className="size-4" aria-hidden /> My guides</Link>
      <PageHeader title={c.label} actions={<><Button variant="secondary" as={Link} to="/app/documents?tab=mine"><FileText className="size-4" aria-hidden /> Open my application</Button><Button variant="ghost" onClick={remove} aria-label="Delete guide"><Trash2 className="size-4" /></Button></>}>{c.forum}</PageHeader>
      <div className="grid gap-8 lg:grid-cols-[1fr_380px]">
        <Recommendation r={{ ...c, needs_lawyer: c.needs_lawyer }} />
        <div className="space-y-5">
          <Panel className="p-5">
            <H>Your steps <span className="font-normal text-muted">({done} of {c.steps.length})</span></H>
            <div className="mb-4 h-1.5 overflow-hidden rounded-full bg-line-soft"><div className="h-full bg-brand transition-all" style={{ width: `${(done / c.steps.length) * 100}%` }} /></div>
            <ol className="space-y-3">
              {c.steps.map((s, i) => (
                <li key={i}><label className="flex cursor-pointer gap-3"><input type="checkbox" className="mt-1" checked={s.done} onChange={(e) => tick(i, e.target.checked)} />
                  <span className={cx('text-sm', s.done && 'text-muted')}><span className={cx('block font-medium', s.done && 'line-through')}>{s.title}</span>{s.detail}</span></label></li>
              ))}
            </ol>
          </Panel>
          <Panel className="p-5"><H>Your application</H><pre className="max-h-72 overflow-auto whitespace-pre-wrap font-sans text-[13px] leading-relaxed text-ink/90">{c.draft}</pre></Panel>
        </div>
      </div>
    </>
  )
}
