import { useEffect, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { api } from '../../lib/api'
import { Alert, Badge, Spinner, cx } from '../../components/ui'

export default function GuidePage() {
  const { slug } = useParams()
  const [params, setParams] = useSearchParams()
  const lang = params.get('lang') || 'en'
  const [g, setG] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => { setG(null); api.get(`/rights/guides/${slug}?lang=${lang}`).then(setG).catch((e) => setError(e.message)) }, [slug, lang])
  useEffect(() => { api.post(`/rights/guides/${slug}/read`).catch(() => {}) }, [slug])
  if (error) return <Alert tone="error">{error}</Alert>
  if (!g) return <Spinner />
  const ur = g.language === 'ur'
  return (
    <>
      <Link to="/app/rights" className="mb-4 inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink"><ArrowLeft className="size-4" aria-hidden /> Know your rights</Link>
      <article className="mx-auto max-w-2xl" dir={ur ? 'rtl' : undefined}>
        <div className="mb-2 flex items-center gap-2"><Badge tone="brand">{g.topic}</Badge>
          {g.has_urdu && <button className="text-sm text-brand hover:underline" onClick={() => setParams({ lang: ur ? 'en' : 'ur' })}>{ur ? 'Read in English' : 'اردو میں پڑھیں'}</button>}</div>
        <h1 className={cx('!text-[1.9rem]', ur && 'font-urdu !leading-[1.9]')}>{g.title}</h1>
        <p className={cx('mt-2 text-lg text-muted', ur && 'font-urdu leading-loose')}>{g.summary}</p>
        <div className="mt-8 space-y-7">
          {g.body.map((b, i) => (
            <section key={i}>
              <h2 className={cx('!font-sans !text-lg !font-semibold !tracking-normal', ur && 'font-urdu leading-loose')}>{b.heading}</h2>
              <p className={cx('mt-1.5 leading-relaxed', ur ? 'font-urdu text-lg leading-[2.1]' : 'text-[16px]')}>{b.text}</p>
              {b.sections.length > 0 && <p className="mt-3 flex flex-wrap gap-1.5 text-xs">{b.sections.map((s) => <Link key={s.id} to={`/app/laws/sections/${s.id}`} dir="ltr"><Badge tone="neutral">{s.label}</Badge></Link>)}</p>}
            </section>
          ))}
        </div>
        <p className="mt-10 border-t border-line pt-4 text-[13px] text-muted" dir="ltr">General information, not legal advice. Laws differ by province and change over time.</p>
      </article>
    </>
  )
}
