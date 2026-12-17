import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { Upload } from 'lucide-react'
import { api } from '../../lib/api'
import { CATEGORY_LABELS } from '../../lib/constants'
import { Alert, Badge, Button, Input, PageHeader, Panel, Select, Spinner } from '../../components/ui'

function Uploader({ onSaved }) {
  const [f, setF] = useState({ short_name: '', title: '', year: '', category: 'civil' })
  const [file, setFile] = useState(null)
  const [prev, setPrev] = useState(null)
  const [msg, setMsg] = useState(null)
  const [busy, setBusy] = useState('')
  const input = useRef(null)
  const set = (k) => (e) => { setF((x) => ({ ...x, [k]: e.target.value })); setPrev(null) }
  const form = () => { const fd = new FormData(); fd.append('file', file); Object.entries(f).forEach(([k, v]) => v !== '' && fd.append(k, v)); return fd }
  async function run(kind) {
    setBusy(kind); setMsg(null)
    try {
      const r = await api.upload(`/admin/laws/${kind}`, form())
      if (kind === 'preview') setPrev(r); else { setMsg({ tone: 'success', text: `Saved ${r.sections} sections.` }); setPrev(null); onSaved() }
    } catch (e) { setMsg({ tone: 'error', text: e.message }) } finally { setBusy('') }
  }
  const ready = file && f.short_name && f.title
  return (
    <Panel className="mb-6 p-5">
      <h2 className="mb-3 !font-sans !text-base !font-semibold !tracking-normal">Add or update a law</h2>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Input label="Short name" placeholder="e.g. PPC" value={f.short_name} onChange={set('short_name')} hint="Re-using a name updates that law." />
        <div className="lg:col-span-2"><Input label="Full title" placeholder="The Pakistan Penal Code, 1860" value={f.title} onChange={set('title')} /></div>
        <Input label="Year" type="number" value={f.year} onChange={set('year')} />
        <Select label="Category" value={f.category} onChange={set('category')}>{Object.entries(CATEGORY_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</Select>
        <div className="flex items-end"><input ref={input} type="file" accept=".txt,.pdf,.docx" className="sr-only" aria-label="Choose a statute file" onChange={(e) => { setFile(e.target.files[0]); setPrev(null) }} /><Button variant="secondary" onClick={() => input.current.click()}><Upload className="size-4" aria-hidden /> {file ? file.name.slice(0, 24) : 'Choose file'}</Button></div>
      </div>
      <div className="mt-4 flex gap-2"><Button disabled={!ready} loading={busy === 'preview'} onClick={() => run('preview')}>Check the file</Button>{prev && <Button loading={busy === 'commit'} onClick={() => run('commit')}>Save {prev.count} sections</Button>}</div>
      {msg && <div className="mt-3"><Alert tone={msg.tone}>{msg.text}</Alert></div>}
      {prev && (
        <div className="mt-4 space-y-3 rounded-control bg-paper p-4 text-sm">
          <p><span className="font-medium">{prev.count} sections found</span>, highest number {prev.report.highest}. {prev.report.missing_count > 0 ? <span className="text-brass">{prev.report.missing_count} numbers missing: {prev.report.missing_numbers.slice(0, 20).join(', ')}{prev.report.missing_count > 20 ? '…' : ''}</span> : <span className="text-ok">No gaps in the numbering.</span>}</p>
          {prev.report.very_short.length > 0 && <p className="text-brass">Very short sections to check: {prev.report.very_short.join(', ')}</p>}
          <ul className="space-y-1.5">{prev.sample.map((s) => <li key={s.section_no}><span className="font-medium">{s.section_no}. {s.title}</span><span className="block truncate text-muted">{s.body}</span></li>)}</ul>
        </div>
      )}
    </Panel>
  )
}

export default function Laws() {
  const [acts, setActs] = useState(null)
  const [error, setError] = useState('')
  const load = () => api.get('/admin/laws').then(setActs).catch((e) => setError(e.message))
  useEffect(() => { load() }, [])
  async function toggle(a) { try { await api.patch(`/admin/laws/${a.id}`, { is_active: !a.is_active }); load() } catch (e) { setError(e.message) } }
  return (
    <>
      <PageHeader title="Law library">Upload statutes, check what the parser found, and hide a law without deleting it.</PageHeader>
      {error && <div className="mb-4"><Alert tone="error">{error}</Alert></div>}
      <Uploader onSaved={load} />
      {!acts ? <Spinner /> : (
        <Panel className="overflow-x-auto"><table className="w-full text-sm">
          <thead><tr className="border-b border-line text-left text-muted"><th className="px-5 py-3 font-medium">Law</th><th className="px-3 py-3 font-medium">Category</th><th className="px-3 py-3 font-medium">Sections</th><th className="px-3 py-3 font-medium">Version</th><th className="px-5 py-3" /></tr></thead>
          <tbody className="divide-y divide-line-soft">{acts.map((a) => (
            <tr key={a.id}><td className="px-5 py-3"><Link to={`/app/laws/${a.id}`} className="font-medium hover:text-brand">{a.short_name}</Link><p className="text-xs text-muted">{a.title}</p></td>
              <td className="px-3 py-3">{CATEGORY_LABELS[a.category]}</td><td className="px-3 py-3 tabular-nums">{a.sections}</td><td className="px-3 py-3 tabular-nums">{a.version}</td>
              <td className="px-5 py-3 text-right">{a.is_active ? <Button size="sm" variant="ghost" onClick={() => toggle(a)}>Hide</Button> : <><Badge tone="brass">Hidden</Badge> <Button size="sm" variant="secondary" onClick={() => toggle(a)}>Show</Button></>}</td></tr>
          ))}</tbody></table></Panel>
      )}
    </>
  )
}
