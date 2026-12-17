import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { api } from '../../lib/api'
import { Alert, Input, Panel, Spinner } from '../../components/ui'
import { ActBadge } from './shared'

export default function ActPage({ base, bare = false }) {
  const { actId } = useParams()
  const [act, setAct] = useState(null)
  const [error, setError] = useState('')
  const [filter, setFilter] = useState('')

  useEffect(() => { setAct(null); api.get(`/laws/acts/${actId}`).then(setAct).catch((e) => setError(e.message)) }, [actId])

  const chapters = useMemo(() => {
    if (!act) return []
    const f = filter.trim().toLowerCase()
    if (!f) return act.chapters
    return act.chapters.map((c) => ({ ...c, sections: c.sections.filter((s) => s.section_no.toLowerCase() === f || s.section_no.toLowerCase().startsWith(f + '-') || s.title.toLowerCase().includes(f)) })).filter((c) => c.sections.length)
  }, [act, filter])

  const Wrapper = bare ? ({ children }) => <div className="mx-auto max-w-4xl px-4 py-10 sm:px-8">{children}</div> : ({ children }) => <>{children}</>
  if (error) return <Wrapper><Alert tone="error">{error}</Alert></Wrapper>
  if (!act) return <Spinner />

  return (
    <Wrapper>
      <Link to={base} className="mb-4 inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink"><ArrowLeft className="size-4" aria-hidden /> All laws</Link>
      <header className="mb-6">
        <ActBadge category={act.category} />
        <h1 className="mt-2 !text-[1.75rem]">{act.title}</h1>
        {act.description && <p className="mt-1.5 max-w-2xl text-muted">{act.description}</p>}
        <p className="mt-1 text-sm text-muted">{act.section_count} sections</p>
      </header>
      <div className="mb-4 max-w-sm"><Input aria-label="Find a section in this Act" placeholder="Find by number or title" value={filter} onChange={(e) => setFilter(e.target.value)} /></div>
      {chapters.length === 0 ? <Panel className="p-6 text-sm text-muted">No sections match “{filter}”.</Panel> : (
        <div className="space-y-3">
          {chapters.map((c, i) => (
            <details key={c.name || i} open={!!filter || chapters.length === 1 || i === 0} className="group rounded-panel border border-line bg-surface">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-3 px-5 py-3.5 font-medium hover:bg-paper">
                <span>{c.name || 'Provisions'}</span><span className="shrink-0 text-sm font-normal text-muted">{c.sections.length}</span>
              </summary>
              <ul className="divide-y divide-line-soft border-t border-line-soft">
                {c.sections.map((s) => (
                  <li key={s.id}>
                    <Link to={`${base}/sections/${s.id}`} className="flex gap-4 px-5 py-2.5 hover:bg-paper">
                      <span className="w-14 shrink-0 font-serif font-semibold text-brand">{s.section_no.replace('-', '')}</span>
                      <span>{s.title}</span>
                    </Link>
                  </li>
                ))}
              </ul>
            </details>
          ))}
        </div>
      )}
    </Wrapper>
  )
}
