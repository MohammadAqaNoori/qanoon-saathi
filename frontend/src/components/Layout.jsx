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

function Brand({ to = '/' }) {
  return (
    <Link to={to} className="flex items-center gap-2.5">
      <img src="/favicon.svg" alt="" className="size-7" />
      <span className="font-serif text-[1.125rem] font-semibold tracking-tight">Qanoon Saathi</span>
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
                      isActive ? 'bg-brand-tint font-medium text-brand' : 'text-ink/80 hover:bg-line-soft',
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
      </div>
    </div>
    </NotificationsProvider>
  )
}

export function PublicLayout() {
  const { user } = useAuth()
  return (
    <div className="flex min-h-screen flex-col">
      <header className="border-b border-line bg-paper">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-8">
          <Brand />
          <nav className="flex items-center gap-1.5 text-sm">
            <Link to="/laws" className="hidden rounded-control px-3 py-2 hover:bg-line-soft sm:block">Browse laws</Link>
            {user ? (
              <Link to="/app" className="rounded-control bg-brand px-4 py-2 font-medium text-white hover:bg-brand-hover">Open dashboard</Link>
            ) : (
              <>
                <Link to="/login" className="rounded-control px-3 py-2 hover:bg-line-soft">Sign in</Link>
                <Link to="/register" className="rounded-control bg-brand px-4 py-2 font-medium text-white hover:bg-brand-hover">Create account</Link>
              </>
            )}
          </nav>
        </div>
      </header>
      <div className="flex-1"><Outlet /></div>
      <footer className="border-t border-line bg-surface">
        <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 py-8 sm:px-8 md:flex-row md:items-start md:justify-between">
          <div className="max-w-md"><Brand /><div className="mt-3"><Disclaimer /></div></div>
          <p className="text-sm text-muted">Built for CSC-336 Web Technologies at COMSATS University Islamabad.</p>
        </div>
      </footer>
    </div>
  )
}

export function AuthCard({ title, subtitle, children, footer }) {
  return (
    <div className="mx-auto grid min-h-[calc(100vh-4rem)] max-w-6xl place-items-center px-4 py-10 sm:px-8">
      <div className="w-full max-w-md">
        <h1 className="!text-[1.75rem]">{title}</h1>
        {subtitle && <p className="mt-1.5 text-muted">{subtitle}</p>}
        <div className="mt-6 rounded-panel border border-line bg-surface p-6">{children}</div>
        {footer && <p className="mt-4 text-center text-sm text-muted">{footer}</p>}
      </div>
    </div>
  )
}
