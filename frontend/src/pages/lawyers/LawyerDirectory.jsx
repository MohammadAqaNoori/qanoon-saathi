import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { BadgeCheck, MapPin, Scale } from 'lucide-react'
import { api } from '../../lib/api'
import { categoryLabel, LANGUAGES, PRACTICE_AREAS } from '../../lib/constants'
import { Alert, Badge, EmptyState, Input, PageHeader, Panel, Select, Spinner } from '../../components/ui'
import { Rating } from '../../components/Stars'

export default function LawyerDirectory() {
  const [f, setF] = useState({ city: '', area: '', language: '', min_experience: '', sort: 'rating' })
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const set = (k) => (e) => setF((x) => ({ ...x, [k]: e.target.value }))

  useEffect(() => {
    const q = new URLSearchParams(Object.entries(f).filter(([, v]) => v !== ''))
    const t = setTimeout(() => api.get(`/lawyers?${q}`).then((d) => { setData(d); setError('') }).catch((e) => setError(e.message)), 250)
    return () => clearTimeout(t)
  }, [f])

  return (
    <>
      <PageHeader image="lawyer-directory-banner" title="Find a lawyer">Every lawyer listed here has had their bar council details checked by our team before appearing.</PageHeader>
      <Panel className="mb-5 grid gap-4 p-5 sm:grid-cols-2 lg:grid-cols-5">
        <Input label="City" value={f.city} onChange={set('city')} placeholder="e.g. Lahore" />
        <Select label="Practice area" value={f.area} onChange={set('area')}>
          <option value="">Any</option>
          {PRACTICE_AREAS.map((a) => <option key={a} value={a}>{categoryLabel(a)}</option>)}
        </Select>
        <Select label="Language" value={f.language} onChange={set('language')}>
          <option value="">Any</option>
          {LANGUAGES.map((a) => <option key={a}>{a}</option>)}
        </Select>
        <Select label="Experience" value={f.min_experience} onChange={set('min_experience')}>
          <option value="">Any</option><option value="3">3+ years</option><option value="5">5+ years</option><option value="10">10+ years</option><option value="20">20+ years</option>
        </Select>
        <Select label="Sort by" value={f.sort} onChange={set('sort')}>
          <option value="rating">Highest rated</option><option value="experience">Most experienced</option><option value="name">Name</option>
        </Select>
      </Panel>
      {error && <Alert tone="error">{error}</Alert>}
      {!data && !error && <Spinner />}
      {data && (data.results.length ? (
        <>
          <p className="mb-3 text-sm text-muted" aria-live="polite">{data.total} {data.total === 1 ? 'lawyer' : 'lawyers'}</p>
          <ul className="grid gap-3 md:grid-cols-2">
            {data.results.map((l) => (
              <li key={l.id}>
                <Link to={`/app/lawyers/${l.id}`} className="block h-full rounded-panel border border-line bg-surface p-5 transition-colors hover:border-brand/40">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <h2 className="!font-sans !text-base !font-semibold !tracking-normal">{l.name}</h2>
                      <p className="mt-0.5 flex items-center gap-1 text-sm text-muted"><MapPin className="size-3.5" aria-hidden /> {l.city} · {l.experience_years} yrs</p>
                    </div>
                    <Rating value={l.rating_avg} count={l.rating_count} />
                  </div>
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {l.practice_areas.map((a) => <Badge key={a} tone="brand">{categoryLabel(a)}</Badge>)}
                  </div>
                  {l.bio && <p className="mt-3 line-clamp-2 text-sm text-ink/80">{l.bio}</p>}
                  <p className="mt-3 flex items-center gap-1 text-xs text-muted"><BadgeCheck className="size-3.5 text-ok" aria-hidden /> Bar council verified · {l.languages.join(', ')}</p>
                </Link>
              </li>
            ))}
          </ul>
        </>
      ) : (
        <Panel><EmptyState icon={Scale} title="No lawyers match">Try removing a filter. New lawyers appear as soon as they are verified.</EmptyState></Panel>
      ))}
    </>
  )
}
