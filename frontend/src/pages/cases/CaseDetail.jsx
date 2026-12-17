import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft, CalendarPlus, Download, FileText, Lock, Paperclip, Pencil, Trash2, UserPlus, X } from 'lucide-react'
import { api, download } from '../../lib/api'
import { fmtDate } from '../../lib/format'
import { Alert, Badge, Button, Input, Panel, Select, Spinner, Textarea, cx } from '../../components/ui'
import { STATUS_TONE, cap } from './CasesHome'

const day = (d) => fmtDate(d + 'T12:00:00', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' })
const size = (b) => (b > 1048576 ? `${(b / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(b / 1024))} KB`)
const H2 = ({ children, right }) => <div className="mb-3 flex items-center justify-between"><h2 className="!font-sans !text-base !font-semibold !tracking-normal">{children}</h2>{right}</div>

function HearingForm({ initial, onSave, onCancel }) {
  const [f, setF] = useState({ hearing_date: '', purpose: '', outcome: '', notes: '', ...initial })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const set = (k) => (e) => setF((x) => ({ ...x, [k]: e.target.value }))
  async function submit(e) {
    e.preventDefault(); setBusy(true); setError('')
    try { await onSave({ hearing_date: f.hearing_date, purpose: f.purpose || null, outcome: f.outcome || null, notes: f.notes || null }) } catch (err) { setError(err.message); setBusy(false) }
  }
  return (
    <form onSubmit={submit} className="space-y-3 rounded-control border border-brand/30 bg-brand-tint/30 p-4">
      <div className="grid gap-3 sm:grid-cols-2">
        <Input type="date" label="Date" required value={f.hearing_date} onChange={set('hearing_date')} />
        <Input label="Purpose" maxLength={300} value={f.purpose || ''} onChange={set('purpose')} placeholder="e.g. Framing of issues" />
      </div>
      <Input label="What happened (outcome)" maxLength={1000} value={f.outcome || ''} onChange={set('outcome')} hint="Fill this in after the hearing, e.g. Adjourned to next date." />
      <Textarea label="Notes" rows={2} maxLength={3000} value={f.notes || ''} onChange={set('notes')} />
      {error && <Alert tone="error">{error}</Alert>}
      <div className="flex gap-2"><Button size="sm" type="submit" loading={busy}>Save hearing</Button><Button size="sm" type="button" variant="ghost" onClick={onCancel}>Cancel</Button></div>
    </form>
  )
}

function SharePanel({ c, reload }) {
  const [lawyers, setLawyers] = useState(null)
  const [pick, setPick] = useState('')
  const [edit, setEdit] = useState(false)
  const [error, setError] = useState('')
  useEffect(() => { api.get('/lawyers?limit=50&sort=name').then((d) => setLawyers(d.results)) }, [])
  async function add() {
    setError('')
    try { await api.post(`/cases/${c.id}/shares`, { lawyer_id: pick, can_edit: edit }); setPick(''); reload() } catch (e) { setError(e.message) }
  }
  async function revoke(s) { try { await api.del(`/cases/${c.id}/shares/${s.id}`); reload() } catch (e) { setError(e.message) } }
  return (
    <Panel className="p-5">
      <H2>Share with a lawyer</H2>
      {c.shares.length > 0 && (
        <ul className="mb-4 divide-y divide-line-soft text-sm">
          {c.shares.map((s) => (
            <li key={s.id} className="flex items-center justify-between py-2"><span>{s.name} <Badge tone={s.can_edit ? 'brass' : 'neutral'}>{s.can_edit ? 'Can update' : 'Read only'}</Badge></span>
              <Button size="sm" variant="ghost" onClick={() => revoke(s)}>Revoke</Button></li>
          ))}
        </ul>
      )}
      {error && <div className="mb-3"><Alert tone="error">{error}</Alert></div>}
      <div className="space-y-3">
        <Select label="Lawyer" value={pick} onChange={(e) => setPick(e.target.value)}><option value="">Choose a verified lawyer</option>{lawyers?.map((l) => <option key={l.id} value={l.id}>{l.name} — {l.city}</option>)}</Select>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={edit} onChange={(e) => setEdit(e.target.checked)} /> Allow them to add hearings and files</label>
        <Button size="sm" disabled={!pick} onClick={add}><UserPlus className="size-4" aria-hidden /> Share</Button>
        <p className="text-[13px] text-muted">They will see this case’s details, hearings and files. You can revoke access at any time.</p>
      </div>
    </Panel>
  )
}

export default function CaseDetail() {
  const { caseId } = useParams()
  const navigate = useNavigate()
  const [c, setC] = useState(null)
  const [error, setError] = useState('')
  const [form, setForm] = useState(null) // null | 'new' | hearing
  const [busy, setBusy] = useState(false)
  const input = useRef(null)
  const load = useCallback(() => api.get(`/cases/${caseId}`).then(setC).catch((e) => setError(e.message)), [caseId])
  useEffect(() => { load() }, [load])

  if (error && !c) return <Alert tone="error">{error}</Alert>
  if (!c) return <Spinner />
  const owner = c.access === 'owner'
  const readOnly = c.access === 'viewer'

  const [hearingFor, setHearingFor] = useState('')
  async function upload(file) {
    if (!file) return
    setBusy(true); setError('')
    const fd = new FormData(); fd.append('file', file); if (hearingFor) fd.append('hearing_id', hearingFor)
    try { await api.upload(`/cases/${c.id}/files`, fd); await load() } catch (e) { setError(e.message) } finally { setBusy(false); if (input.current) input.current.value = '' }
  }
  async function remove(path, label, after = load) {
    if (!window.confirm(label)) return
    try { await api.del(path); await after() } catch (e) { setError(e.message) }
  }
  async function setStatus(status) { try { await api.patch(`/cases/${c.id}`, { status }); load() } catch (e) { setError(e.message) } }
  const saveHearing = (h) => async (body) => { await (h?.id ? api.patch(`/cases/${c.id}/hearings/${h.id}`, body) : api.post(`/cases/${c.id}/hearings`, body)); setForm(null); await load() }
  const today = new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Karachi' })

  return (
    <>
      <Link to="/app/cases" className="mb-4 inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink"><ArrowLeft className="size-4" aria-hidden /> All cases</Link>
      <header className="mb-6 flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="!text-[1.75rem]">{c.title}</h1>
          <p className="mt-1 text-muted">{c.court} · Case no. {c.case_no} · {cap(c.case_type)}{c.parties ? ` · ${c.parties}` : ''}</p>
          {c.owner && <p className="mt-1 text-sm text-muted">Client: {c.owner}</p>}
        </div>
        <div className="flex items-center gap-2">
          {readOnly && <Badge tone="neutral"><Lock className="mr-1 size-3" aria-hidden />Read only</Badge>}
          {readOnly ? <Badge tone={STATUS_TONE[c.status]}>{cap(c.status)}</Badge> : (
            <Select aria-label="Case status" value={c.status} onChange={(e) => setStatus(e.target.value)}>{['open', 'stayed', 'decided', 'closed'].map((s) => <option key={s} value={s}>{cap(s)}</option>)}</Select>
          )}
        </div>
      </header>
      {error && <div className="mb-4"><Alert tone="error">{error}</Alert></div>}

      <div className="grid gap-6 lg:grid-cols-[1fr_360px]">
        <div className="space-y-6">
          <Panel className="p-5">
            <H2 right={!readOnly && !form && <Button size="sm" variant="secondary" onClick={() => setForm('new')}><CalendarPlus className="size-4" aria-hidden /> Add hearing</Button>}>Hearings</H2>
            {form === 'new' && <div className="mb-4"><HearingForm onSave={saveHearing()} onCancel={() => setForm(null)} /></div>}
            {c.hearings.length ? (
              <ol className="relative space-y-4 border-l border-line pl-6">
                {c.hearings.map((h) => (
                  <li key={h.id} className="relative">
                    <span className={cx('absolute -left-[29px] top-1.5 size-2.5 rounded-full border-2 border-surface', h.hearing_date >= today ? 'bg-brass' : 'bg-brand')} />
                    {form?.id === h.id ? <HearingForm initial={h} onSave={saveHearing(h)} onCancel={() => setForm(null)} /> : (
                      <>
                        <div className="flex items-start justify-between gap-2">
                          <p className="font-medium">{day(h.hearing_date)} {h.hearing_date >= today && <Badge tone="brass">Upcoming</Badge>}</p>
                          {!readOnly && <span className="flex"><Button size="sm" variant="ghost" aria-label="Edit hearing" onClick={() => setForm(h)}><Pencil className="size-4" /></Button>
                            <Button size="sm" variant="ghost" aria-label="Delete hearing" onClick={() => remove(`/cases/${c.id}/hearings/${h.id}`, 'Delete this hearing?')}><Trash2 className="size-4" /></Button></span>}
                        </div>
                        {h.purpose && <p className="text-sm text-muted">{h.purpose}</p>}
                        {h.outcome && <p className="mt-1 text-sm"><span className="text-muted">Outcome: </span>{h.outcome}</p>}
                        {h.notes && <p className="mt-1 whitespace-pre-line text-sm text-ink/80">{h.notes}</p>}
                      </>
                    )}
                  </li>
                ))}
              </ol>
            ) : !form && <p className="text-sm text-muted">No hearings recorded. Add the next date from your court order so we can remind you the day before.</p>}
          </Panel>

          <Panel className="p-5">
            <H2 right={!readOnly && <>{c.hearings.length > 0 && <select value={hearingFor} onChange={(e) => setHearingFor(e.target.value)} aria-label="Attach to hearing" className="mr-2 rounded-control border border-line bg-surface px-2 py-1.5 text-sm"><option value="">No specific hearing</option>{c.hearings.map((h) => <option key={h.id} value={h.id}>{h.hearing_date}</option>)}</select>}<input ref={input} type="file" accept=".pdf,.png,.jpg,.jpeg,.docx" className="sr-only" aria-label="Choose a file" onChange={(e) => upload(e.target.files[0])} />
              <Button size="sm" variant="secondary" loading={busy} onClick={() => input.current.click()}><Paperclip className="size-4" aria-hidden /> Upload</Button></>}>Documents</H2>
            {c.files.length ? (
              <ul className="divide-y divide-line-soft">
                {c.files.map((f) => (
                  <li key={f.id} className="flex items-center gap-3 py-2.5">
                    <FileText className="size-5 shrink-0 text-muted" aria-hidden />
                    <div className="min-w-0 flex-1"><p className="truncate text-sm font-medium">{f.name}</p><p className="text-xs text-muted">{size(f.size)} · {fmtDate(f.created_at)}</p></div>
                    <Button size="sm" variant="ghost" aria-label={`Download ${f.name}`} onClick={() => download(`/cases/${c.id}/files/${f.id}`, f.name).catch((e) => setError(e.message))}><Download className="size-4" /></Button>
                    {!readOnly && <Button size="sm" variant="ghost" aria-label={`Delete ${f.name}`} onClick={() => remove(`/cases/${c.id}/files/${f.id}`, `Delete “${f.name}”?`)}><Trash2 className="size-4" /></Button>}
                  </li>
                ))}
              </ul>
            ) : <p className="text-sm text-muted">Orders, plaints, receipts and photos. PDF, image or Word, up to 10 MB each.</p>}
          </Panel>
        </div>

        <aside className="space-y-6">
          <Panel className="p-5">
            <H2>What usually happens next</H2>
            {c.guidance.note && <div className="mb-3"><Alert tone="warn">{c.guidance.note}</Alert></div>}
            <ol className="space-y-3">
              {c.guidance.stages.map((s, i) => (
                <li key={s.title} className={cx('flex gap-3 text-sm', i === c.guidance.likely_stage ? '' : 'opacity-70')}>
                  <span className={cx('mt-0.5 grid size-5 shrink-0 place-items-center rounded-full text-[11px] font-semibold', i === c.guidance.likely_stage ? 'bg-brand text-white' : 'bg-line-soft text-muted')}>{i + 1}</span>
                  <span><span className="block font-medium">{s.title}{i === c.guidance.likely_stage && <span className="ml-1.5 text-xs font-normal text-brand">likely here</span>}</span>{i === c.guidance.likely_stage && <span className="text-muted">{s.detail}</span>}</span>
                </li>
              ))}
            </ol>
            <p className="mt-4 text-[13px] text-muted">{c.guidance.caveat}</p>
          </Panel>
          {owner && <SharePanel c={c} reload={load} />}
          {owner && <Button variant="danger" size="sm" onClick={() => remove(`/cases/${c.id}`, 'Delete this case with all its hearings and files? This can’t be undone.', () => navigate('/app/cases'))}><Trash2 className="size-4" aria-hidden /> Delete case</Button>}
        </aside>
      </div>
    </>
  )
}
