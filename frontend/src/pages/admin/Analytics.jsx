import { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Link } from 'react-router-dom'
import { api } from '../../lib/api'
import { fmtDate } from '../../lib/format'
import { Alert, PageHeader, Panel, Spinner } from '../../components/ui'

const Tile = ({ label, value, to, hint }) => {
  const body = <><p className="text-sm text-muted">{label}</p><p className="mt-1 font-serif text-3xl font-semibold tabular-nums">{value ?? 0}</p>{hint && <p className="mt-0.5 text-xs text-muted">{hint}</p>}</>
  return to ? <Link to={to} className="rounded-panel border border-line bg-surface p-5 hover:border-brand/40">{body}</Link> : <div className="rounded-panel border border-line bg-surface p-5">{body}</div>
}
const sum = (o) => Object.values(o || {}).reduce((a, b) => a + b, 0)
const axis = { fontSize: 12, fill: '#5d6b66' }

export default function Analytics() {
  const [s, setS] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => { api.get('/admin/stats').then(setS).catch((e) => setError(e.message)) }, [])
  if (error) return <Alert tone="error">{error}</Alert>
  if (!s) return <Spinner />
  const complaints = Object.entries(s.complaints).map(([k, v]) => ({ name: k, count: v })).sort((a, b) => b.count - a.count)
  const rated = (s.ratings.helpful || 0) + (s.ratings.not_helpful || 0)
  return (
    <>
      <PageHeader title="Overview">How the platform is being used, and what needs your attention.</PageHeader>
      {(s.pending_lawyers > 0 || s.flagged_answers > 0) && (
        <div className="mb-5 space-y-2">
          {s.pending_lawyers > 0 && <Alert tone="warn"><Link to="/app/admin/lawyers" className="font-medium underline">{s.pending_lawyers} lawyer {s.pending_lawyers === 1 ? 'application is' : 'applications are'} waiting for verification.</Link></Alert>}
          {s.flagged_answers > 0 && <Alert tone="warn"><Link to="/app/admin/answers" className="font-medium underline">{s.flagged_answers} flagged {s.flagged_answers === 1 ? 'answer needs' : 'answers need'} review.</Link></Alert>}
        </div>
      )}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Tile label="Citizens" value={s.users.citizen} to="/app/admin/users" />
        <Tile label="Lawyers" value={s.users.lawyer} to="/app/admin/users" hint={`${s.pending_lawyers} pending`} />
        <Tile label="Laws in library" value={s.laws.acts} to="/app/admin/laws" hint={`${s.laws.sections.toLocaleString()} sections`} />
        <Tile label="Judgments" value={s.laws.judgments} to="/app/admin/judgments" />
        <Tile label="Appointments" value={sum(s.appointments)} hint={`${s.appointments.completed || 0} completed`} />
        <Tile label="Cases tracked" value={s.cases} />
        <Tile label="Documents" value={s.documents} />
        <Tile label="Assistant answers rated helpful" value={rated ? `${Math.round(((s.ratings.helpful || 0) / rated) * 100)}%` : '–'} hint={`${rated} ratings`} />
      </div>
      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <Panel className="p-5">
          <h2 className="mb-4 !font-sans !text-base !font-semibold !tracking-normal">New accounts, last 30 days</h2>
          <div className="h-60" role="img" aria-label="Line chart of new accounts per day over the last 30 days">
            <ResponsiveContainer><LineChart data={s.signups} margin={{ left: -20, right: 8, top: 4 }}>
              <CartesianGrid stroke="#e3e9e6" vertical={false} /><XAxis dataKey="day" tickFormatter={(d) => fmtDate(d + 'T12:00:00', { day: 'numeric', month: 'short' })} tick={axis} minTickGap={32} axisLine={false} tickLine={false} />
              <YAxis allowDecimals={false} tick={axis} axisLine={false} tickLine={false} /><Tooltip labelFormatter={(d) => fmtDate(d + 'T12:00:00')} formatter={(v) => [v, 'New accounts']} />
              <Line type="linear" dataKey="count" stroke="#0e5a4a" strokeWidth={2} dot={false} /></LineChart></ResponsiveContainer>
          </div>
        </Panel>
        <Panel className="p-5">
          <h2 className="mb-4 !font-sans !text-base !font-semibold !tracking-normal">What people ask for help with</h2>
          {complaints.length ? <div className="h-60" role="img" aria-label="Bar chart of saved complaint guides by category"><ResponsiveContainer><BarChart data={complaints} layout="vertical" margin={{ left: 24, right: 8 }}>
            <CartesianGrid stroke="#e3e9e6" horizontal={false} /><XAxis type="number" allowDecimals={false} tick={axis} axisLine={false} tickLine={false} /><YAxis type="category" dataKey="name" tick={axis} width={90} axisLine={false} tickLine={false} />
            <Tooltip formatter={(v) => [v, 'Guides']} /><Bar dataKey="count" fill="#0e5a4a" radius={[0, 3, 3, 0]} barSize={16} /></BarChart></ResponsiveContainer></div>
            : <p className="py-16 text-center text-sm text-muted">Nothing yet. Complaint guides people save will show here.</p>}
        </Panel>
        <Panel className="p-5">
          <h2 className="mb-4 !font-sans !text-base !font-semibold !tracking-normal">Questions asked to the assistant, last 30 days</h2>
          <div className="h-60" role="img" aria-label="Line chart of assistant questions per day"><ResponsiveContainer><LineChart data={s.questions || []} margin={{ left: -20, right: 8, top: 4 }}>
            <CartesianGrid stroke="#e3e9e6" vertical={false} /><XAxis dataKey="day" tickFormatter={(d) => fmtDate(d + 'T12:00:00', { day: 'numeric', month: 'short' })} tick={axis} minTickGap={32} axisLine={false} tickLine={false} />
            <YAxis allowDecimals={false} tick={axis} axisLine={false} tickLine={false} /><Tooltip formatter={(v) => [v, 'Questions']} /><Line type="linear" dataKey="count" stroke="#b07d2a" strokeWidth={2} dot={false} /></LineChart></ResponsiveContainer></div>
        </Panel>
        <Panel className="p-5">
          <h2 className="mb-4 !font-sans !text-base !font-semibold !tracking-normal">Most bookmarked sections</h2>
          {(s.popular_sections || []).length ? <ol className="space-y-2 text-sm">{s.popular_sections.map((p) => <li key={p.label} className="flex justify-between gap-3"><span><span className="font-medium">{p.label}</span> <span className="text-muted">{p.title}</span></span><span className="tabular-nums text-muted">{p.saves}</span></li>)}</ol>
            : <p className="py-16 text-center text-sm text-muted">Nothing yet. Bookmarked sections will show here.</p>}
        </Panel>
      </div>
    </>
  )
}
