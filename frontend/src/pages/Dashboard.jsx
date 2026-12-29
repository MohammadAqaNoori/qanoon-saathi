import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  MessageCircle, BookOpenText, FileText, Signpost, Scale, Gavel,
  Briefcase, GraduationCap, CalendarClock, CalendarDays, ArrowRight,
  BookMarked, TrendingUp, Clock, Star, Landmark, ChevronRight,
  Sparkles, Shield, Search, Bell, BarChart3, Users, ScrollText,
  ShieldCheck, ClipboardList,
} from 'lucide-react'
import { useAuth } from '../auth/AuthContext'
import { api } from '../lib/api'
import { cx } from '../components/ui'
import Analytics from './admin/Analytics'

/* ─── tiny helpers ───────────────────────────────────────────────────────── */
function useCountUp(target, duration = 800) {
  const [val, setVal] = useState(0)
  const ref = useRef(null)
  useEffect(() => {
    if (target == null) return
    const start = performance.now()
    const tick = (now) => {
      const p = Math.min((now - start) / duration, 1)
      setVal(Math.round(p * target))
      if (p < 1) ref.current = requestAnimationFrame(tick)
    }
    ref.current = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(ref.current)
  }, [target, duration])
  return val
}

/* ─── Animated stat card ─────────────────────────────────────────────────── */
function KpiCard({ icon: Icon, label, value, sub, to, accent = 'green' }) {
  const animated = useCountUp(typeof value === 'number' ? value : null)
  const display  = typeof value === 'number' ? animated : (value ?? '—')

  const accents = {
    green:  { ring: 'ring-brand/20', bg: 'bg-brand-tint',  text: 'text-brand',  dot: 'bg-brand'  },
    gold:   { ring: 'ring-gold/25',  bg: 'bg-brass-tint',  text: 'text-brass',  dot: 'bg-gold'   },
    danger: { ring: 'ring-danger/20',bg: 'bg-danger-tint', text: 'text-danger', dot: 'bg-danger' },
  }
  const a = accents[accent] ?? accents.green

  const inner = (
    <div className={cx(
      'group relative flex flex-col gap-4 overflow-hidden rounded-[20px] border border-line/60 bg-surface p-6',
      'ring-1 ring-transparent transition-all duration-200',
      'hover:border-transparent hover:shadow-[0_8px_30px_-8px_rgba(14,77,58,.18)]',
      `hover:${a.ring}`,
    )}>
      {/* glow blob */}
      <div className={cx('pointer-events-none absolute -right-4 -top-4 size-24 rounded-full opacity-0 blur-2xl transition-opacity duration-500 group-hover:opacity-30', a.dot)} />

      <div className={cx('inline-grid size-11 place-items-center rounded-[14px]', a.bg)}>
        <Icon className={cx('size-5', a.text)} strokeWidth={1.75} />
      </div>
      <div>
        <p className="font-serif text-[2rem] font-bold leading-none text-ink">{display}</p>
        <p className="mt-1 text-[0.82rem] font-semibold uppercase tracking-widest text-muted/70">{label}</p>
        {sub && <p className="mt-0.5 text-xs text-muted">{sub}</p>}
      </div>

      {/* bottom accent line */}
      <div className={cx('absolute bottom-0 left-0 h-0.5 w-0 rounded-full transition-all duration-300 group-hover:w-full', a.dot)} />
    </div>
  )
  return to ? <Link to={to}>{inner}</Link> : inner
}

/* ─── Feature tile (action cards) ───────────────────────────────────────── */
function FeatureTile({ icon: Icon, label, desc, to, size = 'md', accent = 'green', badge }) {
  const accents = {
    green: { icon: 'bg-brand-tint text-brand', hover: 'hover:border-brand/40 hover:bg-[#f0f7f3]' },
    gold:  { icon: 'bg-brass-tint text-brass',  hover: 'hover:border-gold/40 hover:bg-[#faf5eb]'  },
    deep:  { icon: 'bg-brand text-white',        hover: 'hover:border-brand/60 hover:bg-brand-tint' },
  }
  const a = accents[accent] ?? accents.green

  return (
    <Link
      to={to}
      className={cx(
        'group relative flex items-start gap-4 rounded-[18px] border border-line/70 bg-surface transition-all duration-200',
        a.hover,
        'hover:shadow-[0_6px_24px_-8px_rgba(14,77,58,.14)]',
        size === 'lg' ? 'p-6' : 'p-5',
      )}
    >
      <span className={cx('mt-0.5 inline-grid shrink-0 place-items-center rounded-[12px]', a.icon, size === 'lg' ? 'size-12' : 'size-10')}>
        <Icon className={size === 'lg' ? 'size-6' : 'size-5'} strokeWidth={1.75} />
      </span>
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <p className={cx('font-semibold text-ink group-hover:text-brand', size === 'lg' ? 'text-[1rem]' : 'text-[0.95rem]')}>{label}</p>
          {badge && <span className="rounded-full bg-gold px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-brand-deep">{badge}</span>}
        </div>
        <p className={cx('mt-0.5 text-muted', size === 'lg' ? 'text-[0.9rem]' : 'text-sm')}>{desc}</p>
      </div>
      <ChevronRight className="mt-1 size-4 shrink-0 text-muted/30 transition-all group-hover:translate-x-0.5 group-hover:text-brand" />
    </Link>
  )
}

/* ─── Section heading ────────────────────────────────────────────────────── */
function SectionHead({ children, action }) {
  return (
    <div className="mb-4 flex items-center justify-between">
      <h2 className="font-sans text-[0.78rem] font-bold uppercase tracking-[0.12em] text-muted/60">{children}</h2>
      {action && (
        <Link to={action.to} className="flex items-center gap-1 text-xs font-semibold text-brand hover:underline">
          {action.label} <ArrowRight className="size-3" />
        </Link>
      )}
    </div>
  )
}

/* ─── Topic chip ─────────────────────────────────────────────────────────── */
function TopicChip({ emoji, label, to }) {
  return (
    <Link
      to={to}
      className="flex items-center gap-2.5 rounded-full border border-line/70 bg-surface px-4 py-2.5 text-sm font-medium text-ink transition-all hover:border-brand/40 hover:bg-brand-tint hover:text-brand hover:shadow-sm"
    >
      <span className="text-base leading-none">{emoji}</span>
      {label}
    </Link>
  )
}

/* ─── Starter question button ────────────────────────────────────────────── */
function StarterQ({ text, to }) {
  return (
    <Link
      to={to}
      className="group flex items-start gap-3 rounded-[14px] border border-line/60 bg-surface p-4 text-left text-sm transition-all hover:border-brand/30 hover:bg-[#f0f7f3] hover:shadow-sm"
    >
      <Sparkles className="mt-0.5 size-4 shrink-0 text-gold" />
      <span className="text-muted group-hover:text-ink">{text}</span>
    </Link>
  )
}

/* ══════════════════════════════════════════════════════════════════════════
   CITIZEN DASHBOARD
══════════════════════════════════════════════════════════════════════════ */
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
        cases:        Array.isArray(cases)     ? cases.length     : 0,
        chats:        Array.isArray(chats)     ? chats.length     : 0,
        bookmarks:    Array.isArray(bookmarks) ? bookmarks.length : 0,
        appointments: Array.isArray(appts)
          ? appts.filter(a => ['pending','confirmed'].includes(a.status)).length
          : 0,
      })
    })
  }, [])

  const hour = new Date().getHours()
  const greeting = hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening'

  return (
    <div className="space-y-10">

      {/* ── Hero ── */}
      <div
        className="relative overflow-hidden rounded-[28px] px-8 py-10 text-white sm:px-12"
        style={{ background: 'linear-gradient(130deg, #073b2c 0%, #0e4d3a 55%, #1c7a5a 100%)' }}
      >
        {/* decorative rings */}
        <div className="pointer-events-none absolute -right-20 -top-20 size-80 rounded-full border border-white/[0.07]" />
        <div className="pointer-events-none absolute -right-10 -top-10 size-56 rounded-full border border-white/[0.06]" />
        <div className="pointer-events-none absolute right-32 top-8 size-32 rounded-full border border-white/[0.05]" />

        {/* gold accent dot */}
        <div className="pointer-events-none absolute right-16 top-16 size-3 rounded-full bg-gold/60" />
        <div className="pointer-events-none absolute right-24 bottom-10 size-2 rounded-full bg-gold/40" />

        <div className="relative z-10 max-w-2xl">
          <div className="mb-3 inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-[0.78rem] font-semibold uppercase tracking-widest text-gold">
            <Shield className="size-3.5" /> Citizen portal
          </div>
          <h1 className="!text-[clamp(1.8rem,3.5vw,2.6rem)] font-bold leading-tight text-white">
            {greeting}, {first} 👋
          </h1>
          <p className="mt-3 max-w-lg text-[0.97rem] leading-relaxed text-white/65">
            Understand your legal rights, prepare documents and connect with verified lawyers — all backed by real Pakistani statutes.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              to="/app/ask"
              className="inline-flex h-11 items-center gap-2 rounded-full bg-gold px-6 text-sm font-bold text-brand-deep transition hover:bg-gold-hover"
            >
              <MessageCircle className="size-4" /> Ask a legal question
            </Link>
            <Link
              to="/app/laws"
              className="inline-flex h-11 items-center gap-2 rounded-full border border-white/25 bg-white/8 px-6 text-sm font-semibold text-white backdrop-blur transition hover:bg-white/15"
            >
              <BookOpenText className="size-4" /> Browse law library
            </Link>
          </div>
        </div>
      </div>

      {/* ── KPI row ── */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {stats === null ? (
          [1,2,3,4].map(i => (
            <div key={i} className="h-32 animate-pulse rounded-[20px] bg-line-soft" />
          ))
        ) : (
          <>
            <KpiCard icon={Briefcase}     label="Active cases"    value={stats.cases}        to="/app/cases"        accent="green" />
            <KpiCard icon={MessageCircle} label="Conversations"   value={stats.chats}        to="/app/ask"          accent="gold" />
            <KpiCard icon={BookMarked}    label="Saved sections"  value={stats.bookmarks}    to="/app/saved"        accent="green" />
            <KpiCard icon={CalendarClock} label="Appointments"    value={stats.appointments} to="/app/appointments" accent="gold" />
          </>
        )}
      </div>

      {/* ── Main grid ── */}
      <div className="grid gap-8 xl:grid-cols-[1fr_340px]">

        {/* Left column */}
        <div className="space-y-8">

          {/* Primary actions */}
          <div>
            <SectionHead>What would you like to do?</SectionHead>
            <div className="grid gap-3 sm:grid-cols-2">
              <FeatureTile icon={MessageCircle} label="Ask the assistant"     desc="Plain-language answers with cited law sections" to="/app/ask"        accent="deep"  size="lg" badge="AI" />
              <FeatureTile icon={FileText}      label="Prepare a document"    desc="Rent agreements, affidavits, NOCs and more"    to="/app/documents"   accent="gold"  size="lg" />
              <FeatureTile icon={Signpost}      label="Where to complain"     desc="Find the right authority and draft an application" to="/app/complaints" accent="green" />
              <FeatureTile icon={Scale}         label="Find a verified lawyer" desc="Browse, filter and book a consultation"       to="/app/lawyers"     accent="gold"  />
              <FeatureTile icon={Briefcase}     label="Case tracker"          desc="Hearings, deadlines and secure file storage"   to="/app/cases"       accent="green" />
              <FeatureTile icon={Gavel}         label="Court judgments"       desc="Search reported decisions with cited sections" to="/app/judgments"   accent="gold"  />
            </div>
          </div>

          {/* Law library spotlight */}
          <div
            className="relative overflow-hidden rounded-[22px] border border-line/60 bg-surface p-7"
          >
            <div className="pointer-events-none absolute right-0 top-0 h-full w-1/2 opacity-[0.04]"
              style={{ background: 'radial-gradient(circle at 80% 50%, #0e4d3a, transparent)' }} />
            <div className="relative flex flex-col gap-4 sm:flex-row sm:items-center">
              <div className="flex-1">
                <div className="mb-1 inline-flex items-center gap-1.5 text-[0.72rem] font-bold uppercase tracking-widest text-gold">
                  <BookOpenText className="size-3.5" /> Law library
                </div>
                <h3 className="font-sans text-[1.05rem] font-bold">27 acts · 3,400+ sections</h3>
                <p className="mt-1 text-sm text-muted">Search by keyword, section number, or describe your problem in plain words.</p>
              </div>
              <Link
                to="/app/laws"
                className="inline-flex shrink-0 items-center gap-2 rounded-full bg-brand px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-hover"
              >
                Search the law <ArrowRight className="size-4" />
              </Link>
            </div>
          </div>
        </div>

        {/* Right sidebar */}
        <div className="space-y-6">

          {/* Ask starters */}
          <div>
            <SectionHead action={{ label: 'Open assistant', to: '/app/ask' }}>Try asking</SectionHead>
            <div className="space-y-2">
              {[
                ['Can I get bail for a non-bailable offence?',       '/app/ask'],
                ['My landlord wants to evict me without notice.',     '/app/ask'],
                ['What does article 10-A say about fair trial?',     '/app/ask'],
                ['How does khula divorce work in Pakistan?',         '/app/ask'],
                ['My employer has not paid salary for 2 months.',    '/app/ask'],
              ].map(([t, to]) => <StarterQ key={t} text={t} to={to} />)}
            </div>
          </div>

          {/* Rights topics */}
          <div>
            <SectionHead action={{ label: 'All guides', to: '/app/rights' }}>Know your rights</SectionHead>
            <div className="flex flex-wrap gap-2">
              {[
                ['🚔','Arrest & police',  '/app/rights?topic=arrest'],
                ['🏠','Tenancy',          '/app/rights?topic=tenancy'],
                ['💼','Labour & wages',   '/app/rights?topic=labour'],
                ['⚖️','Family & divorce', '/app/rights?topic=family'],
                ['💻','Cyber crime',      '/app/rights?topic=cyber'],
                ['🛒','Consumer rights',  '/app/rights?topic=consumer'],
                ['📋','Property',         '/app/rights?topic=property'],
                ['🏛️','Constitution',     '/app/rights?topic=citizen'],
              ].map(([e, l, to]) => <TopicChip key={l} emoji={e} label={l} to={to} />)}
            </div>
          </div>

        </div>
      </div>
    </div>
  )
}

/* ══════════════════════════════════════════════════════════════════════════
   LAWYER DASHBOARD
══════════════════════════════════════════════════════════════════════════ */
function LawyerDashboard({ user }) {
  const first = user.full_name.split(' ')[0]
  const [stats, setStats]     = useState(null)
  const [pending, setPending] = useState([])

  useEffect(() => {
    Promise.all([
      api.get('/appointments').catch(() => []),
      api.get('/lawyer/slots').catch(() => []),
    ]).then(([appts, slots]) => {
      const arr  = Array.isArray(appts) ? appts : []
      const slotArr = Array.isArray(slots) ? slots : []
      setPending(arr.filter(a => a.status === 'pending').slice(0, 3))
      setStats({
        pending:   arr.filter(a => a.status === 'pending').length,
        confirmed: arr.filter(a => a.status === 'confirmed').length,
        completed: arr.filter(a => a.status === 'completed').length,
        slots:     slotArr.filter(s => !s.booked).length,
      })
    })
  }, [])

  return (
    <div className="space-y-10">

      {/* ── Hero ── */}
      <div
        className="relative overflow-hidden rounded-[28px] px-8 py-10 text-white sm:px-12"
        style={{ background: 'linear-gradient(130deg, #073b2c 0%, #0e4d3a 55%, #1c7a5a 100%)' }}
      >
        <div className="pointer-events-none absolute -right-20 -top-20 size-80 rounded-full border border-white/[0.07]" />
        <div className="pointer-events-none absolute -right-10 -top-10 size-56 rounded-full border border-white/[0.06]" />
        <div className="pointer-events-none absolute right-16 top-16 size-3 rounded-full bg-gold/60" />

        <div className="relative z-10 max-w-2xl">
          <div className="mb-3 inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-[0.78rem] font-semibold uppercase tracking-widest text-gold">
            <Scale className="size-3.5" /> Lawyer portal
          </div>
          <h1 className="!text-[clamp(1.8rem,3.5vw,2.6rem)] font-bold leading-tight text-white">
            Welcome back, {first}
          </h1>
          <p className="mt-3 max-w-lg text-[0.97rem] leading-relaxed text-white/65">
            Manage your consultations, set availability and research case law — all in one place.
          </p>
          {stats?.pending > 0 && (
            <Link
              to="/app/appointments"
              className="mt-6 inline-flex h-11 items-center gap-2 rounded-full bg-gold px-6 text-sm font-bold text-brand-deep transition hover:bg-gold-hover"
            >
              <Bell className="size-4" /> {stats.pending} pending {stats.pending === 1 ? 'request' : 'requests'}
            </Link>
          )}
        </div>
      </div>

      {/* ── KPI row ── */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {stats === null ? (
          [1,2,3,4].map(i => <div key={i} className="h-32 animate-pulse rounded-[20px] bg-line-soft" />)
        ) : (
          <>
            <KpiCard icon={Clock}         label="Pending"      value={stats.pending}   to="/app/appointments" accent={stats.pending > 0 ? 'danger' : 'green'} />
            <KpiCard icon={CalendarClock} label="Confirmed"    value={stats.confirmed} to="/app/appointments" accent="green" />
            <KpiCard icon={Star}          label="Completed"    value={stats.completed} to="/app/appointments" accent="gold" />
            <KpiCard icon={CalendarDays}  label="Open slots"   value={stats.slots}     to="/app/availability" accent="gold" />
          </>
        )}
      </div>

      {/* ── Main grid ── */}
      <div className="grid gap-8 xl:grid-cols-[1fr_320px]">

        <div className="space-y-8">

          {/* Pending requests preview */}
          {pending.length > 0 && (
            <div>
              <SectionHead action={{ label: 'View all', to: '/app/appointments' }}>Pending requests</SectionHead>
              <div className="divide-y divide-line-soft overflow-hidden rounded-[18px] border border-line/70 bg-surface">
                {pending.map(a => (
                  <Link
                    key={a.id}
                    to="/app/appointments"
                    className="flex items-center gap-4 px-5 py-4 transition hover:bg-brand-tint"
                  >
                    <div className="grid size-10 shrink-0 place-items-center rounded-full bg-brand-tint text-sm font-bold text-brand">
                      {a.with?.name?.split(' ').map(w => w[0]).slice(0,2).join('')}
                    </div>
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-semibold">{a.with?.name}</p>
                      <p className="truncate text-xs text-muted">{a.issue_summary?.slice(0, 60)}…</p>
                    </div>
                    <span className="shrink-0 rounded-full bg-gold/15 px-2.5 py-1 text-[11px] font-semibold text-brass">Pending</span>
                  </Link>
                ))}
              </div>
            </div>
          )}

          {/* Quick actions */}
          <div>
            <SectionHead>Quick actions</SectionHead>
            <div className="grid gap-3 sm:grid-cols-2">
              <FeatureTile icon={CalendarClock} label="Appointment requests" desc="Accept, decline or reschedule consultations" to="/app/appointments" accent="deep"  size="lg" />
              <FeatureTile icon={CalendarDays}  label="Set availability"     desc="Publish weekly consultation slots"           to="/app/availability" accent="gold"  size="lg" />
              <FeatureTile icon={Briefcase}     label="Shared cases"         desc="Cases clients have shared with you"         to="/app/cases"        accent="green" />
              <FeatureTile icon={Gavel}         label="Research judgments"   desc="Search and annotate case law"               to="/app/judgments"    accent="gold"  />
            </div>
          </div>

        </div>

        {/* Right sidebar */}
        <div className="space-y-6">

          {/* Research tools */}
          <div>
            <SectionHead>Research</SectionHead>
            <div className="space-y-2.5">
              {[
                [BookOpenText, 'Law library',      '/app/laws',      '27 acts · 3,400+ sections', 'green'],
                [Gavel,        'Court judgments',  '/app/judgments', 'Search case law',            'gold' ],
                [GraduationCap,'Rights guides',    '/app/rights',    'Guides & legal glossary',    'green'],
                [Search,       'Landmark cases',   '/app/judgments', 'Find similar situations',    'gold' ],
              ].map(([Icon, label, to, sub, accent]) => (
                <FeatureTile key={to+label} icon={Icon} label={label} desc={sub} to={to} accent={accent} />
              ))}
            </div>
          </div>

          {/* Profile reminder */}
          <div className="rounded-[18px] border border-gold/30 bg-brass-tint/40 p-5">
            <div className="mb-2 flex items-center gap-2">
              <TrendingUp className="size-4 text-brass" />
              <span className="text-sm font-bold text-brass">Build your profile</span>
            </div>
            <p className="text-xs text-muted">Add a bio, fee note and practice areas to attract more clients.</p>
            <Link to="/app/lawyer-profile" className="mt-3 inline-flex items-center gap-1.5 text-xs font-semibold text-brass hover:underline">
              Update profile <ArrowRight className="size-3" />
            </Link>
          </div>

        </div>
      </div>
    </div>
  )
}

/* ══════════════════════════════════════════════════════════════════════════
   ROOT EXPORT
══════════════════════════════════════════════════════════════════════════ */
export default function Dashboard() {
  const { user } = useAuth()
  if (user.role === 'admin')  return <Analytics />
  if (user.role === 'lawyer') return <LawyerDashboard user={user} />
  return <CitizenDashboard user={user} />
}
