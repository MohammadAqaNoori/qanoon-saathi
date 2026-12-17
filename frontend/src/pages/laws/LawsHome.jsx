import { useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { BookOpenText, Search, SearchX } from 'lucide-react'
import { api } from '../../lib/api'
import { useAuth } from '../../auth/AuthContext'
import { CATEGORY_LABELS, categoryLabel } from '../../lib/constants'
import { Alert, Badge, EmptyState, PageHeader, Panel, Spinner, cx } from '../../components/ui'
import { Highlight, sectionLabel } from './shared'

export default function LawsHome({ base, bare = false }) {
  const [params, setParams] = useSearchParams()
  const q = params.get('q') || ''
  const { user } = useAuth() || {}
  const category = params.has('category') ? params.get('category') : (!q && user?.default_category) || ''
  const [draft, setDraft] = useState(q)
  const [acts, setActs] = useState(null)
  const [results, setResults] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => { setDraft(q) }, [q])
  useEffect(() => { api.get('/laws/acts').then(setActs).catch((e) => setError(e.message)) }, [])

  useEffect(() => {
    if (!q) { setResults(null); return }
    const ctl = new AbortController()
    setResults(undefined); setError('')
    const qs = new URLSearchParams({ q, ...(category && { category }) })
    api.get(`/laws/search?${qs}`, { signal: ctl.signal }).then((d) => setResults(d.results)).catch((e) => { if (e.name !== 'AbortError') { setError(e.message); setResults([]) } })
    return () => ctl.abort()
  }, [q, category])

  const update = (next) => {
    const p = new URLSearchParams(params)
    Object.entries(next).forEach(([k, v]) => (v ? p.set(k, v) : p.delete(k)))
    setParams(p, { replace: true })
  }

  const present = useMemo(() => [...new Set((acts || []).map((a) => a.category))], [acts])
  const grouped = useMemo(() => {
    const g = {}
    ;(acts || []).filter((a) => !category || a.category === category).forEach((a) => (g[a.category] ||= []).push(a))
    return g
  }, [acts, category])

  const Wrapper = bare ? ({ children }) => <div className="mx-auto max-w-6xl px-4 py-10 sm:px-8">{children}</div> : ({ children }) => <>{children}</>

  return (
    <Wrapper>
      <PageHeader title="Laws of Pakistan">Search by problem, by section number such as “497” or “Article 25”, or browse an Act.</PageHeader>

      <form onSubmit={(e) => { e.preventDefault(); update({ q: draft.trim() }) }} role="search" className="mb-4 flex gap-2">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3.5 top-1/2 size-[18px] -translate-y-1/2 text-muted" aria-hidden />
          <input value={draft} onChange={(e) => setDraft(e.target.value)} aria-label="Search the law" placeholder="e.g. bail, tenant eviction, Article 10A"
            className="h-11 w-full rounded-control border border-line bg-surface pl-11 pr-3 focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20" />
        </div>
        <button className="h-11 rounded-control bg-brand px-5 text-sm font-medium text-white hover:bg-brand-hover">Search</button>
      </form>

      <div className="mb-6 flex flex-wrap gap-2" role="group" aria-label="Filter by area of law">
        {[['', 'All areas'], ...present.map((c) => [c, categoryLabel(c)])].map(([v, l]) => (
          <button key={v || 'all'} onClick={() => update({ category: v })} aria-pressed={category === v}
            className={cx('rounded-full border px-3 py-1 text-sm transition-colors', category === v ? 'border-brand bg-brand-tint font-medium text-brand' : 'border-line bg-surface hover:bg-line-soft')}>{l}</button>
        ))}
      </div>

      {error && <div className="mb-4"><Alert tone="error">{error}</Alert></div>}

      {q ? (
        results === undefined ? <Spinner label="Searching" /> : results?.length ? (
          <Panel>
            <p className="border-b border-line-soft px-5 py-3 text-sm text-muted">{results.length} result{results.length === 1 ? '' : 's'} for “{q}”</p>
            <ul className="divide-y divide-line-soft">
              {results.map((r) => (
                <li key={r.id}>
                  <Link to={`${base}/sections/${r.id}`} className="block px-5 py-4 hover:bg-paper">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-serif font-semibold">{sectionLabel(r.act, r.section_no)}</span>
                      <span className="text-sm text-muted">{r.act_title}</span>
                      {r.match === 'exact' && <Badge tone="brass">Exact match</Badge>}
                    </div>
                    <p className="mt-0.5 font-medium">{r.title}</p>
                    <p className="statute mt-1 !text-[0.95rem] !leading-relaxed text-ink/75 line-clamp-2"><Highlight text={r.snippet} /></p>
                  </Link>
                </li>
              ))}
            </ul>
          </Panel>
        ) : (
          <Panel><EmptyState icon={SearchX} title={`Nothing found for “${q}”`}>Try fewer or simpler words, a section number, or remove the area filter. The library holds only the Acts listed below.</EmptyState></Panel>
        )
      ) : acts === null ? <Spinner /> : (
        <div className="space-y-8">
          {Object.entries(CATEGORY_LABELS).filter(([c]) => grouped[c]).map(([c, label]) => (
            <section key={c} aria-labelledby={`cat-${c}`}>
              <h2 id={`cat-${c}`} className="mb-3 !text-lg">{label}</h2>
              <Panel>
                <ul className="divide-y divide-line-soft">
                  {grouped[c].map((a) => (
                    <li key={a.id}>
                      <Link to={`${base}/${a.id}`} className="flex items-start gap-4 px-5 py-4 hover:bg-paper">
                        <BookOpenText className="mt-1 size-5 shrink-0 text-brand" strokeWidth={1.75} aria-hidden />
                        <span className="flex-1">
                          <span className="block font-serif text-[1.05rem] font-semibold">{a.title}</span>
                          {a.description && <span className="mt-0.5 block max-w-2xl text-sm text-muted">{a.description}</span>}
                        </span>
                        <span className="shrink-0 text-sm text-muted">{a.section_count} sections</span>
                      </Link>
                    </li>
                  ))}
                </ul>
              </Panel>
            </section>
          ))}
        </div>
      )}
    </Wrapper>
  )
}
