import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  BookOpenText, CalendarClock, FileText, Scale, Signpost, ShieldCheck,
  Gavel, Briefcase, CalendarDays, MessageCircle, ArrowRight, TrendingUp,
  Clock, Star, BookMarked, Landmark, GraduationCap, ChevronRight,
} from 'lucide-react'
import { useAuth } from '../auth/AuthContext'
import { api } from '../lib/api'
import { Spinner, cx } from '../components/ui'
import Analytics from './admin/Analytics'

// ── Citizen quick-action cards ──────────────────────────────────────────────
const CITIZEN_ACTIONS = [
  { icon: MessageCircle, label: 'Ask the assistant', desc: 'Describe your situation in plain words', to: '/app/ask', color: 'brand' },
  { icon: BookOpenText,  label: 'Law library',        desc: 'Search 3,400+ sections across 27 acts',  to: '/app/laws',      color: 'gold' },
  { icon: FileText,      label: 'Prepare a document', desc: 'Rent agreement, affidavit, NOC & more',  to: '/app/documents', color: 'brand' },
  { icon: Signpost,      label: 'Where to complain',  desc: 'Find the right office & draft letter',    to: '/app/complaints',color: 'gold' },
  { icon: Scale,         label: 'Find a lawyer',      desc: 'Compare verified advocates',              to: '/app/lawyers',   color: 'brand' },
  { icon: Gavel,         label: 'Court judgments',    desc: 'Search reported case law',                to: '/app/judgments', color: 'gold' },
  { icon: Briefcase,     label: 'My cases',           desc: 'Track hearings and deadlines',            to: '/app/cases',     color: 'brand' },
  { icon: GraduationCap,label: 'Know your rights',    desc: 'Guides, quizzes and glossary',            to: '/app/rights',    color: 'gold' },
]

// ── Lawyer quick-action cards ───────────────────────────────────────────────
const LAWYER_ACTIONS = [
  { icon: CalendarClock, label: 'Appointment requests', desc: 'Accept, decline or reschedule',       to: '/app/appointments', color: 'brand' },
  { icon: CalendarDays,  label: 'Set availability',     desc: 'Publish weekly consultation slots',   to: '/app/availability', color: 'gold' },
  { icon: Briefcase,     label: 'Shared cases',         desc: 'Cases clients have shared with you',  to: '/app/cases',        color: 'brand' },
  { icon: Gavel,         label: 'Research judgments',   desc: 'Search and annotate case law',        to: '/app/judgments',    color: 'gold' },
]

// ── Stat card ────────────────────────────────────────────────────────────────
function StatCard({ icon: Icon, label, value, sub, to, color = 'brand' }) {
  const tint   = color === 'gold' ? 'bg-brass-tint text-brass' : 'bg-brand-tint text-brand'
  const inner = (
    <div className="flex flex-col gap-3 rounded-panel border border-line bg-surface p-5 transition-all hover:border-brand/40 hover:shadow-md">
      <span className={cx('inline-grid size-10 place-items-center rounded-control', tint)}>
        <Icon className="size-5" strokeWidth={1.75} />
      </span>
      <div>
        <p className="text-2xl font-bold text-ink font-serif">{value ?? '—'}</p>
        <p className="text-sm font-medium text-ink/80">{label}</p>
        {sub && <p className="mt-0.5 text-xs text-muted">{sub}</p>}
      </div>
    </div>
  )
  return to ? <Link to={to}>{inner}</Link> : inner
}

// ── Action card ──────────────────────────────────────────────────────────────
function ActionCard({ icon: Icon, label, desc, to, color = 'brand' }) {
  const tint = color === 'gold' ? 'bg-brass-tint text-brass' : 'bg-brand-tint text-brand'
  return (
    <Link
      to={to}
      className="group flex items-start gap-4 rounded-panel border border-line bg-surface p-5 transition-all hover:border-brand/40 hover:shadow-md"
    >
      <span className={cx('mt-0.5 inline-grid size-10 shrink-0 place-items-center rounded-control', tint)}>
        <Icon className="size-5" strokeWidth={1.75} />
      </span>
      <div className="min-w-0 flex-1">
        <p className="font-semibold text-ink group-hover:text-brand">{label}</p>
        <p className="mt-0.5 text-sm text-muted">{desc}</p>
      </div>
      <ChevronRight className="mt-1 size-4 shrink-0 text-muted/50 transition-transform group-hover:translate-x-0.5 group-hover:text-brand" />
    </Link>
  )
}

// ── Citizen dashboard ────────────────────────────────────────────────────────
function CitizenDashboard({ user }) {
  const first = user.full_name.split(' ')[0]
  const [stats, setStats] = useState(null)

  useEffect(() => {
    Promise.all([
      api.get('/cases').catch(() => []),
      api.get('/chats').catch(() => []),
      api.get('/laws/bookmarks').catch(() => []),
      api.get('/appointments').catch(() => []),
    ]).then(([cases, chats, bookmarks, appts]) => {
      setStats({
        cases: Array.isArray(cases) ? cases.length : 0,
        chats: Array.isArray(chats) ? chats.length : 0,
        bookmarks: Array.isArray(bookmarks) ? bookmarks.length : 0,
        appointments: Array.isArray(appts) ? appts.filter(a => a.status === 'confirmed' || a.status === 'pending').length : 0,
      })
    })
  }, [])

  const hour = new Date().getHours()
  const greeting = hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening'

  return (
    <div className="space-y-8">
      {/* Hero banner */}
      <div className="relative overflow-hidden rounded-panel bg-brand-deep px-7 py-8 text-white">
        {/* decorative circles */}
        <div className="pointer-events-none absolute -right-10 -top-10 size-52 rounded-full bg-white/5" />
        <div className="pointer-events-none absolute -bottom-8 right-20 size-36 rounded-full bg-white/5" />
        <div className="relative z-10 max-w-xl">
          <p className="text-sm font-medium text-brand-tint/80">{greeting}</p>
          <h1 className="mt-1 !text-[1.9rem] font-bold text-white">{first} 👋</h1>
          <p className="mt-2 text-[0.95rem] text-white/70">
            Understand Pakistani law in plain language. Ask a question, search a statute, or prepare a document.
          </p>
          <Link
            to="/app/ask"
            className="mt-5 inline-flex items-center gap-2 rounded-full bg-gold px-5 py-2.5 text-sm font-semibold text-brand-deep transition hover:bg-gold-hover"
          >
            Ask a legal question <ArrowRight className="size-4" />
          </Link>
        </div>
      </div>

      {/* Stats row */}
      {stats === null ? (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
          {[1, 2, 3, 4].map(i => (
            <div key={i} className="h-28 animate-pulse rounded-panel bg-line-soft" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
          <StatCard icon={Briefcase}    label="Active cases"   value={stats.cases}        to="/app/cases"        color="brand" />
          <StatCard icon={MessageCircle}label="Conversations"  value={stats.chats}        to="/app/ask"          color="gold" />
          <StatCard icon={BookMarked}   label="Saved sections" value={stats.bookmarks}    to="/app/saved"        color="brand" />
          <StatCard icon={CalendarClock}label="Appointments"   value={stats.appointments} to="/app/appointments" color="gold" />
        </div>
      )}

      {/* Quick actions */}
      <div>
        <h2 className="mb-4 font-sans text-base font-semibold tracking-normal text-ink/70">What would you like to do?</h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-2 xl:grid-cols-4">
          {CITIZEN_ACTIONS.map((a) => (
            <ActionCard key={a.to} {...a} />
          ))}
        </div>
      </div>

      {/* Featured topics */}
      <div className="rounded-panel border border-line bg-surface p-6">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="font-sans text-base font-semibold tracking-normal">Common legal topics</h2>
          <Link to="/app/rights" className="flex items-center gap-1 text-sm font-medium text-brand hover:underline">
            All guides <ArrowRight className="size-3.5" />
          </Link>
        </div>
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {[
            ['Police & arrest', '/app/rights?topic=arrest', '🚔'],
            ['Tenancy rights', '/app/rights?topic=tenancy', '🏠'],
            ['Labour & wages', '/app/rights?topic=labour', '💼'],
            ['Family & divorce', '/app/rights?topic=family', '⚖️'],
            ['Cyber crime', '/app/rights?topic=cyber', '💻'],
            ['Consumer rights', '/app/rights?topic=consumer', '🛒'],
          ].map(([label, to, emoji]) => (
            <Link
              key={to}
              to={to}
              className="flex items-center gap-3 rounded-control border border-line bg-paper px-4 py-3 text-sm font-medium hover:border-brand/40 hover:bg-brand-tint hover:text-brand"
            >
              <span className="text-lg">{emoji}</span> {label}
              <ChevronRight className="ml-auto size-4 text-muted/50" />
            </Link>
          ))}
        </div>
      </div>
    </div>
  )
}

// ── Lawyer dashboard ─────────────────────────────────────────────────────────
function LawyerDashboard({ user }) {
  const first = user.full_name.split(' ')[0]
  const [stats, setStats] = useState(null)

  useEffect(() => {
    Promise.all([
      api.get('/appointments').catch(() => []),
      api.get('/lawyer/slots').catch(() => []),
    ]).then(([appts, slots]) => {
      const arr = Array.isArray(appts) ? appts : []
      const slotArr = Array.isArray(slots) ? slots : []
      setStats({
        pending: arr.filter(a => a.status === 'pending').length,
        confirmed: arr.filter(a => a.status === 'confirmed').length,
        completed: arr.filter(a => a.status === 'completed').length,
        slots: slotArr.filter(s => !s.booked).length,
      })
    })
  }, [])

  return (
    <div className="space-y-8">
      {/* Hero */}
      <div className="relative overflow-hidden rounded-panel bg-brand-deep px-7 py-8 text-white">
        <div className="pointer-events-none absolute -right-10 -top-10 size-52 rounded-full bg-white/5" />
        <div className="pointer-events-none absolute -bottom-8 right-20 size-36 rounded-full bg-white/5" />
        <div className="relative z-10">
          <p className="text-sm font-medium text-brand-tint/80">Lawyer portal</p>
          <h1 className="mt-1 !text-[1.9rem] font-bold text-white">Welcome, {first}</h1>
          <p className="mt-2 text-[0.95rem] text-white/70">Manage your consultations and help clients understand their rights.</p>
          <Link
            to="/app/appointments"
            className="mt-5 inline-flex items-center gap-2 rounded-full bg-gold px-5 py-2.5 text-sm font-semibold text-brand-deep transition hover:bg-gold-hover"
          >
            View appointments <ArrowRight className="size-4" />
          </Link>
        </div>
      </div>

      {/* Stats */}
      {stats === null ? (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
          {[1, 2, 3, 4].map(i => <div key={i} className="h-28 animate-pulse rounded-panel bg-line-soft" />)}
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
          <StatCard icon={Clock}         label="Pending requests" value={stats.pending}   to="/app/appointments" color="gold" />
          <StatCard icon={CalendarClock} label="Confirmed"        value={stats.confirmed} to="/app/appointments" color="brand" />
          <StatCard icon={Star}          label="Completed"        value={stats.completed} to="/app/appointments" color="gold" />
          <StatCard icon={CalendarDays}  label="Open slots"       value={stats.slots}     to="/app/availability" color="brand" />
        </div>
      )}

      {/* Actions */}
      <div>
        <h2 className="mb-4 font-sans text-base font-semibold tracking-normal text-ink/70">Quick actions</h2>
        <div className="grid gap-3 sm:grid-cols-2">
          {LAWYER_ACTIONS.map(a => <ActionCard key={a.to} {...a} />)}
        </div>
      </div>

      {/* Research strip */}
      <div className="rounded-panel border border-line bg-surface p-6">
        <h2 className="mb-4 font-sans text-base font-semibold tracking-normal">Research tools</h2>
        <div className="grid gap-3 sm:grid-cols-3">
          {[
            [BookOpenText, 'Law library',       '/app/laws',      '3,400+ sections from 27 acts'],
            [Gavel,        'Court judgments',   '/app/judgments', 'Search reported case law'],
            [Landmark,     'Know your rights',  '/app/rights',    'Guides and glossary'],
          ].map(([Icon, label, to, sub]) => (
            <Link key={to} to={to} className="flex items-start gap-3 rounded-control border border-line bg-paper px-4 py-3.5 hover:border-brand/40 hover:bg-brand-tint group">
              <Icon className="mt-0.5 size-5 shrink-0 text-brand" strokeWidth={1.75} />
              <div>
                <p className="text-sm font-semibold group-hover:text-brand">{label}</p>
                <p className="text-xs text-muted">{sub}</p>
              </div>
            </Link>
          ))}
        </div>
      </div>
    </div>
  )
}

// ── Root export ───────────────────────────────────────────────────────────────
export default function Dashboard() {
  const { user } = useAuth()
  if (user.role === 'admin')  return <Analytics />
  if (user.role === 'lawyer') return <LawyerDashboard user={user} />
  return <CitizenDashboard user={user} />
}
