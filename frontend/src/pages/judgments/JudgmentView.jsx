import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, FolderPlus } from 'lucide-react'
import { api } from '../../lib/api'
import { Alert, Badge, Button, PageHeader, Panel, Select, Spinner, Textarea } from '../../components/ui'

const Part = ({ title, children }) => children ? <div><h3 className="mb-1 font-sans text-sm font-semibold tracking-normal text-muted">{title}</h3><p className="whitespace-pre-line">{children}</p></div> : null

function SaveToFolder({ id }) {
  const [folders, setFolders] = useState(null)
  const [fid, setFid] = useState('')
  const [note, setNote] = useState('')
  const [msg, setMsg] = useState(null)
  useEffect(() => { api.get('/folders').then(setFolders) }, [])
  async function save() {
    setMsg(null)
    try { await api.post(`/folders/${fid}/items`, { judgment_id: id, note: note || null }); setMsg({ tone: 'success', text: 'Saved to your folder.' }) } catch (e) { setMsg({ tone: 'error', text: e.message }) }
  }
  if (!folders) return null
  return (
    <Panel className="p-5">
      <h2 className="mb-3 !font-sans !text-base !font-semibold !tracking-normal">Save to a folder</h2>
      {folders.length ? (
        <div className="space-y-3">
          <Select aria-label="Folder" value={fid} onChange={(e) => setFid(e.target.value)}><option value="">Choose a folder</option>{folders.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}</Select>
          <Textarea aria-label="Note" rows={2} maxLength={3000} placeholder="Why this matters (optional)" value={note} onChange={(e) => setNote(e.target.value)} />
          {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
          <Button size="sm" disabled={!fid} onClick={save}><FolderPlus className="size-4" aria-hidden /> Save</Button>
        </div>
      ) : <p className="text-sm text-muted">Create a folder first in <Link className="text-brand underline" to="/app/judgments?tab=folders">My folders</Link>.</p>}
    </Panel>
  )
}

export default function JudgmentView() {
  const { id } = useParams()
  const [j, setJ] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => { api.get(`/judgments/${id}`).then(setJ).catch((e) => setError(e.message)) }, [id])
  if (error) return <Alert tone="error">{error}</Alert>
  if (!j) return <Spinner />
  return (
    <>
      <Link to="/app/judgments" className="mb-4 inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink"><ArrowLeft className="size-4" aria-hidden /> All judgments</Link>
      <PageHeader title={j.title}>{j.citation} · {j.court} · {j.year}{j.bench ? ` · ${j.bench}` : ''}</PageHeader>
      <div className="grid gap-6 lg:grid-cols-[1fr_340px]">
        <div className="space-y-6">
          {j.principle && <Panel className="border-brand/30 bg-brand-tint/40 p-5"><p className="text-sm text-muted">Principle</p><p className="font-serif text-lg leading-snug">{j.principle}</p></Panel>}
          {(j.facts || j.issue || j.decision) && <Panel className="space-y-4 p-5"><Part title="Facts">{j.facts}</Part><Part title="Issue">{j.issue}</Part><Part title="Decision">{j.decision}</Part></Panel>}
          <Panel className="p-6"><h2 className="mb-3 !font-sans !text-base !font-semibold !tracking-normal">Full text</h2><div className="statute max-h-[70vh] overflow-y-auto whitespace-pre-line text-[15px] leading-7">{j.body}</div></Panel>
        </div>
        <aside className="space-y-6">
          <Panel className="p-5"><h2 className="mb-3 !font-sans !text-base !font-semibold !tracking-normal">Sections it applies</h2>
            {j.sections.length ? <div className="flex flex-wrap gap-1.5">{j.sections.map((s) => <Link key={s.id} to={`/app/laws/sections/${s.id}`} title={s.title}><Badge tone="brand">{s.label}</Badge></Link>)}</div> : <p className="text-sm text-muted">No statute sections were linked.</p>}</Panel>
          <SaveToFolder id={j.id} />
          {j.similar.length > 0 && <Panel className="p-5"><h2 className="mb-3 !font-sans !text-base !font-semibold !tracking-normal">Similar judgments</h2>
            <ul className="space-y-3">{j.similar.map((s) => <li key={s.id}><Link to={`/app/judgments/${s.id}`} className="block text-sm hover:text-brand"><span className="font-medium">{s.title}</span><span className="block text-xs text-muted">{s.citation} · {s.shared_sections} shared section{s.shared_sections > 1 ? 's' : ''}</span></Link></li>)}</ul></Panel>}
        </aside>
      </div>
    </>
  )
}
