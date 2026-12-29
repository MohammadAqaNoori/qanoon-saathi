import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { Trash2, Upload } from 'lucide-react'
import { api } from '../../lib/api'
import { COURTS } from '../../lib/constants'
import { Alert, Button, Input, PageHeader, Panel, Select, Spinner, Textarea } from '../../components/ui'

const EMPTY = { citation: '', title: '', court: 'Supreme Court', year: new Date().getFullYear(), bench: '', facts: '', issue: '', decision: '', principle: '', body: '' }

export default function AdminJudgments() {
  const [f, setF] = useState(EMPTY)
  const [list, setList] = useState(null)
  const [msg, setMsg] = useState(null)
  const [busy, setBusy] = useState(false)
  const input = useRef(null)
  const load = () => api.get('/judgments?limit=50').then((d) => setList(d.results))
  useEffect(() => { load() }, [])
  const set = (k) => (e) => setF((x) => ({ ...x, [k]: e.target.value }))
  async function extract(file) {
    if (!file) return
    const fd = new FormData(); fd.append('file', file)
    try { const r = await api.upload('/admin/judgments/extract', fd); setF((x) => ({ ...x, body: r.body })); setMsg(null) } catch (e) { setMsg({ tone: 'error', text: e.message }) }
  }
  async function save(e) {
    e.preventDefault(); setBusy(true); setMsg(null)
    const body = Object.fromEntries(Object.entries({ ...f, year: Number(f.year) }).map(([k, v]) => [k, v === '' ? null : v]))
    try { await api.post('/admin/judgments', body); setF(EMPTY); setMsg({ tone: 'success', text: 'Judgment saved. Statute sections it cites were linked automatically.' }); load() } catch (err) { setMsg({ tone: 'error', text: err.message }) } finally { setBusy(false) }
  }
  async function remove(j) { if (window.confirm(`Delete “${j.title}”? It is also removed from users’ folders.`)) { await api.del(`/admin/judgments/${j.id}`); load() } }
  return (
    <>
      <PageHeader title="Judgments">Add reported decisions to the library. Only add judgments you are permitted to publish.</PageHeader>
      <Panel className="mb-6 p-5">
        <form onSubmit={save} className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <Input label="Citation" required placeholder="e.g. PLD 2020 SC 123" value={f.citation} onChange={set('citation')} />
            <Input label="Title" required placeholder="State v. Ahmed" value={f.title} onChange={set('title')} />
            <Select label="Court" value={f.court} onChange={set('court')}>{COURTS.map((c) => <option key={c}>{c}</option>)}</Select>
            <Input label="Year" type="number" required value={f.year} onChange={set('year')} />
          </div>
          <Input label="Bench" value={f.bench} onChange={set('bench')} />
          <Textarea label="Principle (one or two sentences)" rows={2} maxLength={1500} value={f.principle} onChange={set('principle')} />
          <div className="grid gap-3 md:grid-cols-3"><Textarea label="Facts" rows={3} value={f.facts} onChange={set('facts')} /><Textarea label="Issue" rows={3} value={f.issue} onChange={set('issue')} /><Textarea label="Decision" rows={3} value={f.decision} onChange={set('decision')} /></div>
          <div><div className="mb-1.5 flex items-center justify-between"><label htmlFor="jbody" className="text-sm font-medium">Full text</label>
            <span><input ref={input} type="file" accept=".txt,.pdf,.docx" className="sr-only" aria-label="Extract text from a file" onChange={(e) => extract(e.target.files[0])} /><Button type="button" size="sm" variant="secondary" onClick={() => input.current.click()}><Upload className="size-4" aria-hidden /> Fill from PDF or Word</Button></span></div>
            <Textarea id="jbody" rows={8} required minLength={50} value={f.body} onChange={set('body')} /></div>
          {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
          <Button type="submit" loading={busy}>Save judgment</Button>
        </form>
      </Panel>
      {!list ? <Spinner /> : list.length > 0 && <Panel><ul className="divide-y divide-line-soft">{list.map((j) => <li key={j.id} className="flex items-center justify-between px-5 py-3"><Link to={`/app/judgments/${j.id}`} className="text-sm hover:text-brand"><span className="font-medium">{j.title}</span> <span className="text-muted">{j.citation}</span></Link><Button size="sm" variant="ghost" aria-label={`Delete ${j.title}`} onClick={() => remove(j)}><Trash2 className="size-4" /></Button></li>)}</ul></Panel>}
    </>
  )
}
