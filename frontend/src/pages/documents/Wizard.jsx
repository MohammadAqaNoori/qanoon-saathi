import { useEffect, useMemo, useState } from 'react'
import { useNavigate, useParams, useSearchParams, Link } from 'react-router-dom'
import { ArrowLeft, Wand2 } from 'lucide-react'
import { api } from '../../lib/api'
import { Alert, Button, Input, PageHeader, Panel, Spinner, cx } from '../../components/ui'
import { FieldInput, checkField } from './Fields'

export default function Wizard() {
  const { kind } = useParams()
  const [params] = useSearchParams()
  const editId = params.get('edit')
  const navigate = useNavigate()
  const [spec, setSpec] = useState(null)
  const [values, setValues] = useState({})
  const [errors, setErrors] = useState({})
  const [step, setStep] = useState(0)
  const [title, setTitle] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [clause, setClause] = useState({ text: '', result: null, note: '' })

  useEffect(() => {
    api.get('/documents/templates', { auth: false }).then(async (all) => {
      const t = all.find((x) => x.kind === kind)
      if (!t) return setError('That document type doesn’t exist.')
      setSpec(t)
      const base = Object.fromEntries(t.fields.map((f) => [f.name, f.default || '']))
      if (editId) { const d = await api.get(`/documents/${editId}`); setValues({ ...base, ...d.data }); setTitle(d.title) } else setValues(base)
    }).catch((e) => setError(e.message))
  }, [kind, editId])

  const steps = useMemo(() => (spec ? [...spec.steps, { title: 'Review', fields: [] }] : []), [spec])
  if (error && !spec) return <Alert tone="error">{error}</Alert>
  if (!spec) return <Spinner />

  const byName = Object.fromEntries(spec.fields.map((f) => [f.name, f]))
  const current = steps[step]
  const isReview = step === steps.length - 1

  function validateStep() {
    const errs = {}
    current.fields.forEach((n) => { const e = checkField(byName[n], values[n]); if (e) errs[n] = e })
    setErrors((prev) => ({ ...prev, ...errs }))
    return Object.keys(errs).length === 0
  }
  const next = () => { if (validateStep()) { setStep((s) => s + 1); window.scrollTo({ top: 0 }) } }

  async function save() {
    setBusy(true); setError('')
    try {
      const body = { data: values, title: title || undefined }
      const doc = editId ? await api.put(`/documents/${editId}`, body) : await api.post('/documents/generate', { kind, ...body })
      navigate(`/app/documents/${doc.id}`)
    } catch (e) {
      const fields = e.details?.detail?.fields
      if (fields) { setErrors(fields); const bad = steps.findIndex((s) => s.fields.some((n) => fields[n])); if (bad >= 0) setStep(bad) }
      setError(e.message); setBusy(false)
    }
  }

  async function suggestClause() {
    setClause((c) => ({ ...c, result: null }))
    try {
      const r = await api.post('/documents/clause', { instruction: clause.text })
      setClause((c) => ({ ...c, result: r.clause, note: r.ai ? '' : 'Basic wording only. Smarter drafting arrives with the AI assistant.' }))
    } catch (e) { setError(e.message) }
  }
  const useClause = () => {
    const name = byName.extra_clauses ? 'extra_clauses' : null
    if (!name) return
    setValues((v) => ({ ...v, [name]: [v[name], clause.result].filter(Boolean).join('\n') }))
    setClause({ text: '', result: null, note: '' })
  }

  return (
    <>
      <Link to="/app/documents" className="mb-4 inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink"><ArrowLeft className="size-4" aria-hidden /> Documents</Link>
      <PageHeader title={spec.title}>{spec.description}</PageHeader>

      <ol className="mb-6 flex flex-wrap gap-2 text-sm" aria-label="Progress">
        {steps.map((s, i) => (
          <li key={s.title} aria-current={i === step ? 'step' : undefined}
            className={cx('rounded-full border px-3 py-1', i === step ? 'border-brand bg-brand-tint font-medium text-brand' : i < step ? 'border-line bg-surface text-ink' : 'border-line text-muted')}>{i + 1}. {s.title}</li>
        ))}
      </ol>

      {error && <div className="mb-4"><Alert tone="error">{error}</Alert></div>}

      <Panel className="p-6">
        {!isReview ? (
          <form onSubmit={(e) => { e.preventDefault(); next() }} className="grid max-w-2xl gap-4" noValidate>
            {current.fields.map((n) => <FieldInput key={n} field={byName[n]} value={values[n]} error={errors[n]} onChange={(v) => { setValues({ ...values, [n]: v }); if (errors[n]) setErrors({ ...errors, [n]: '' }) }} />)}
            {current.fields.includes('extra_clauses') && (
              <div className="rounded-control border border-line bg-paper p-4">
                <p className="mb-2 flex items-center gap-2 text-sm font-medium"><Wand2 className="size-4 text-brand" aria-hidden /> Word a condition properly</p>
                <div className="flex gap-2">
                  <input aria-label="Describe a condition in plain words" className="h-10 flex-1 rounded-control border border-line bg-surface px-3 text-sm" placeholder="e.g. the tenant will not keep pets" value={clause.text} onChange={(e) => setClause({ ...clause, text: e.target.value })} />
                  <Button type="button" variant="secondary" disabled={clause.text.trim().length < 5} onClick={suggestClause}>Suggest wording</Button>
                </div>
                {clause.result && (
                  <div className="mt-3 text-sm"><p className="rounded-control bg-surface p-3 font-serif">{clause.result}</p>
                    {clause.note && <p className="mt-1 text-muted">{clause.note}</p>}
                    <Button type="button" size="sm" className="mt-2" onClick={useClause}>Add to conditions</Button></div>
                )}
              </div>
            )}
            <div className="flex gap-2 pt-2">
              {step > 0 && <Button type="button" variant="secondary" onClick={() => setStep(step - 1)}>Back</Button>}
              <Button type="submit">Continue</Button>
            </div>
          </form>
        ) : (
          <div className="max-w-2xl space-y-5">
            <Input label="Name for this document" hint="Shown in your library." value={title} onChange={(e) => setTitle(e.target.value)} maxLength={120} />
            <dl className="divide-y divide-line-soft rounded-control border border-line">
              {spec.fields.filter((f) => values[f.name]).map((f) => (
                <div key={f.name} className="grid gap-1 px-4 py-2.5 sm:grid-cols-[14rem_1fr]"><dt className="text-sm text-muted">{f.label}</dt><dd className="whitespace-pre-line text-sm">{values[f.name]}</dd></div>
              ))}
            </dl>
            <Alert tone="warn">This is a starting draft based on common practice. Have a lawyer check it before you sign anything important.</Alert>
            <div className="flex gap-2"><Button variant="secondary" onClick={() => setStep(step - 1)}>Back</Button><Button loading={busy} onClick={save}>{editId ? 'Save changes' : 'Create document'}</Button></div>
          </div>
        )}
      </Panel>
    </>
  )
}
