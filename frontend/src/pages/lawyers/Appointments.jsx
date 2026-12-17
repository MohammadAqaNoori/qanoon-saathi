import { useEffect, useState } from 'react'
import { CalendarClock, Paperclip } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api } from '../../lib/api'
import { useAuth } from '../../auth/AuthContext'
import { fmtWhen } from '../../lib/format'
import { Alert, Badge, Button, EmptyState, PageHeader, Panel, Select, Spinner, Textarea } from '../../components/ui'
import { Rating, StarPicker } from '../../components/Stars'

const TONE = { pending: 'brass', confirmed: 'ok', declined: 'danger', cancelled: 'neutral', completed: 'brand' }
const TABS = [['upcoming', 'Active'], ['past', 'Past']]

function ReviewForm({ appt, onSaved }) {
  const [rating, setRating] = useState(0)
  const [comment, setComment] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit(e) {
    e.preventDefault()
    if (!rating) return setError('Choose a star rating first.')
    setBusy(true); setError('')
    try { await api.post(`/appointments/${appt.id}/review`, { rating, comment: comment || null }); onSaved({ rating, comment }) } catch (err) { setError(err.message); setBusy(false) }
  }
  return (
    <form onSubmit={submit} className="mt-3 space-y-3 rounded-control bg-paper p-4">
      <p className="text-sm font-medium">How was your consultation?</p>
      <StarPicker value={rating} onChange={setRating} />
      <Textarea label="Comment (optional)" rows={2} maxLength={1000} value={comment} onChange={(e) => setComment(e.target.value)} />
      {error && <Alert tone="error">{error}</Alert>}
      <Button size="sm" type="submit" loading={busy}>Submit review</Button>
    </form>
  )
}

function Card({ a, onChange, myslots }) {
  const [note, setNote] = useState('')
  const [moving, setMoving] = useState(false)
  const [newSlot, setNewSlot] = useState('')
  const [reviewing, setReviewing] = useState(false)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const isLawyer = a.as === 'lawyer'

  async function act(action, extra = {}) {
    if (action === 'cancel' && !window.confirm('Cancel this appointment?')) return
    setBusy(action); setError('')
    try { onChange(await api.patch(`/appointments/${a.id}`, { action, note: note || null, ...extra })); setMoving(false) } catch (e) { setError(e.message) } finally { setBusy('') }
  }
  const future = myslots?.filter((s) => !s.booked && new Date(s.starts_at) > new Date()) || []

  return (
    <li className="px-5 py-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="font-medium">{fmtWhen(a.starts_at)}</p>
          <p className="text-sm text-muted">{isLawyer ? 'Client' : 'Lawyer'}: {a.with.name}</p>
        </div>
        <Badge tone={TONE[a.status]}>{a.status[0].toUpperCase() + a.status.slice(1)}</Badge>
      </div>
      <p className="mt-3 whitespace-pre-line text-sm">{a.issue_summary}</p>
      {a.shared_sections?.length > 0 && (
        <p className="mt-2 flex flex-wrap items-center gap-1.5 text-sm text-muted"><Paperclip className="size-3.5" aria-hidden />
          {a.shared_sections.map((s) => <Link key={s.id} to={`/app/laws/sections/${s.id}`} className="rounded bg-line-soft px-1.5 py-0.5 text-xs text-ink hover:bg-brand-tint hover:text-brand">{s.label}</Link>)}
        </p>
      )}
      {a.lawyer_note && <p className="mt-2 rounded-control bg-paper px-3 py-2 text-sm"><span className="text-muted">Lawyer’s note: </span>{a.lawyer_note}</p>}
      {a.review && <div className="mt-2 flex items-center gap-2 text-sm"><Rating value={a.review.rating} count={1} />{a.review.comment && <span className="text-muted">“{a.review.comment}”</span>}</div>}
      {error && <div className="mt-3"><Alert tone="error">{error}</Alert></div>}

      <div className="mt-3 flex flex-wrap gap-2">
        {isLawyer && a.status === 'pending' && <><Button size="sm" loading={busy === 'confirm'} onClick={() => act('confirm')}>Accept</Button><Button size="sm" variant="secondary" loading={busy === 'decline'} onClick={() => act('decline')}>Decline</Button></>}
        {isLawyer && ['pending', 'confirmed'].includes(a.status) && <Button size="sm" variant="secondary" onClick={() => setMoving((m) => !m)}>Reschedule</Button>}
        {isLawyer && a.status === 'confirmed' && new Date(a.starts_at) < new Date() && <Button size="sm" loading={busy === 'complete'} onClick={() => act('complete')}>Mark completed</Button>}
        {((isLawyer && a.status === 'confirmed') || (!isLawyer && ['pending', 'confirmed'].includes(a.status))) && <Button size="sm" variant="ghost" loading={busy === 'cancel'} onClick={() => act('cancel')}>Cancel</Button>}
        {!isLawyer && a.status === 'completed' && !a.review && <Button size="sm" variant="secondary" onClick={() => setReviewing(true)}>Leave a review</Button>}
      </div>
      {isLawyer && ['pending', 'confirmed'].includes(a.status) && (
        <div className="mt-3 max-w-md"><Textarea label="Note to client (optional)" rows={2} maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} /></div>
      )}
      {moving && (
        <div className="mt-3 flex max-w-md items-end gap-2">
          <div className="flex-1"><Select label="Move to" value={newSlot} onChange={(e) => setNewSlot(e.target.value)}><option value="">Choose a free slot</option>{future.map((s) => <option key={s.id} value={s.id}>{fmtWhen(s.starts_at)}</option>)}</Select></div>
          <Button size="sm" disabled={!newSlot} loading={busy === 'reschedule'} onClick={() => act('reschedule', { new_slot_id: newSlot })}>Move</Button>
        </div>
      )}
      {reviewing && <ReviewForm appt={a} onSaved={(rv) => { onChange({ ...a, review: rv }); setReviewing(false) }} />}
    </li>
  )
}

export default function Appointments() {
  const { user } = useAuth()
  const [list, setList] = useState(null)
  const [slots, setSlots] = useState(null)
  const [tab, setTab] = useState('upcoming')
  const [error, setError] = useState('')

  useEffect(() => {
    api.get('/appointments').then(setList).catch((e) => setError(e.message))
    if (user.role === 'lawyer') api.get('/lawyer/slots').then(setSlots).catch(() => {})
  }, [user.role])

  const replace = (n) => setList((l) => l.map((x) => (x.id === n.id ? { ...x, ...n } : x)))
  const active = (a) => ['pending', 'confirmed'].includes(a.status)
  const shown = list?.filter((a) => (tab === 'upcoming' ? active(a) : !active(a)))
  const sorted = tab === 'upcoming' ? shown?.slice().reverse() : shown

  return (
    <>
      <PageHeader title="Appointments" actions={user.role === 'citizen' && <Button as={Link} to="/app/lawyers" variant="secondary">Find a lawyer</Button>}>
        {user.role === 'lawyer' ? 'Requests from clients and your confirmed consultations.' : 'Your consultation requests and history.'}
      </PageHeader>
      <div role="tablist" className="mb-5 flex gap-1 border-b border-line">
        {TABS.map(([k, l]) => (
          <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)}
            className={`-mb-px border-b-2 px-4 py-2.5 text-sm font-medium ${tab === k ? 'border-brand text-brand' : 'border-transparent text-muted hover:text-ink'}`}>{l}</button>
        ))}
      </div>
      {error && <Alert tone="error">{error}</Alert>}
      {!list && !error && <Spinner />}
      {list && <Panel>{sorted.length ? <ul className="divide-y divide-line-soft">{sorted.map((a) => <Card key={a.id} a={a} onChange={replace} myslots={slots} />)}</ul>
        : <EmptyState icon={CalendarClock} title={tab === 'upcoming' ? 'Nothing scheduled' : 'No past appointments'}>{user.role === 'citizen' ? 'Book a consultation from a lawyer’s profile.' : 'Requests will show up here.'}</EmptyState>}</Panel>}
    </>
  )
}
