import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { api } from '../../lib/api'
import { useAuth } from '../../auth/AuthContext'
import { Alert, Button, Input, PageHeader, Panel, Spinner, Textarea, cx } from '../../components/ui'
import { Recommendation } from './Shared'

export default function ComplaintWizard() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const [cats, setCats] = useState(null)
  const [cat, setCat] = useState(null)
  const [answers, setAnswers] = useState({})
  const [rec, setRec] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [form, setForm] = useState({ applicant_name: user.full_name, cnic: '', phone: user.phone || '', address: '', facts: '', enclosures: '', authority_name: '' })
  const [fieldErr, setFieldErr] = useState({})
  useEffect(() => { api.get('/complaints/catalog', { auth: false }).then(setCats) }, [])
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }))
  const complete = cat && cat.questions.every((q) => answers[q.id])

  async function recommend() {
    setBusy(true); setError('')
    try { setRec(await api.post('/complaints/guide', { category: cat.key, answers })) } catch (e) { setError(e.message) } finally { setBusy(false) }
  }
  async function save(e) {
    e.preventDefault(); setBusy(true); setError(''); setFieldErr({})
    try { const c = await api.post('/complaints', { category: cat.key, answers, ...form, enclosures: form.enclosures || null }); navigate(`/app/complaints/${c.id}`) }
    catch (err) {
      setError(err.message)
      const fields = err.details?.detail?.fields
      if (fields) setFieldErr(fields)
      setBusy(false)
    }
  }
  if (!cats) return <Spinner />

  return (
    <>
      <Link to="/app/complaints" className="mb-4 inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink"><ArrowLeft className="size-4" aria-hidden /> My guides</Link>
      <PageHeader title="Where should I complain?">{rec ? 'Here is where to go.' : cat ? cat.label : 'What is the problem about?'}</PageHeader>
      {error && <div className="mb-4"><Alert tone="error">{error}</Alert></div>}

      {!cat && (
        <ul className="grid gap-3 sm:grid-cols-2">
          {cats.map((c) => (
            <li key={c.key}><button onClick={() => setCat(c)} className="h-full w-full rounded-panel border border-line bg-surface p-5 text-left transition-colors hover:border-brand/50">
              <span className="block font-medium">{c.label}</span><span className="mt-1 block text-sm text-muted">{c.summary}</span></button></li>
          ))}
        </ul>
      )}

      {cat && !rec && (
        <Panel className="max-w-2xl space-y-6 p-6">
          {cat.questions.map((q) => (
            <fieldset key={q.id}>
              <legend className="mb-2 font-medium">{q.label}</legend>
              <div className="space-y-2">
                {q.options.map((o) => (
                  <label key={o.value} className={cx('flex cursor-pointer items-center gap-3 rounded-control border px-4 py-3 text-sm', answers[q.id] === o.value ? 'border-brand bg-brand-tint' : 'border-line hover:bg-paper')}>
                    <input type="radio" name={q.id} value={o.value} checked={answers[q.id] === o.value} onChange={() => setAnswers((a) => ({ ...a, [q.id]: o.value }))} /> {o.label}
                  </label>
                ))}
              </div>
            </fieldset>
          ))}
          <div className="flex gap-2"><Button disabled={!complete} loading={busy} onClick={recommend}>Show me where to go</Button><Button variant="ghost" onClick={() => { setCat(null); setAnswers({}) }}>Back</Button></div>
        </Panel>
      )}

      {rec && (
        <div className="grid gap-8 lg:grid-cols-[1fr_380px]">
          <Recommendation r={rec} />
          <Panel className="h-fit p-5 lg:sticky lg:top-20">
            <h2 className="!font-sans !text-base !font-semibold !tracking-normal">Prepare your application</h2>
            <p className="mb-4 mt-1 text-sm text-muted">We’ll write a ready-to-print application addressed to the right office, and save this guide with a step checklist.</p>
            <form onSubmit={save} className="space-y-3">
              <Input label="Your full name" required value={form.applicant_name} onChange={set('applicant_name')} error={fieldErr.applicant_name} />
              <Input label="CNIC" required placeholder="12345-1234567-1" value={form.cnic} onChange={set('cnic')} error={fieldErr.cnic} />
              <Input label="Mobile number" required placeholder="03XXXXXXXXX" value={form.phone} onChange={set('phone')} error={fieldErr.phone} />
              <Textarea label="Your address" rows={2} required value={form.address} onChange={set('address')} error={fieldErr.address} />
              <Input label="Office or station" required value={form.authority_name} onChange={set('authority_name')} hint="e.g. Police Station Gulberg, Lahore" error={fieldErr.authority_name} />
              <Textarea label="What happened" rows={5} required minLength={10} value={form.facts} onChange={set('facts')} hint="One point per line, in order: when, where, who, what." error={fieldErr.facts} />
              <Input label="Documents attached (optional)" value={form.enclosures} onChange={set('enclosures')} />
              <div className="flex gap-2"><Button type="submit" loading={busy}>Create my application</Button><Button type="button" variant="ghost" onClick={() => setRec(null)}>Back</Button></div>
            </form>
          </Panel>
        </div>
      )}
    </>
  )
}
