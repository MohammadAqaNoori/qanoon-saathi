import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { api } from '../lib/api'
import { useAuth } from '../auth/AuthContext'
import { AuthCard } from '../components/Layout'
import { Alert, Button, Input, Select, Spinner } from '../components/ui'

const CITIES = ['Islamabad', 'Rawalpindi', 'Lahore', 'Karachi', 'Peshawar', 'Quetta', 'Faisalabad', 'Multan']
const AREAS = [['criminal', 'Criminal'], ['family', 'Family'], ['property', 'Property'], ['labour', 'Labour'], ['cyber', 'Cyber crime'], ['consumer', 'Consumer'], ['commercial', 'Commercial'], ['civil', 'Civil']]

export function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [form, setForm] = useState({ email: '', password: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e) {
    e.preventDefault()
    setBusy(true); setError('')
    try {
      await login(form.email, form.password)
      navigate(location.state?.from || '/app', { replace: true })
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  return (
    <AuthCard title="Sign in" subtitle="Pick up where you left off." footer={<>New here? <Link className="font-medium text-brand underline-offset-2 hover:underline" to="/register">Create an account</Link></>}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        {error && <Alert tone="error">{error}</Alert>}
        <Input label="Email" type="email" autoComplete="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
        <Input label="Password" type="password" autoComplete="current-password" required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        <div className="text-right text-sm"><Link className="text-brand hover:underline" to="/forgot-password">Forgot your password?</Link></div>
        <Button type="submit" loading={busy} className="w-full" size="lg">Sign in</Button>
      </form>
    </AuthCard>
  )
}

export function Register() {
  const [role, setRole] = useState('citizen')
  const [form, setForm] = useState({ full_name: '', email: '', password: '', phone: '' })
  const [lawyer, setLawyer] = useState({ bar_council: '', bar_council_no: '', city: 'Islamabad', practice_areas: [], experience_years: 0 })
  const [error, setError] = useState('')
  const [done, setDone] = useState(false)
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  async function submit(e) {
    e.preventDefault()
    setBusy(true); setError('')
    const body = { ...form, role, phone: form.phone || null }
    if (role === 'lawyer') body.lawyer = { ...lawyer, experience_years: Number(lawyer.experience_years) || 0 }
    try { await api.post('/auth/register', body, { auth: false }); setDone(true) } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  if (done) {
    return (
      <AuthCard title="Check your email" subtitle={`We sent a verification link to ${form.email}.`}>
        <Alert tone="info">Open the link to activate your account. {role === 'lawyer' && 'Your professional profile goes public after an administrator verifies your bar council details.'}</Alert>
        <p className="mt-4 text-sm text-muted">Didn’t get it? Check spam, or <button className="font-medium text-brand hover:underline" onClick={() => api.post('/auth/resend-verification', { email: form.email }, { auth: false })}>send it again</button>.</p>
      </AuthCard>
    )
  }

  return (
    <AuthCard title="Create your account" subtitle="Free for citizens and students." footer={<>Already registered? <Link className="font-medium text-brand hover:underline" to="/login">Sign in</Link></>}>
      <form onSubmit={submit} className="space-y-4">
        {error && <Alert tone="error">{error}</Alert>}
        <fieldset className="grid grid-cols-2 gap-1 rounded-control bg-line-soft p-1" aria-label="Account type">
          {[['citizen', 'I need legal help'], ['lawyer', 'I’m a lawyer']].map(([v, l]) => (
            <label key={v} className={`cursor-pointer rounded-[6px] px-3 py-2 text-center text-sm font-medium transition-colors has-[:focus-visible]:outline has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-brand ${role === v ? 'bg-surface shadow-sm' : 'text-muted'}`}>
              <input type="radio" name="role" value={v} checked={role === v} onChange={() => setRole(v)} className="sr-only" />{l}
            </label>
          ))}
        </fieldset>
        <Input label="Full name" autoComplete="name" required minLength={2} value={form.full_name} onChange={set('full_name')} />
        <Input label="Email" type="email" autoComplete="email" required value={form.email} onChange={set('email')} />
        <Input label="Mobile number" hint="Optional. Format 03XXXXXXXXX" inputMode="tel" pattern="(\+92|0)3\d{9}" value={form.phone} onChange={set('phone')} />
        <Input label="Password" type="password" autoComplete="new-password" required minLength={10} hint="At least 10 characters with a letter and a number." value={form.password} onChange={set('password')} />
        {role === 'lawyer' && (
          <div className="space-y-4 rounded-control border border-line bg-paper p-4">
            <p className="text-sm font-medium">Professional details</p>
            <Input label="Bar council" required placeholder="e.g. Islamabad Bar Council" value={lawyer.bar_council} onChange={(e) => setLawyer({ ...lawyer, bar_council: e.target.value })} />
            <Input label="Enrolment number" required value={lawyer.bar_council_no} onChange={(e) => setLawyer({ ...lawyer, bar_council_no: e.target.value })} />
            <div className="grid grid-cols-2 gap-3">
              <Select label="City" value={lawyer.city} onChange={(e) => setLawyer({ ...lawyer, city: e.target.value })}>{CITIES.map((c) => <option key={c}>{c}</option>)}</Select>
              <Input label="Years practising" type="number" min={0} max={60} value={lawyer.experience_years} onChange={(e) => setLawyer({ ...lawyer, experience_years: e.target.value })} />
            </div>
            <div>
              <p className="mb-1.5 text-sm font-medium">Practice areas</p>
              <div className="flex flex-wrap gap-2">
                {AREAS.map(([v, l]) => {
                  const on = lawyer.practice_areas.includes(v)
                  return (
                    <label key={v} className={`cursor-pointer rounded-full border px-3 py-1 text-sm has-[:focus-visible]:outline has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-brand ${on ? 'border-brand bg-brand-tint text-brand' : 'border-line bg-surface'}`}>
                      <input type="checkbox" className="sr-only" checked={on} onChange={() => setLawyer({ ...lawyer, practice_areas: on ? lawyer.practice_areas.filter((a) => a !== v) : [...lawyer.practice_areas, v] })} />{l}
                    </label>
                  )
                })}
              </div>
            </div>
          </div>
        )}
        <Button type="submit" loading={busy} className="w-full" size="lg" disabled={role === 'lawyer' && !lawyer.practice_areas.length}>Create account</Button>
      </form>
    </AuthCard>
  )
}

export function VerifyEmail() {
  const [params] = useSearchParams()
  const [state, setState] = useState({ status: 'loading', message: '' })
  useEffect(() => {
    const token = params.get('token')
    if (!token) { setState({ status: 'error', message: 'This link is missing its token. Open the link from your email again.' }); return }
    api.post('/auth/verify-email', { token }, { auth: false })
      .then((r) => setState({ status: 'ok', message: r.message }))
      .catch((e) => setState({ status: 'error', message: e.message }))
  }, [params])
  return (
    <AuthCard title="Email verification">
      {state.status === 'loading' && <Spinner label="Verifying" />}
      {state.status === 'ok' && <div className="space-y-4"><Alert tone="success">{state.message}</Alert><Button as={Link} to="/login" className="w-full">Sign in</Button></div>}
      {state.status === 'error' && <div className="space-y-4"><Alert tone="error">{state.message}</Alert><Button as={Link} to="/login" variant="secondary" className="w-full">Back to sign in</Button></div>}
    </AuthCard>
  )
}

export function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [sent, setSent] = useState(false)
  const [busy, setBusy] = useState(false)
  async function submit(e) {
    e.preventDefault(); setBusy(true)
    try { await api.post('/auth/forgot-password', { email }, { auth: false }) } finally { setBusy(false); setSent(true) }
  }
  return (
    <AuthCard title="Reset your password" subtitle="We’ll email you a link that works for one hour." footer={<Link className="font-medium text-brand hover:underline" to="/login">Back to sign in</Link>}>
      {sent ? <Alert tone="success">If an account exists for {email}, a reset link is on its way.</Alert> : (
        <form onSubmit={submit} className="space-y-4">
          <Input label="Email" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />
          <Button type="submit" loading={busy} className="w-full" size="lg">Send reset link</Button>
        </form>
      )}
    </AuthCard>
  )
}

export function ResetPassword() {
  const [params] = useSearchParams()
  const [password, setPassword] = useState('')
  const [state, setState] = useState({ status: 'idle', message: '' })
  async function submit(e) {
    e.preventDefault(); setState({ status: 'busy', message: '' })
    try { const r = await api.post('/auth/reset-password', { token: params.get('token') || '', password }, { auth: false }); setState({ status: 'ok', message: r.message }) }
    catch (err) { setState({ status: 'error', message: err.message }) }
  }
  return (
    <AuthCard title="Choose a new password">
      {state.status === 'ok' ? <div className="space-y-4"><Alert tone="success">{state.message}</Alert><Button as={Link} to="/login" className="w-full">Sign in</Button></div> : (
        <form onSubmit={submit} className="space-y-4">
          {state.status === 'error' && <Alert tone="error">{state.message}</Alert>}
          <Input label="New password" type="password" autoComplete="new-password" required minLength={10} hint="At least 10 characters with a letter and a number." value={password} onChange={(e) => setPassword(e.target.value)} />
          <Button type="submit" loading={state.status === 'busy'} className="w-full" size="lg">Update password</Button>
        </form>
      )}
    </AuthCard>
  )
}
