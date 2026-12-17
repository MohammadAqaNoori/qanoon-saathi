import { useEffect, useMemo, useState } from 'react'
import { CalendarDays, Trash2 } from 'lucide-react'
import { api } from '../../lib/api'
import { dayKey, fmtDate, fmtTime } from '../../lib/format'
import { Alert, Badge, Button, EmptyState, Input, PageHeader, Panel, Select, Spinner, cx } from '../../components/ui'

const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
const iso = (d) => d.toISOString().slice(0, 10)

export default function Availability() {
  const tomorrow = new Date(Date.now() + 86400000)
  const [f, setF] = useState({ start_date: iso(tomorrow), end_date: iso(new Date(Date.now() + 14 * 86400000)), weekdays: [0, 1, 2, 3, 4], start_time: '10:00', end_time: '13:00', slot_minutes: 30 })
  const [slots, setSlots] = useState(null)
  const [msg, setMsg] = useState(null)
  const [busy, setBusy] = useState(false)
  const load = () => api.get('/lawyer/slots').then(setSlots).catch((e) => setMsg({ tone: 'error', text: e.message }))
  useEffect(() => { load() }, [])
  const set = (k) => (e) => setF((x) => ({ ...x, [k]: e.target.value }))
  const toggle = (d) => setF((x) => ({ ...x, weekdays: x.weekdays.includes(d) ? x.weekdays.filter((y) => y !== d) : [...x.weekdays, d] }))

  async function create(e) {
    e.preventDefault()
    setBusy(true); setMsg(null)
    try {
      const r = await api.post('/lawyer/slots', { ...f, slot_minutes: Number(f.slot_minutes) })
      setMsg({ tone: 'success', text: r.created === r.requested ? `Added ${r.created} slots.` : `Added ${r.created} new slots (${r.requested - r.created} already existed).` })
      load()
    } catch (err) { setMsg({ tone: 'error', text: err.message }) } finally { setBusy(false) }
  }
  async function remove(s) {
    try { await api.del(`/lawyer/slots/${s.id}`); setSlots((l) => l.filter((x) => x.id !== s.id)) } catch (err) { setMsg({ tone: 'error', text: err.message }) }
  }

  const grouped = useMemo(() => {
    const m = new Map()
    slots?.forEach((s) => { const k = dayKey(s.starts_at); m.set(k, [...(m.get(k) || []), s]) })
    return [...m.entries()]
  }, [slots])

  return (
    <>
      <PageHeader title="Availability">Publish the times clients can book. Times are in Pakistan Standard Time.</PageHeader>
      <div className="grid gap-6 lg:grid-cols-[360px_1fr]">
        <Panel className="h-fit p-5">
          <form onSubmit={create} className="space-y-4">
            <h2 className="!font-sans !text-base !font-semibold !tracking-normal">Add weekly slots</h2>
            <div className="grid grid-cols-2 gap-3">
              <Input type="date" label="From" value={f.start_date} onChange={set('start_date')} required />
              <Input type="date" label="Until" value={f.end_date} onChange={set('end_date')} required />
            </div>
            <fieldset>
              <legend className="mb-1.5 text-sm font-medium">Days</legend>
              <div className="flex flex-wrap gap-1.5">
                {DAYS.map((d, i) => (
                  <button type="button" key={d} aria-pressed={f.weekdays.includes(i)} onClick={() => toggle(i)}
                    className={cx('h-9 w-12 rounded-control border text-sm', f.weekdays.includes(i) ? 'border-brand bg-brand-tint font-medium text-brand' : 'border-line hover:bg-line-soft')}>{d}</button>
                ))}
              </div>
            </fieldset>
            <div className="grid grid-cols-2 gap-3">
              <Input type="time" label="Start" value={f.start_time} onChange={set('start_time')} required />
              <Input type="time" label="End" value={f.end_time} onChange={set('end_time')} required />
            </div>
            <Select label="Length of each slot" value={f.slot_minutes} onChange={set('slot_minutes')}>
              {[15, 30, 45, 60, 90].map((m) => <option key={m} value={m}>{m} minutes</option>)}
            </Select>
            {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
            <Button type="submit" loading={busy} disabled={!f.weekdays.length}>Add slots</Button>
          </form>
        </Panel>

        <Panel>
          {!slots ? <Spinner /> : grouped.length ? (
            <div className="divide-y divide-line-soft">
              {grouped.map(([k, list]) => (
                <div key={k} className="px-5 py-4">
                  <p className="mb-2 text-sm font-medium">{fmtDate(list[0].starts_at, { weekday: 'long', day: 'numeric', month: 'long' })}</p>
                  <ul className="flex flex-wrap gap-2">
                    {list.map((s) => (
                      <li key={s.id} className={cx('flex items-center gap-1.5 rounded-control border px-2.5 py-1.5 text-sm', s.booked ? 'border-brass/30 bg-brass-tint' : 'border-line')}>
                        {fmtTime(s.starts_at)}
                        {s.booked ? <Badge tone="brass">Booked</Badge> : <button onClick={() => remove(s)} aria-label={`Remove ${fmtTime(s.starts_at)} slot`} className="text-muted hover:text-danger"><Trash2 className="size-3.5" /></button>}
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          ) : <EmptyState icon={CalendarDays} title="No upcoming slots">Use the form to publish your first week of availability.</EmptyState>}
        </Panel>
      </div>
    </>
  )
}
