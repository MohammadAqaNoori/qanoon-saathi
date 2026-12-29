import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { FileSearch, FileText, ScrollText, Trash2, Upload } from 'lucide-react'
import { api } from '../../lib/api'
import { Alert, Badge, Button, EmptyState, PageHeader, Panel, Spinner, cx } from '../../components/ui'

const TABS = [['create', 'Create a document'], ['mine', 'My documents'], ['check', 'Check a contract']]

function Create() {
  const [templates, setTemplates] = useState(null)
  useEffect(() => { api.get('/documents/templates', { auth: false }).then(setTemplates) }, [])
  if (!templates) return <Spinner />
  return (
    <Panel>
      <ul className="divide-y divide-line-soft">
        {templates.map((t) => (
          <li key={t.kind}>
            <Link to={`/app/documents/new/${t.kind}`} className="flex items-center gap-4 px-5 py-4 hover:bg-paper">
              <span className="grid size-10 shrink-0 place-items-center rounded-control bg-brand-tint text-brand"><FileText className="size-5" strokeWidth={1.75} aria-hidden /></span>
              <span><span className="block font-medium">{t.title}</span><span className="block text-sm text-muted">{t.description}</span></span>
            </Link>
          </li>
        ))}
      </ul>
    </Panel>
  )
}

function Mine() {
  const [docs, setDocs] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => { api.get('/documents').then(setDocs).catch((e) => setError(e.message)) }, [])
  async function remove(d) {
    if (!window.confirm(`Delete “${d.title}”? This can’t be undone.`)) return
    try { await api.del(`/documents/${d.id}`); setDocs((x) => x.filter((y) => y.id !== d.id)) } catch (e) { setError(e.message) }
  }
  if (!docs && !error) return <Spinner />
  return (
    <>
      {error && <div className="mb-4"><Alert tone="error">{error}</Alert></div>}
      <Panel>
        {docs?.length ? (
          <ul className="divide-y divide-line-soft">
            {docs.map((d) => (
              <li key={d.id} className="flex items-center gap-3 px-5 py-3.5">
                <Link to={`/app/documents/${d.id}`} className="flex flex-1 items-center gap-3">
                  {d.source === 'analysed' ? <FileSearch className="size-5 text-brass" aria-hidden /> : <ScrollText className="size-5 text-brand" aria-hidden />}
                  <span><span className="block font-medium">{d.title}</span><span className="block text-sm text-muted">{new Date(d.created_at).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })}</span></span>
                </Link>
                {d.counts && d.counts.high > 0 && <Badge tone="danger">{d.counts.high} high risk</Badge>}
                <Button variant="ghost" size="sm" onClick={() => remove(d)} aria-label={`Delete ${d.title}`}><Trash2 className="size-4" aria-hidden /></Button>
              </li>
            ))}
          </ul>
        ) : <EmptyState icon={FileText} title="No documents yet">Documents you create or check are saved here.</EmptyState>}
      </Panel>
    </>
  )
}

function Check() {
  const navigate = useNavigate()
  const input = useRef(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [drag, setDrag] = useState(false)

  async function send(file) {
    if (!file) return
    setBusy(true); setError('')
    const form = new FormData(); form.append('file', file)
    try { const d = await api.upload('/documents/analyze', form); navigate(`/app/documents/${d.id}`) }
    catch (e) { setError(e.message); setBusy(false) }
  }

  return (
    <div className="space-y-4">
      {error && <Alert tone="error">{error}</Alert>}
      <div
        onDragOver={(e) => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)}
        onDrop={(e) => { e.preventDefault(); setDrag(false); send(e.dataTransfer.files[0]) }}
        className={cx('grid place-items-center rounded-panel border-2 border-dashed px-6 py-14 text-center transition-colors', drag ? 'border-brand bg-brand-tint' : 'border-line bg-surface')}
      >
        <div>
          <Upload className="mx-auto mb-3 size-8 text-muted" strokeWidth={1.5} aria-hidden />
          <p className="font-medium">Drop a contract here</p>
          <p className="mt-1 text-sm text-muted">PDF, Word (.docx) or text, up to 10 MB. Scanned pages aren’t supported yet.</p>
          <input ref={input} type="file" accept=".pdf,.docx,.txt" className="sr-only" onChange={(e) => send(e.target.files[0])} aria-label="Choose a contract file" />
          <Button className="mt-4" loading={busy} onClick={() => input.current.click()}>Choose a file</Button>
        </div>
      </div>
      <Alert tone="info">We read the file to find key terms and warning signs, then save the result in your library where you can delete it any time. We don’t keep the original file.</Alert>
    </div>
  )
}

export default function DocumentsHome() {
  const [params, setParams] = useSearchParams()
  const tab = params.get('tab') || 'create'
  return (
    <>
      <PageHeader image="document-generator" title="Documents">Create common legal paperwork, or check a contract someone has handed you.</PageHeader>
      <div role="tablist" className="mb-5 flex gap-1 border-b border-line">
        {TABS.map(([k, l]) => (
          <button key={k} role="tab" aria-selected={tab === k} onClick={() => setParams({ tab: k })}
            className={cx('-mb-px border-b-2 px-4 py-2.5 text-sm font-medium transition-colors', tab === k ? 'border-brand text-brand' : 'border-transparent text-muted hover:text-ink')}>{l}</button>
        ))}
      </div>
      {tab === 'create' && <Create />}
      {tab === 'mine' && <Mine />}
      {tab === 'check' && <Check />}
    </>
  )
}
