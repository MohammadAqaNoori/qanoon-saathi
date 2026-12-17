import { useEffect, useState } from 'react'
import { api } from '../../lib/api'
import { categoryLabel, LANGUAGES, PRACTICE_AREAS } from '../../lib/constants'
import { Alert, Badge, Button, Input, PageHeader, Panel, Spinner, Textarea, cx } from '../../components/ui'
import { Rating } from '../../components/Stars'

const STATUS = {
  pending: ['brass', 'Awaiting verification', 'Our team is checking your bar council details. You will appear in the directory once approved.'],
  approved: ['ok', 'Verified', 'You are listed in the lawyer directory.'],
  rejected: ['danger', 'Not approved', 'Your application was not approved. See the reason below and update your details.'],
}

const Chip = ({ on, children, ...p }) => (
  <button type="button" aria-pressed={on} className={cx('rounded-full border px-3 py-1 text-sm', on ? 'border-brand bg-brand-tint text-brand' : 'border-line hover:bg-line-soft')} {...p}>{children}</button>
)

export default function LawyerProfile() {
  const [p, setP] = useState(null)
  const [msg, setMsg] = useState(null)
  const [busy, setBusy] = useState(false)
  useEffect(() => { api.get('/lawyer/profile').then(setP).catch((e) => setMsg({ tone: 'error', text: e.message })) }, [])
  if (!p) return msg ? <Alert tone="error">{msg.text}</Alert> : <Spinner />
  const set = (k) => (e) => setP((x) => ({ ...x, [k]: e.target.value }))
  const flip = (k, v) => setP((x) => ({ ...x, [k]: x[k].includes(v) ? x[k].filter((y) => y !== v) : [...x[k], v] }))
  const [tone, label, note] = STATUS[p.status]

  async function save(e) {
    e.preventDefault(); setBusy(true); setMsg(null)
    try {
      setP(await api.put('/lawyer/profile', { city: p.city, practice_areas: p.practice_areas, languages: p.languages, experience_years: Number(p.experience_years), bio: p.bio || null, fee_note: p.fee_note || null }))
      setMsg({ tone: 'success', text: 'Profile saved.' })
    } catch (err) { setMsg({ tone: 'error', text: err.message }) } finally { setBusy(false) }
  }

  return (
    <>
      <PageHeader title="Professional profile">This is what clients see in the directory.</PageHeader>
      <div className="mb-5"><Alert tone={p.status === 'approved' ? 'success' : p.status === 'rejected' ? 'error' : 'warn'}>
        <p className="font-medium">{label}</p><p>{note}</p>{p.rejection_reason && <p className="mt-1">Reason: {p.rejection_reason}</p>}
      </Alert></div>
      <Panel className="max-w-2xl p-6">
        <form onSubmit={save} className="space-y-5">
          <div className="flex items-center justify-between text-sm">
            <span className="text-muted">{p.bar_council} · No. {p.bar_council_no}</span><Rating value={p.rating_avg} count={p.rating_count} />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <Input label="City" value={p.city} onChange={set('city')} required />
            <Input label="Years of experience" type="number" min="0" max="60" value={p.experience_years} onChange={set('experience_years')} required />
          </div>
          <fieldset><legend className="mb-2 text-sm font-medium">Practice areas</legend>
            <div className="flex flex-wrap gap-1.5">{PRACTICE_AREAS.map((a) => <Chip key={a} on={p.practice_areas.includes(a)} onClick={() => flip('practice_areas', a)}>{categoryLabel(a)}</Chip>)}</div></fieldset>
          <fieldset><legend className="mb-2 text-sm font-medium">Languages</legend>
            <div className="flex flex-wrap gap-1.5">{LANGUAGES.map((a) => <Chip key={a} on={p.languages.includes(a)} onClick={() => flip('languages', a)}>{a}</Chip>)}</div></fieldset>
          <Textarea label="About you" rows={5} maxLength={1500} value={p.bio || ''} onChange={set('bio')} hint="Your background and the kinds of matters you take on." />
          <Input label="Fees" maxLength={200} value={p.fee_note || ''} onChange={set('fee_note')} hint="For example: First consultation free, then PKR 5,000 per hour." />
          {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
          <Button type="submit" loading={busy} disabled={!p.practice_areas.length || !p.languages.length}>Save profile</Button>
        </form>
      </Panel>
    </>
  )
}
