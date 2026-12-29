import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { FolderOpen, Gavel, Plus, Search, Trash2 } from 'lucide-react'
import { api } from '../../lib/api'
import { Alert, Badge, Button, EmptyState, Input, PageHeader, Panel, Select, Spinner, cx } from '../../components/ui'

import { Highlight } from '../laws/shared'

export function Snippet({ html }) {
  return <p className="mt-1.5 text-sm text-ink/80"><Highlight text={html} /></p>
}

function Library() {
  const [f, setF] = useState({ q: '', mode: 'keyword', court: '', year_from: '', year_to: '' })
  const [meta, setMeta] = useState(null)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const set = (k) => (e) => setF((x) => ({ ...x, [k]: e.target.value }))
  useEffect(() => { api.get('/judgments/filters').then(setMeta).catch(() => {}) }, [])
  useEffect(() => {
    const q = new URLSearchParams(Object.entries(f).filter(([, v]) => v !== ''))
    const t = setTimeout(() => api.get(`/judgments?${q}`).then((d) => { setData(d); setError('') }).catch((e) => setError(e.message)), 300)
    return () => clearTimeout(t)
  }, [f])
  return (
    <>
      <Panel className="mb-5 grid gap-4 p-5 sm:grid-cols-2 lg:grid-cols-[2fr_1fr_100px_100px]">
        <div>
          <Input label={f.mode === 'situation' ? 'Describe your situation' : 'Search by topic, citation or judge'} placeholder={f.mode === 'situation' ? 'e.g. my landlord evicted me without notice' : 'e.g. pre-arrest bail, PLD 2019, Justice name'} value={f.q} onChange={set('q')} />
          <label className="mt-1.5 flex items-center gap-2 text-xs text-muted"><input type="checkbox" checked={f.mode === 'situation'} onChange={(e) => setF((x) => ({ ...x, mode: e.target.checked ? 'situation' : 'keyword' }))} /> Find similar cases from a plain-words description</label>
        </div>
        <Select label="Court" value={f.court} onChange={set('court')}><option value="">All courts</option>{meta?.courts.map((c) => <option key={c}>{c}</option>)}</Select>
        <Input label="From year" type="number" value={f.year_from} onChange={set('year_from')} />
        <Input label="To year" type="number" value={f.year_to} onChange={set('year_to')} />
      </Panel>
      {error && <Alert tone="error">{error}</Alert>}
      {!data && !error && <Spinner />}
      {data && (data.results.length ? (
        <Panel><ul className="divide-y divide-line-soft">
          {data.results.map((j) => (
            <li key={j.id}><Link to={`/app/judgments/${j.id}`} className="block px-5 py-4 hover:bg-paper">
              <div className="flex flex-wrap items-center gap-2"><span className="font-medium">{j.title}</span><Badge tone="brand">{j.court}</Badge><span className="text-sm text-muted">{j.citation}</span></div>
              {j.snippet ? <Snippet html={j.snippet} /> : j.principle && <p className="mt-1.5 line-clamp-2 text-sm text-ink/80">{j.principle}</p>}
            </Link></li>
          ))}
        </ul></Panel>
      ) : <Panel><EmptyState icon={Search} title="No judgments found">{data.total === 0 ? 'The library is empty. An administrator can add judgments.' : 'Try fewer words or remove a filter.'}</EmptyState></Panel>)}
    </>
  )
}

function Folders() {
  const [list, setList] = useState(null)
  const [name, setName] = useState('')
  const [error, setError] = useState('')
  const [open, setOpen] = useState(null)
  const load = () => api.get('/folders').then(setList).catch((e) => setError(e.message))
  useEffect(() => { load() }, [])
  async function create(e) {
    e.preventDefault(); setError('')
    try { await api.post('/folders', { name }); setName(''); load() } catch (err) { setError(err.message) }
  }
  async function del(f) { if (window.confirm(`Delete “${f.name}” and its notes?`)) { await api.del(`/folders/${f.id}`); setOpen(null); load() } }
  async function show(f) { setOpen(open?.id === f.id ? null : { id: f.id, loading: true }); if (open?.id !== f.id) setOpen(await api.get(`/folders/${f.id}`)) }
  async function removeItem(folder, item) { await api.del(`/folders/${folder.id}/items/${item.id}`); setOpen(await api.get(`/folders/${folder.id}`)); load() }
  async function saveNote(folder, item, note) { await api.patch(`/folders/${folder.id}/items/${item.id}`, { note }) }
  if (!list) return <Spinner />
  return (
    <div className="space-y-5">
      <form onSubmit={create} className="flex max-w-md items-end gap-2"><div className="flex-1"><Input label="New folder" required maxLength={80} value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Bail applications" /></div><Button type="submit"><Plus className="size-4" aria-hidden /> Create</Button></form>
      {error && <Alert tone="error">{error}</Alert>}
      <Panel>
        {list.length ? <ul className="divide-y divide-line-soft">{list.map((f) => (
          <li key={f.id}>
            <div className="flex items-center gap-3 px-5 py-3.5">
              <button onClick={() => show(f)} className="flex flex-1 items-center gap-3 text-left" aria-expanded={open?.id === f.id}><FolderOpen className="size-5 text-brand" aria-hidden /><span className="font-medium">{f.name}</span><span className="text-sm text-muted">{f.count} saved</span></button>
              <Button size="sm" variant="ghost" aria-label={`Delete ${f.name}`} onClick={() => del(f)}><Trash2 className="size-4" /></Button>
            </div>
            {open?.id === f.id && !open.loading && (
              <ul className="space-y-3 border-t border-line-soft bg-paper px-5 py-4">
                {open.items.length ? open.items.map((i) => (
                  <li key={i.id} className="rounded-control border border-line bg-surface p-3.5">
                    <div className="flex items-start justify-between gap-2"><Link to={`/app/judgments/${i.judgment.id}`} className="font-medium hover:text-brand">{i.judgment.title}</Link><Button size="sm" variant="ghost" onClick={() => removeItem(open, i)}>Remove</Button></div>
                    <p className="text-xs text-muted">{i.judgment.citation}</p>
                    <label className="mt-2 block text-sm"><span className="sr-only">Note</span><textarea defaultValue={i.note || ''} maxLength={3000} rows={2} placeholder="Your note" onBlur={(e) => e.target.value !== (i.note || '') && saveNote(open, i, e.target.value)} className="w-full rounded-control border border-line px-3 py-2 text-sm focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20" /></label>
                  </li>
                )) : <li className="text-sm text-muted">Nothing saved yet. Open a judgment and choose “Save to folder”.</li>}
              </ul>
            )}
          </li>
        ))}</ul> : <EmptyState icon={FolderOpen} title="No folders yet">Group judgments by topic and keep your own notes on each.</EmptyState>}
      </Panel>
    </div>
  )
}

export default function JudgmentsHome() {
  const [params, setParams] = useSearchParams()
  const tab = params.get('tab') || 'library'
  return (
    <>
      <PageHeader image="judgments-banner" dark title="Judgments">Search reported decisions, see which sections they apply, and keep your own research notes.</PageHeader>
      <div role="tablist" className="mb-5 flex gap-1 border-b border-line">
        {[['library', 'Library'], ['folders', 'My folders']].map(([k, l]) => (
          <button key={k} role="tab" aria-selected={tab === k} onClick={() => setParams({ tab: k })} className={cx('-mb-px border-b-2 px-4 py-2.5 text-sm font-medium', tab === k ? 'border-brand text-brand' : 'border-transparent text-muted hover:text-ink')}>{l}</button>
        ))}
      </div>
      {tab === 'library' ? <Library /> : <Folders />}
    </>
  )
}
