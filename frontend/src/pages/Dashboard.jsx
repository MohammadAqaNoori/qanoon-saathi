import { Link } from 'react-router-dom'
import { BookOpenText, CalendarClock, FileText, Scale, Signpost, ShieldCheck, Gavel, Briefcase, CalendarDays, MessageCircle } from 'lucide-react'
import { useAuth } from '../auth/AuthContext'
import { PageHeader, Panel } from '../components/ui'
import Analytics from './admin/Analytics'

const ACTIONS = {
  citizen: [
    [MessageCircle, 'Ask the assistant', 'Describe your situation and get the relevant law sections.', '/app/ask'],
    [BookOpenText, 'Look up a law', 'Search sections by problem or section number.', '/app/laws'],
    [FileText, 'Prepare a document', 'Rent agreement, affidavit, legal notice and more.', '/app/documents'],
    [Signpost, 'Find where to complain', 'Get the right office and an application draft.', '/app/complaints'],
    [Scale, 'Find a lawyer', 'Compare verified advocates and book a slot.', '/app/lawyers'],
    [Gavel, 'Search judgments', 'Look up court decisions and case law.', '/app/judgments'],
  ],
  lawyer: [
    [CalendarClock, 'Appointment requests', 'Accept, decline or reschedule.', '/app/appointments'],
    [CalendarDays, 'Set your availability', 'Publish weekly consultation slots.', '/app/availability'],
    [Briefcase, 'Shared cases', 'Cases clients have shared with you.', '/app/cases'],
    [Gavel, 'Research judgments', 'Search and annotate case law.', '/app/judgments'],
  ],
  admin: [
    [ShieldCheck, 'Verify lawyers', 'Review pending bar council applications.', '/app/admin/lawyers'],
    [BookOpenText, 'Manage the law library', 'Upload acts and amendments.', '/app/admin/laws'],
    [FileText, 'Review flagged answers', 'Check answers users marked unhelpful.', '/app/admin/answers'],
    [Gavel, 'Audit log', 'See every administrative action.', '/app/admin/audit'],
  ],
}

export default function Dashboard() {
  const { user } = useAuth()
  const first = user.full_name.split(' ')[0]
  if (user.role === 'admin') return <Analytics />
  return (
    <>
      <PageHeader title={`Welcome, ${first}`}>
        {user.role === 'citizen' && 'What would you like to do today?'}
        {user.role === 'lawyer' && 'Here is what needs your attention.'}
        {user.role === 'admin' && 'Platform overview and review queues.'}
      </PageHeader>
      <Panel>
        <ul className="divide-y divide-line-soft">
          {ACTIONS[user.role].map(([Icon, title, text, to]) => (
            <li key={to}>
              <Link to={to} className="flex items-center gap-4 px-5 py-4 transition-colors hover:bg-paper">
                <span className="grid size-10 place-items-center rounded-control bg-brand-tint text-brand"><Icon className="size-5" strokeWidth={1.75} aria-hidden /></span>
                <span>
                  <span className="block font-medium">{title}</span>
                  <span className="block text-sm text-muted">{text}</span>
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </Panel>
    </>
  )
}
