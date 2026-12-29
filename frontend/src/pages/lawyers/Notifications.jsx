import { useEffect } from 'react'
import { Bell } from 'lucide-react'
import { Link } from 'react-router-dom'
import { ago } from '../../lib/format'
import { Button, EmptyState, PageHeader, Panel, Spinner, cx } from '../../components/ui'
import { useNotifications } from '../../notifications/NotificationsContext'

export default function Notifications() {
  const { items, unread, loaded, refresh, markAll, markOne } = useNotifications()
  useEffect(() => { refresh() }, [refresh])
  return (
    <>
      <PageHeader title="Notifications" actions={unread > 0 && <Button variant="secondary" onClick={markAll}>Mark all as read</Button>}>Updates about appointments, hearings and reviews.</PageHeader>
      {!loaded ? <Spinner /> : (
        <Panel>
          {items.length ? (
            <ul className="divide-y divide-line-soft">
              {items.map((n) => (
                <li key={n.id} className={cx('flex gap-3 px-5 py-4', !n.read && 'bg-brand-tint/40')}>
                  <span className={cx('mt-2 size-2 shrink-0 rounded-full', n.read ? 'bg-transparent' : 'bg-brand')} aria-label={n.read ? undefined : 'Unread'} />
                  <div className="flex-1">
                    <p className="font-medium">{n.title}</p>
                    <p className="text-sm text-ink/80">{n.body}</p>
                    <p className="mt-1 flex gap-3 text-xs text-muted">{ago(n.created_at)}
                      {n.link && <Link to={n.link} onClick={() => markOne(n.id)} className="text-brand hover:underline">Open</Link>}
                      {!n.read && <button onClick={() => markOne(n.id)} className="hover:text-ink">Mark as read</button>}</p>
                  </div>
                </li>
              ))}
            </ul>
          ) : <EmptyState icon={Bell} title="You’re all caught up">New notifications will appear here.</EmptyState>}
        </Panel>
      )}
    </>
  )
}
