import { useState } from 'react'
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  BookOpenText, Bell, Bookmark, Briefcase, CalendarClock, CalendarDays, FileText, Gavel, GraduationCap, LayoutDashboard,
  LogOut, Menu, MessageSquareText, Scale, ScrollText, Search, ShieldCheck, Signpost, UserRound, Users, X, ClipboardList, BarChart3, Flag,
} from 'lucide-react'
import { useAuth } from '../auth/AuthContext'
import { Disclaimer, cx } from './ui'
import { NotificationsProvider, useNotifications } from '../notifications/NotificationsContext'

function Bell_() {
  const { unread } = useNotifications()
  return (
    <Link to="/app/notifications" aria-label={unread ? `Notifications, ${unread} unread` : 'Notifications'} className="relative rounded-control p-2 hover:bg-line-soft">
      <Bell className="size-[18px]" />
      {unread > 0 && <span className="absolute right-0.5 top-0.5 grid min-w-4 place-items-center rounded-full bg-danger px-1 text-[10px] font-semibold leading-4 text-white">{unread > 9 ? '9+' : unread}</span>}
    </Link>
  )
}

const NAV = {
  citizen: [
    ['Overview', [['/app', 'Dashboard', LayoutDashboard, true]]],
    ['Understand the law', [
      ['/app/ask', 'Ask Qanoon Saathi', MessageSquareText],
      ['/app/laws', 'Laws', BookOpenText],
      ['/app/saved', 'Saved sections', Bookmark],
      ['/app/judgments', 'Judgments', Gavel],
      ['/app/rights', 'Know your rights', GraduationCap],
    ]],
    ['Get things done', [
      ['/app/documents', 'Documents', FileText],
      ['/app/complaints', 'Where to complain', Signpost],
      ['/app/cases', 'My cases', Briefcase],
      ['/app/lawyers', 'Find a lawyer', Scale],
      ['/app/appointments', 'Appointments', CalendarClock],
    ]],
  ],
  lawyer: [
    ['Practice', [
      ['/app', 'Dashboard', LayoutDashboard, true],
      ['/app/appointments', 'Appointments', CalendarClock],
      ['/app/availability', 'Availability', CalendarDays],
      ['/app/cases', 'Shared cases', Briefcase],
    ]],
    ['Research', [
      ['/app/laws', 'Laws', BookOpenText],
      ['/app/judgments', 'Judgments', Gavel],
    ]],
    ['Account', [['/app/lawyer-profile', 'Professional profile', UserRound]]],
  ],
  admin: [
    ['Administration', [
      ['/app', 'Overview', LayoutDashboard, true],
      ['/app/admin/laws', 'Law library', BookOpenText],
      ['/app/admin/judgments', 'Judgments', Gavel],
      ['/app/admin/lawyers', 'Lawyer verification', ShieldCheck],
      ['/app/admin/answers', 'Answer review', ClipboardList],
      ['/app/admin/users', 'Users', Users],
      ['/app/admin/audit', 'Audit log', ScrollText],
    ]],
    ['Reference', [['/app/laws', 'Browse laws', BookOpenText], ['/app/judgments', 'Judgments', Gavel]]],
  ],
}

function Brand({ to = '/', light }) {
  return (
    <Link to={to} className="flex items-center gap-2.5">
      <span className="block size-10 shrink-0 overflow-hidden rounded-full">
        <img src="/images/logo-mark.jpg" alt="" className="size-full scale-[1.6] object-cover" />
      </span>
      <span className={cx('font-serif text-[1.2rem] font-bold tracking-tight', light ? 'text-white' : 'text-brand')}>Qanoon Saathi</span>
    </Link>
  )
}

function SideNav({ onNavigate }) {
  const { user } = useAuth()
  const groups = NAV[user.role] || []
  return (
    <nav aria-label="Main" className="space-y-6">
      {groups.map(([heading, items]) => (
        <div key={heading}>
          <p className="mb-1.5 px-3 text-xs font-medium text-muted">{heading}</p>
          <ul className="space-y-0.5">
            {items.map(([to, label, Icon, end]) => (
              <li key={to}>
                <NavLink
                  to={to}
                  end={end}
                  onClick={onNavigate}
                  className={({ isActive }) =>
                    cx(
                      'group relative flex items-center gap-2.5 rounded-control px-3 py-2 text-sm transition-colors',
                      isActive ? 'bg-brand font-medium text-white' : 'text-ink/80 hover:bg-brand-tint',
                    )
                  }
                >
                  <Icon className="size-[18px] shrink-0" strokeWidth={1.75} aria-hidden />
                  {label}
                </NavLink>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </nav>
  )
}

export function AppLayout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const initials = user.full_name.split(' ').map((p) => p[0]).slice(0, 2).join('').toUpperCase()

  return (
    <NotificationsProvider>
    <div className="min-h-screen lg:grid lg:grid-cols-[260px_1fr]">
      <aside className="hidden border-r border-line bg-surface lg:block">
        <div className="sticky top-0 flex h-screen flex-col px-4 py-5">
          <div className="px-3 pb-6"><Brand to="/app" /></div>
          <div className="-mx-1 flex-1 overflow-y-auto px-1"><SideNav /></div>
          <div className="mt-4 border-t border-line-soft px-3 pt-4"><Disclaimer /></div>
        </div>
      </aside>

      {open && (
        <div className="fixed inset-0 z-40 lg:hidden" role="dialog" aria-modal="true" aria-label="Menu">
          <div className="absolute inset-0 bg-ink/40" onClick={() => setOpen(false)} />
          <div className="absolute inset-y-0 left-0 w-72 overflow-y-auto bg-surface px-4 py-5 shadow-xl">
            <div className="mb-6 flex items-center justify-between px-3">
              <Brand to="/app" />
              <button onClick={() => setOpen(false)} aria-label="Close menu" className="rounded p-1 hover:bg-line-soft"><X className="size-5" /></button>
            </div>
            <SideNav onNavigate={() => setOpen(false)} />
          </div>
        </div>
      )}

      <div className="min-w-0">
        <header className="sticky top-0 z-30 flex h-14 items-center gap-3 border-b border-line bg-paper/90 px-4 backdrop-blur sm:px-8">
          <button onClick={() => setOpen(true)} className="rounded p-1.5 hover:bg-line-soft lg:hidden" aria-label="Open menu">
            <Menu className="size-5" />
          </button>
          <div className="flex-1" />
          <Link to="/app/laws" className="flex h-9 items-center gap-2 rounded-control border border-line bg-surface px-3 text-sm text-muted hover:border-brand/40">
            <Search className="size-4" aria-hidden /> <span className="hidden sm:inline">Search the law</span>
          </Link>
          <Bell_ />
          <details className="relative">
            <summary className="flex cursor-pointer list-none items-center gap-2 rounded-control p-1 hover:bg-line-soft">
              <span className="grid size-8 place-items-center rounded-full bg-brand text-xs font-semibold text-white">{initials}</span>
            </summary>
            <div className="absolute right-0 mt-2 w-60 rounded-panel border border-line bg-surface p-1.5 shadow-lg">
              <div className="px-3 py-2">
                <p className="truncate text-sm font-medium">{user.full_name}</p>
                <p className="truncate text-xs text-muted">{user.email}</p>
              </div>
              <Link to="/app/profile" className="flex items-center gap-2 rounded-control px-3 py-2 text-sm hover:bg-line-soft"><UserRound className="size-4" /> Profile and settings</Link>
              <button
                onClick={async () => { await logout(); navigate('/login') }}
                className="flex w-full items-center gap-2 rounded-control px-3 py-2 text-left text-sm hover:bg-line-soft"
              >
                <LogOut className="size-4" /> Sign out
              </button>
            </div>
          </details>
        </header>
        <main className="mx-auto max-w-6xl px-4 py-8 sm:px-8"><Outlet /></main>
        <footer className="mt-4 border-t border-line bg-brand-deep">
          <div className="mx-auto grid max-w-6xl gap-8 px-4 py-10 sm:px-8 md:grid-cols-[2fr_1fr_1fr_1fr]">
            <div>
              <div className="flex items-center gap-2.5">
                <span className="block size-8 shrink-0 overflow-hidden rounded-full">
                  <img src="/images/logo-mark.jpg" alt="" className="size-full scale-[1.6] object-cover" />
                </span>
                <span className="font-serif text-[1.1rem] font-bold tracking-tight text-white">Qanoon Saathi</span>
              </div>
              <p className="mt-2.5 max-w-xs text-[0.85rem] text-white/60">
                Companion in law. Plain-language access to Pakistani statutes, with the section shown every time.
              </p>
            </div>
            <div>
              <h4 className="mb-2 text-sm font-bold text-gold">Research</h4>
              <ul className="space-y-1.5 text-[0.85rem] text-white/60">
                <li><Link className="hover:text-white" to="/app/ask">AI assistant</Link></li>
                <li><Link className="hover:text-white" to="/app/laws">Law library</Link></li>
                <li><Link className="hover:text-white" to="/app/judgments">Judgments</Link></li>
                <li><Link className="hover:text-white" to="/app/rights">Know your rights</Link></li>
              </ul>
            </div>
            <div>
              <h4 className="mb-2 text-sm font-bold text-gold">Tools</h4>
              <ul className="space-y-1.5 text-[0.85rem] text-white/60">
                <li><Link className="hover:text-white" to="/app/documents">Documents</Link></li>
                <li><Link className="hover:text-white" to="/app/complaints">Complaint navigator</Link></li>
                <li><Link className="hover:text-white" to="/app/cases">Case tracker</Link></li>
                <li><Link className="hover:text-white" to="/app/lawyers">Find a lawyer</Link></li>
              </ul>
            </div>
            <div>
              <h4 className="mb-2 text-sm font-bold text-gold">Account</h4>
              <ul className="space-y-1.5 text-[0.85rem] text-white/60">
                <li><Link className="hover:text-white" to="/app/profile">Profile & settings</Link></li>
                <li><Link className="hover:text-white" to="/app/appointments">Appointments</Link></li>
                <li><Link className="hover:text-white" to="/app/saved">Saved sections</Link></li>
              </ul>
            </div>
          </div>
          <p className="mx-auto max-w-6xl border-t border-white/10 px-4 py-4 text-[0.78rem] text-white/40 sm:px-8">
            Qanoon Saathi gives legal information, not legal advice, and does not replace a licensed advocate. · COMSATS University Islamabad · CSC-336 Web Technologies
          </p>
        </footer>
      </div>
    </div>
    </NotificationsProvider>
  )
}

const PUBLIC_LINKS = [['/laws', 'Law library'], ['/login', 'Ask AI'], ['/login', 'Documents'], ['/login', 'Lawyers'], ['/login', 'Judgments'], ['/login', 'Where to complain'], ['/login', 'Know your rights']]

export function PublicLayout() {
  const { user } = useAuth()
  const [open, setOpen] = useState(false)
  const target = (path, label) => {
    if (!user) return path
    const map = { 'Ask AI': '/app/ask', Documents: '/app/documents', Lawyers: '/app/lawyers', Judgments: '/app/judgments', 'Where to complain': '/app/complaints', 'Know your rights': '/app/rights', 'Law library': '/laws' }
    return map[label] || path
  }
  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-50 border-b border-line bg-paper/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-8">
          <Brand />
          <button onClick={() => setOpen(!open)} aria-label="Menu" aria-expanded={open} className="rounded p-2 hover:bg-brand-tint xl:hidden">
            {open ? <X className="size-5" /> : <Menu className="size-5" />}
          </button>
          <nav aria-label="Main" className={cx('items-center gap-1 text-[0.92rem] font-medium xl:flex', open ? 'absolute left-0 right-0 top-full flex flex-col items-stretch gap-1 border-b border-line bg-paper px-4 pb-4 pt-2' : 'hidden')}>
            {PUBLIC_LINKS.map(([to, label]) => (
              <Link key={label} to={target(to, label)} onClick={() => setOpen(false)} className="rounded-control px-3 py-2 hover:bg-brand-tint">{label}</Link>
            ))}
            {user ? (
              <Link to="/app" className="rounded-full bg-brand px-5 py-2 text-center font-semibold text-white hover:bg-brand-hover">Open dashboard</Link>
            ) : (
              <>
                <Link to="/login" onClick={() => setOpen(false)} className="rounded-full bg-brand px-5 py-2 text-center font-semibold text-white hover:bg-brand-hover">Sign in</Link>
              </>
            )}
          </nav>
        </div>
      </header>
      <div className="flex-1"><Outlet /></div>
      <footer className="bg-brand-deep text-[#cfe3d7]">
        <div className="mx-auto grid max-w-7xl gap-10 px-4 py-14 sm:px-8 md:grid-cols-[2fr_1fr_1fr]">
          <div>
            <Brand light />
            <p className="mt-3 max-w-sm text-[0.93rem]">Companion in law. Plain-language access to Pakistani statutes, with the section shown every time.</p>
          </div>
          <div>
            <h4 className="mb-2 font-sans text-base font-bold text-gold">Tools</h4>
            <ul className="space-y-1 text-[0.93rem]">
              <li><Link className="hover:text-white" to={user ? '/app/ask' : '/login'}>AI legal assistant</Link></li>
              <li><Link className="hover:text-white" to="/laws">Law library</Link></li>
              <li><Link className="hover:text-white" to={user ? '/app/documents' : '/login'}>Document generator</Link></li>
              <li><Link className="hover:text-white" to={user ? '/app/judgments' : '/login'}>Judgment search</Link></li>
            </ul>
          </div>
          <div>
            <h4 className="mb-2 font-sans text-base font-bold text-gold">Help</h4>
            <ul className="space-y-1 text-[0.93rem]">
              <li><Link className="hover:text-white" to={user ? '/app/lawyers' : '/login'}>Find a lawyer</Link></li>
              <li><Link className="hover:text-white" to={user ? '/app/complaints' : '/login'}>Complaint navigator</Link></li>
              <li><Link className="hover:text-white" to={user ? '/app/rights' : '/login'}>Know your rights</Link></li>
              <li><Link className="hover:text-white" to="/login">Sign in</Link></li>
            </ul>
          </div>
        </div>
        <p className="mx-auto max-w-7xl border-t border-white/15 px-4 py-5 text-[0.82rem] sm:px-8">
          Qanoon Saathi gives legal information, not legal advice, and does not replace a licensed advocate. COMSATS University Islamabad · CSC-336 Web Technologies.
        </p>
      </footer>
    </div>
  )
}

export function AuthCard({ title, subtitle, children, footer }) {
  return (
    <div className="grid min-h-[calc(100vh-4rem)] lg:grid-cols-2">
      <img src="/images/auth-side-illustration.jpg" alt="A court building protected by a shield and scales of justice" className="hidden h-full max-h-[calc(100vh-4rem)] w-full object-cover lg:block" />
      <div className="flex items-center justify-center px-4 py-10 sm:px-8">
        <div className="w-full max-w-md">
          <h1 className="!text-[1.9rem]">{title}</h1>
          {subtitle && <p className="mt-1.5 text-muted">{subtitle}</p>}
          <div className="mt-6 rounded-panel border border-line bg-surface p-6">{children}</div>
          {footer && <p className="mt-4 text-center text-sm text-muted">{footer}</p>}
        </div>
      </div>
    </div>
  )
}
