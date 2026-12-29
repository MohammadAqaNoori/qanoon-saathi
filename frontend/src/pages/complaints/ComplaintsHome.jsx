import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Plus, Signpost } from 'lucide-react'
import { api } from '../../lib/api'
import { fmtDate } from '../../lib/format'
import { Alert, Badge, Button, EmptyState, PageHeader, Panel, Spinner } from '../../components/ui'

export default function ComplaintsHome() {
  const [list, setList] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => { api.get('/complaints').then(setList).catch((e) => setError(e.message)) }, [])
  return (
    <>
      <PageHeader image="complaint-navigator" title="Where to complain" actions={<Button as={Link} to="/app/complaints/new"><Plus className="size-4" aria-hidden /> New guide</Button>}>
        Answer a few questions and we’ll tell you which office handles your problem, what to bring, and write the application for you.
      </PageHeader>
      {error && <Alert tone="error">{error}</Alert>}
      {!list && !error && <Spinner />}
      {list && (
        <Panel>
          {list.length ? (
            <ul className="divide-y divide-line-soft">
              {list.map((c) => (
                <li key={c.id}>
                  <Link to={`/app/complaints/${c.id}`} className="flex items-center justify-between gap-3 px-5 py-4 hover:bg-paper">
                    <div><p className="font-medium">{c.label}</p><p className="text-sm text-muted">{c.forum} · {fmtDate(c.created_at)}</p></div>
                    <div className="flex items-center gap-3"><Badge tone={c.progress[0] === c.progress[1] ? 'ok' : 'neutral'}>{c.progress[0]} of {c.progress[1]} steps</Badge><ArrowRight className="size-4 text-muted" aria-hidden /></div>
                  </Link>
                </li>
              ))}
            </ul>
          ) : <EmptyState icon={Signpost} title="No guides yet" action={<Button as={Link} to="/app/complaints/new">Start a guide</Button>}>Not sure which office to go to? Start here.</EmptyState>}
        </Panel>
      )}
    </>
  )
}
