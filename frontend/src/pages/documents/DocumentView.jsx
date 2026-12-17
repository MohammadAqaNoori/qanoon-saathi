import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { AlertTriangle, ArrowLeft, Download, FileDown, Pencil, Trash2 } from 'lucide-react'
import { api, download } from '../../lib/api'
import { Alert, Badge, Button, PageHeader, Panel, Spinner } from '../../components/ui'
import Paper from './Paper'

const TONE = { high: 'danger', medium: 'brass', low: 'neutral' }

function Analysis({ a }) {
  const List = ({ items }) => <ul className="list-disc space-y-1.5 pl-5 text-sm">{items.map((x, i) => <li key={i}>{x}</li>)}</ul>
  return (
    <div className="space-y-6">
      <Alert tone="warn">{a.notice}</Alert>
      <Panel className="p-5">
        <h2 className="mb-3 !text-lg">Warning signs</h2>
        <p className="mb-4 text-sm text-muted">{a.counts.high} high, {a.counts.medium} medium, {a.counts.low} low.</p>
        {a.flags.length === 0 ? <p className="text-sm">No common warning signs found.</p> : (
          <ul className="space-y-4">
            {a.flags.map((f, i) => (
              <li key={i} className="rounded-control border border-line p-4">
                <div className="flex items-center gap-2"><AlertTriangle className="size-4 text-muted" aria-hidden /><span className="font-medium">{f.title}</span><Badge tone={TONE[f.severity]}>{f.severity}</Badge></div>
                {f.excerpt && <p className="mt-2 border-l-2 border-line pl-3 font-serif text-sm italic">“{f.excerpt}”</p>}
                <p className="mt-2 text-sm">{f.explanation}</p>
                <p className="mt-1 text-sm"><span className="font-medium text-brand">What to do: </span>{f.suggestion}</p>
              </li>
            ))}
          </ul>
        )}
      </Panel>
      <div className="grid gap-6 md:grid-cols-2">
        <Panel className="p-5"><h2 className="mb-3 !text-lg">Key terms</h2>
          {a.parties.length > 0 && <p className="mb-3 text-sm"><span className="font-medium">Parties: </span>{a.parties.join(' and ')}</p>}
          {[['Amounts', a.key_terms.amounts], ['Dates', a.key_terms.dates], ['Durations', a.key_terms.durations]].map(([l, v]) => v.length > 0 && <div key={l} className="mb-3"><p className="text-sm font-medium">{l}</p><div className="mt-1 flex flex-wrap gap-1.5">{v.map((x) => <Badge key={x}>{x}</Badge>)}</div></div>)}
          {!a.parties.length && !a.key_terms.amounts.length && !a.key_terms.dates.length && <p className="text-sm text-muted">No amounts, dates or parties were recognised.</p>}
        </Panel>
        <Panel className="p-5"><h2 className="mb-3 !text-lg">Deadlines</h2>{a.deadlines.length ? <List items={a.deadlines} /> : <p className="text-sm text-muted">No deadlines recognised.</p>}</Panel>
      </div>
      <Panel className="p-5"><h2 className="mb-3 !text-lg">Who has to do what</h2>{a.obligations.length ? <List items={a.obligations} /> : <p className="text-sm text-muted">No obligations recognised.</p>}</Panel>
    </div>
  )
}

export default function DocumentView() {
  const { docId } = useParams()
  const navigate = useNavigate()
  const [doc, setDoc] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState('')

  useEffect(() => { api.get(`/documents/${docId}`).then(setDoc).catch((e) => setError(e.message)) }, [docId])
  if (error && !doc) return <Alert tone="error">{error}</Alert>
  if (!doc) return <Spinner />

  async function exportAs(fmt) {
    setBusy(fmt); setError('')
    try { await download(`/documents/${doc.id}/export?format=${fmt}`, `document.${fmt}`) } catch (e) { setError(e.message) } finally { setBusy('') }
  }
  async function remove() {
    if (!window.confirm('Delete this document? This can’t be undone.')) return
    await api.del(`/documents/${doc.id}`); navigate('/app/documents?tab=mine')
  }

  return (
    <>
      <Link to="/app/documents?tab=mine" className="mb-4 inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink"><ArrowLeft className="size-4" aria-hidden /> My documents</Link>
      <PageHeader title={doc.title} actions={
        <>
          {doc.source === 'generated' && <>
            <Button variant="secondary" as={Link} to={`/app/documents/new/${doc.kind}?edit=${doc.id}`}><Pencil className="size-4" aria-hidden /> Edit</Button>
            <Button variant="secondary" loading={busy === 'docx'} onClick={() => exportAs('docx')}><FileDown className="size-4" aria-hidden /> Word</Button>
            <Button loading={busy === 'pdf'} onClick={() => exportAs('pdf')}><Download className="size-4" aria-hidden /> PDF</Button>
          </>}
          <Button variant="ghost" onClick={remove} aria-label="Delete document"><Trash2 className="size-4" aria-hidden /></Button>
        </>
      } />
      {error && <div className="mb-4"><Alert tone="error">{error}</Alert></div>}
      {doc.source === 'generated' ? <Paper blocks={doc.blocks} /> : <Analysis a={doc.analysis} />}
    </>
  )
}
