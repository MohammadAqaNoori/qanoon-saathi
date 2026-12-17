import { useEffect, useState } from 'react'
import { MessageSquareWarning } from 'lucide-react'
import { api } from '../../lib/api'
import { fmtWhen } from '../../lib/format'
import { Alert, Badge, Button, EmptyState, PageHeader, Panel, Spinner, Textarea, cx } from '../../components/ui'

function Item({ a, onDone }) {
  const [note, setNote] = useState('')
  const [error, setError] = useState('')
  async function save() { try { await api.post(`/admin/answers/${a.id}/review`, { note }); onDone(a.id) } catch (e) { setError(e.message) } }
  return (
    <li className="space-y-3 px-5 py-4">
      <div className="flex items-center gap-2 text-xs text-muted">{fmtWhen(a.at)} {a.flagged && <Badge tone="danger">Flagged</Badge>} {a.rating === -1 && <Badge tone="brass">Not helpful</Badge>}</div>
      <div><p className="text-xs font-medium uppercase text-muted">Question</p><p className="text-sm">{a.question}</p></div>
      <div><p className="text-xs font-medium uppercase text-muted">Answer</p><p className="whitespace-pre-line text-sm">{a.answer}</p></div>
      {a.citations?.length > 0 && <p className="text-xs text-muted">Cited: {a.citations.map((c) => c.label).join(', ')}</p>}
      {error && <Alert tone="error">{error}</Alert>}
      <div className="max-w-xl"><Textarea label="Review note" rows={2} value={note} onChange={(e) => setNote(e.target.value)} hint="What was wrong or right? This clears the flag." /><Button className="mt-2" size="sm" disabled={note.trim().length < 3} onClick={save}>Mark reviewed</Button></div>
    </li>
  )
}

export default function Answers() {
  const [filter, setFilter] = useState('flagged')
  const [list, setList] = useState(null)
  useEffect(() => { setList(null); api.get(`/admin/answers?filter=${filter}`).then(setList) }, [filter])
  return (
    <>
      <PageHeader title="Answer review">Answers that users flagged or marked as not helpful, so wrong or risky answers get corrected.</PageHeader>
      <div role="tablist" className="mb-5 flex gap-1 border-b border-line">
        {[['flagged', 'Flagged'], ['not_helpful', 'Not helpful']].map(([k, l]) => <button key={k} role="tab" aria-selected={filter === k} onClick={() => setFilter(k)} className={cx('-mb-px border-b-2 px-4 py-2.5 text-sm font-medium', filter === k ? 'border-brand text-brand' : 'border-transparent text-muted hover:text-ink')}>{l}</button>)}
      </div>
      {!list ? <Spinner /> : <Panel>{list.length ? <ul className="divide-y divide-line-soft">{list.map((a) => <Item key={a.id} a={a} onDone={(id) => setList((x) => x.filter((y) => y.id !== id))} />)}</ul> : <EmptyState icon={MessageSquareWarning} title="Nothing to review">Flagged answers will appear here.</EmptyState>}</Panel>}
    </>
  )
}
