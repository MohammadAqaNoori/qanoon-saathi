import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft, BadgeCheck, CalendarX2, MapPin } from 'lucide-react'
import { api } from '../../lib/api'
import { useAuth } from '../../auth/AuthContext'
import { categoryLabel } from '../../lib/constants'
import { dayKey, fmtDate, fmtTime, fmtWhen } from '../../lib/format'
import { Alert, Badge, Button, EmptyState, Panel, Spinner, Textarea, cx } from '../../components/ui'
import { Rating } from '../../components/Stars'

function BookingForm({ lawyer, slot, onDone, onCancel }) {
  const navigate = useNavigate()
  const [summary, setSummary] = useState('')
  const [saved, setSaved] = useState([])
  const [picked, setPicked] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => { api.get('/laws/bookmarks').then((b) => setSaved(b)).catch(() => {}) }, [])
  const toggle = (id) => setPicked((p) => (p.includes(id) ? p.filter((x) => x !== id) : p.length < 10 ? [...p, id] : p))

  async function submit(e) {
    e.preventDefault()
    setBusy(true); setError('')
    try {
      await api.post('/appointments', { slot_id: slot.id, issue_summary: summary, section_ids: picked })
      navigate('/app/appointments')
    } catch (err) {
      setError(err.message)
      if (err.status === 409 || err.status === 404) onDone()
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="mt-5 space-y-4 rounded-panel border border-brand/30 bg-brand-tint/40 p-5">
      <div>
        <p className="text-sm text-muted">Requesting</p>
        <p className="font-medium">{fmtWhen(slot.starts_at)} with {lawyer.name}</p>
      </div>
      {error && <Alert tone="error">{error}</Alert>}
      <Textarea label="What do you need help with?" rows={5} required minLength={10} maxLength={3000} value={summary} onChange={(e) => setSummary(e.target.value)}
        hint="A few sentences is enough. Only this lawyer will see it." />
      {saved.length > 0 && (
        <fieldset>
          <legend className="mb-1.5 text-sm font-medium">Attach sections you saved <span className="font-normal text-muted">(optional)</span></legend>
          <ul className="max-h-44 space-y-1 overflow-y-auto rounded-control border border-line bg-surface p-2">
            {saved.map((b) => (
              <li key={b.id}>
                <label className="flex cursor-pointer items-start gap-2.5 rounded px-2 py-1.5 text-sm hover:bg-line-soft">
                  <input type="checkbox" className="mt-1" checked={picked.includes(b.section.id)} onChange={() => toggle(b.section.id)} />
                  <span><span className="font-medium">{b.section.act} {b.section.section_no}</span> <span className="text-muted">{b.section.title}</span></span>
                </label>
              </li>
            ))}
          </ul>
        </fieldset>
      )}
      <div className="flex gap-2">
        <Button type="submit" loading={busy}>Send request</Button>
        <Button type="button" variant="ghost" onClick={onCancel}>Cancel</Button>
      </div>
      <p className="text-[13px] text-muted">The lawyer confirms or declines. You will be notified either way.</p>
    </form>
  )
}

export default function LawyerDetail() {
  const { lawyerId } = useParams()
  const { user } = useAuth()
  const [lawyer, setLawyer] = useState(null)
  const [error, setError] = useState('')
  const [day, setDay] = useState(null)
  const [slot, setSlot] = useState(null)

  const load = () => api.get(`/lawyers/${lawyerId}`).then((d) => { setLawyer(d); setSlot(null) }).catch((e) => setError(e.message))
  useEffect(() => { load() }, [lawyerId])

  const days = useMemo(() => {
    const m = new Map()
    lawyer?.slots.forEach((s) => { const k = dayKey(s.starts_at); m.set(k, [...(m.get(k) || []), s]) })
    return [...m.entries()]
  }, [lawyer])
  const activeDay = day && days.find(([k]) => k === day) ? day : days[0]?.[0]

  if (error) return <Alert tone="error">{error}</Alert>
  if (!lawyer) return <Spinner />

  return (
    <>
      <Link to="/app/lawyers" className="mb-4 inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink"><ArrowLeft className="size-4" aria-hidden /> All lawyers</Link>
      <div className="grid gap-6 lg:grid-cols-[1fr_380px]">
        <div className="space-y-5">
          <Panel className="p-6">
            <h1 className="!text-[1.75rem]">{lawyer.name}</h1>
            <p className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-muted">
              <span className="inline-flex items-center gap-1"><MapPin className="size-3.5" aria-hidden /> {lawyer.city}</span>
              <span>{lawyer.experience_years} years’ experience</span>
              <span className="inline-flex items-center gap-1"><BadgeCheck className="size-4 text-ok" aria-hidden /> {lawyer.bar_council}</span>
            </p>
            <div className="mt-3"><Rating value={lawyer.rating_avg} count={lawyer.rating_count} /></div>
            <div className="mt-4 flex flex-wrap gap-1.5">{lawyer.practice_areas.map((a) => <Badge key={a} tone="brand">{categoryLabel(a)}</Badge>)}</div>
            {lawyer.bio && <p className="mt-5 whitespace-pre-line leading-relaxed">{lawyer.bio}</p>}
            <dl className="mt-5 grid gap-3 border-t border-line-soft pt-4 text-sm sm:grid-cols-2">
              <div><dt className="text-muted">Languages</dt><dd className="font-medium">{lawyer.languages.join(', ')}</dd></div>
              {lawyer.fee_note && <div><dt className="text-muted">Fees</dt><dd className="font-medium">{lawyer.fee_note}</dd></div>}
            </dl>
          </Panel>
          <Panel className="p-6">
            <h2 className="!font-sans !text-base !font-semibold !tracking-normal">Reviews</h2>
            {lawyer.reviews.length ? (
              <ul className="mt-3 divide-y divide-line-soft">
                {lawyer.reviews.map((r, i) => (
                  <li key={i} className="py-3">
                    <div className="flex items-center justify-between"><Rating value={r.rating} count={1} /><span className="text-xs text-muted">{fmtDate(r.created_at)}</span></div>
                    {r.comment && <p className="mt-1 text-sm">{r.comment}</p>}
                    <p className="mt-0.5 text-xs text-muted">{r.author}</p>
                  </li>
                ))}
              </ul>
            ) : <p className="mt-2 text-sm text-muted">Reviews appear after a client completes a consultation.</p>}
          </Panel>
        </div>

        <aside>
          <Panel className="p-5 lg:sticky lg:top-20">
            <h2 className="!font-sans !text-base !font-semibold !tracking-normal">Book a consultation</h2>
            {user.role !== 'citizen' ? (
              <p className="mt-2 text-sm text-muted">Only citizen accounts can book appointments.</p>
            ) : !days.length ? (
              <EmptyState icon={CalendarX2} title="No open slots">This lawyer hasn’t published times for the coming weeks.</EmptyState>
            ) : (
              <>
                <div className="mt-3 flex gap-1.5 overflow-x-auto pb-1" role="tablist" aria-label="Choose a day">
                  {days.map(([k, list]) => (
                    <button key={k} role="tab" aria-selected={k === activeDay} onClick={() => { setDay(k); setSlot(null) }}
                      className={cx('shrink-0 rounded-control border px-3 py-1.5 text-sm', k === activeDay ? 'border-brand bg-brand-tint text-brand' : 'border-line hover:bg-line-soft')}>
                      <span className="block font-medium">{fmtDate(list[0].starts_at, { weekday: 'short', day: 'numeric', month: 'short' })}</span>
                    </button>
                  ))}
                </div>
                <div className="mt-3 grid grid-cols-3 gap-2">
                  {days.find(([k]) => k === activeDay)[1].map((s) => (
                    <button key={s.id} onClick={() => setSlot(s)} aria-pressed={slot?.id === s.id}
                      className={cx('rounded-control border py-2 text-sm', slot?.id === s.id ? 'border-brand bg-brand text-white' : 'border-line hover:border-brand/50')}>{fmtTime(s.starts_at)}</button>
                  ))}
                </div>
                {slot && <BookingForm lawyer={lawyer} slot={slot} onDone={load} onCancel={() => setSlot(null)} />}
              </>
            )}
          </Panel>
        </aside>
      </div>
    </>
  )
}
