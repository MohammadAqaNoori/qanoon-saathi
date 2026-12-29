import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Briefcase, CalendarDays, Plus } from 'lucide-react'
import { api } from '../../lib/api'
import { useAuth } from '../../auth/AuthContext'
import { fmtDate } from '../../lib/format'
import { Alert, Badge, Button, EmptyState, Input, PageHeader, Panel, Select, Spinner, cx } from '../../components/ui'

export const STATUS_TONE = { open: 'brand', stayed: 'brass', decided: 'ok', closed: 'neutral' }
const TYPES = ['criminal', 'civil', 'family', 'property', 'labour', 'other']
export const cap = (s) => s[0].toUpperCase() + s.slice(1)

function NewCase({ onCreated, onCancel }) {
  const [f, setF] = useState({ title: '', court: '', case_no: '', case_type: 'civil', parties: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setF((x) => ({ ...x, [k]: e.target.value }))
  async function submit(e) {
    e.preventDefault(); setBusy(true); setError('')
    try { onCreated(await api.post('/cases', { ...f, parties: f.parties || null })) } catch (err) { setError(err.message); setBusy(false) }
  }
  return (
    <Panel className="mb-5 p-5">
      <form onSubmit={submit} className="grid gap-4 sm:grid-cols-2">
        <div className="sm:col-span-2"><Input label="Case title" required minLength={3} value={f.title} onChange={set('title')} placeholder="e.g. Recovery of rent from tenant" /></div>
        <Input label="Court" required value={f.court} onChange={set('court')} placeholder="e.g. Civil Court, Lahore" />
        <Input label="Case number" required value={f.case_no} onChange={set('case_no')} placeholder="e.g. 123/2026" />
        <Select label="Type of case" value={f.case_type} onChange={set('case_type')}>{TYPES.map((t) => <option key={t} value={t}>{cap(t)}</option>)}</Select>
        <Input label="Parties (optional)" value={f.parties} onChange={set('parties')} placeholder="You v. Other party" />
        {error && <div className="sm:col-span-2"><Alert tone="error">{error}</Alert></div>}
        <div className="flex gap-2 sm:col-span-2"><Button type="submit" loading={busy}>Save case</Button><Button type="button" variant="ghost" onClick={onCancel}>Cancel</Button></div>
      </form>
    </Panel>
  )
}

function Calendar() {
  const [rows, setRows] = useState(null)
  useEffect(() => { api.get('/cases/calendar').then(setRows) }, [])
  const [month, setMonth] = useState(() => { const d = new Date(); return new Date(d.getFullYear(), d.getMonth(), 1) })
  const [view, setView] = useState('month')
  if (!rows) return <Spinner />
  const y = month.getFullYear(), m = month.getMonth()
  const lead = (new Date(y, m, 1).getDay() + 6) % 7, days = new Date(y, m + 1, 0).getDate()
  const key = (d) => `${y}-${String(m + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`
  const by = rows.reduce((a, h) => ((a[h.hearing_date] ||= []).push(h), a), {})
  const cells = [...Array(lead).fill(null), ...Array.from({ length: days }, (_, i) => i + 1)]
  return (<>
    <div className="mb-3 flex items-center justify-between">
      <div className="inline-flex overflow-hidden rounded-control border border-line text-sm">{[['month', 'Month'], ['list', 'List']].map(([k, l]) => <button key={k} aria-pressed={view === k} onClick={() => setView(k)} className={cx('px-3 py-1.5', view === k ? 'bg-brand text-white' : 'hover:bg-line-soft')}>{l}</button>)}</div>
      {view === 'month' && <div className="flex items-center gap-2"><Button size="sm" variant="ghost" aria-label="Previous month" onClick={() => setMonth(new Date(y, m - 1, 1))}>‹</Button><span className="w-36 text-center text-sm font-medium">{month.toLocaleDateString('en-GB', { month: 'long', year: 'numeric' })}</span><Button size="sm" variant="ghost" aria-label="Next month" onClick={() => setMonth(new Date(y, m + 1, 1))}>›</Button></div>}
    </div>
    {view === 'month' && <Panel className="mb-4 overflow-hidden"><div className="grid grid-cols-7 border-b border-line bg-paper text-center text-xs font-medium text-muted">{['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((d) => <div key={d} className="py-2">{d}</div>)}</div>
      <div className="grid grid-cols-7">{cells.map((d, i) => <div key={i} className="min-h-16 border-b border-r border-line-soft p-1 text-xs sm:min-h-20">{d && <><span className="text-muted">{d}</span>{(by[key(d)] || []).map((h) => <Link key={h.id} to={`/app/cases/${h.case_id}`} className="mt-0.5 block truncate rounded bg-brand-tint px-1 py-0.5 text-brand hover:bg-brand hover:text-white" title={h.case_title}>{h.case_title}</Link>)}</>}</div>)}</div></Panel>}
    {view === 'list' && <Panel>
      {rows.length ? (
        <ul className="divide-y divide-line-soft">
          {rows.map((h) => (
            <li key={h.id}>
              <Link to={`/app/cases/${h.case_id}`} className="flex items-center gap-4 px-5 py-3.5 hover:bg-paper">
                <div className="w-16 shrink-0 text-center"><p className="text-xs uppercase text-muted">{fmtDate(h.hearing_date + 'T12:00:00', { month: 'short' })}</p><p className="font-serif text-2xl leading-none">{new Date(h.hearing_date + 'T12:00:00').getDate()}</p></div>
                <div><p className="font-medium">{h.case_title}</p><p className="text-sm text-muted">{h.court}{h.purpose ? ` · ${h.purpose}` : ''}</p></div>
              </Link>
            </li>
          ))}
        </ul>
      ) : <EmptyState icon={CalendarDays} title="No hearings in the next 90 days">Add hearing dates to your cases and they will show here.</EmptyState>}
    </Panel>}
  </>)
}

export default function CasesHome() {
  const { user } = useAuth()
  const [cases, setCases] = useState(null)
  const [error, setError] = useState('')
  const [adding, setAdding] = useState(false)
  const [tab, setTab] = useState('cases')
  useEffect(() => { api.get('/cases').then(setCases).catch((e) => setError(e.message)) }, [])
  const citizen = user.role === 'citizen'
  return (
    <>
      <PageHeader title={citizen ? 'My cases' : 'Shared cases'} actions={citizen && !adding && <Button onClick={() => setAdding(true)}><Plus className="size-4" aria-hidden /> Add a case</Button>}>
        {citizen ? 'Keep every hearing date, order and document for your court cases in one place.' : 'Cases your clients have shared with you.'}
      </PageHeader>
      {adding && <NewCase onCancel={() => setAdding(false)} onCreated={(c) => { setCases((l) => [c, ...(l || [])]); setAdding(false) }} />}
      <div role="tablist" className="mb-5 flex gap-1 border-b border-line">
        {[['cases', 'Cases'], ['calendar', 'Upcoming hearings']].map(([k, l]) => (
          <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)} className={cx('-mb-px border-b-2 px-4 py-2.5 text-sm font-medium', tab === k ? 'border-brand text-brand' : 'border-transparent text-muted hover:text-ink')}>{l}</button>
        ))}
      </div>
      {error && <Alert tone="error">{error}</Alert>}
      {tab === 'calendar' ? <Calendar /> : !cases && !error ? <Spinner /> : cases && (
        <Panel>
          {cases.length ? (
            <ul className="divide-y divide-line-soft">
              {cases.map((c) => (
                <li key={c.id}>
                  <Link to={`/app/cases/${c.id}`} className="flex flex-wrap items-center justify-between gap-3 px-5 py-4 hover:bg-paper">
                    <div>
                      <p className="font-medium">{c.title}</p>
                      <p className="text-sm text-muted">{c.court} · {c.case_no}{c.owner ? ` · Client: ${c.owner}` : ''}</p>
                    </div>
                    <div className="flex items-center gap-3 text-sm">
                      {c.next_hearing && <span className="text-muted">Next: {fmtDate(c.next_hearing + 'T12:00:00')}</span>}
                      <Badge tone={STATUS_TONE[c.status]}>{cap(c.status)}</Badge>
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          ) : <EmptyState icon={Briefcase} title="No cases yet">{citizen ? 'Add a case to track hearings and keep its documents safe.' : 'When a client shares a case with you it will appear here.'}</EmptyState>}
        </Panel>
      )}
    </>
  )
}
