import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { BookOpen, CheckCircle2, Search, XCircle } from 'lucide-react'
import { api } from '../../lib/api'
import { useAuth } from '../../auth/AuthContext'
import { Alert, Badge, Button, EmptyState, Input, PageHeader, Panel, Spinner, cx } from '../../components/ui'

const TABS = [['guides', 'Guides'], ['glossary', 'Glossary'], ['quiz', 'Quiz'], ['scenarios', 'Scenarios']]

function Today() {
  const [s, setS] = useState(null)
  useEffect(() => { api.get('/rights/today').then(setS).catch(() => {}) }, [])
  if (!s) return null
  return (
    <Panel className="mb-6 border-brass/30 bg-brass-tint/50 p-5">
      <p className="text-xs font-medium uppercase tracking-wide text-brass">Law of the day</p>
      <Link to={`/app/laws/sections/${s.id}`} className="mt-1 block font-serif text-lg font-semibold hover:text-brand">{s.act} {s.section_no}. {s.title}</Link>
      <p className="statute mt-1 line-clamp-3 !text-[0.95rem]">{s.body}</p>
      <button onClick={() => { const u = `${window.location.origin}/app/laws/sections/${s.id}`; (navigator.share ? navigator.share({ title: 'Law of the day', url: u }) : navigator.clipboard.writeText(u)).catch(() => {}) }} className="mt-2 text-sm font-medium text-brand hover:underline">Share this</button>
    </Panel>
  )
}

function Guides() {
  const { user } = useAuth() || {}
  const [topics, setTopics] = useState([])
  const [topic, setTopic] = useState('')
  const [lang, setLang] = useState(user?.language === 'ur' ? 'ur' : 'en')
  const [list, setList] = useState(null)
  const [read, setRead] = useState([])
  const [strength, setStrength] = useState([])
  useEffect(() => { api.get('/rights/topics').then(setTopics); api.get('/rights/progress').then((p) => { setRead(p.guides_read); setStrength(p.by_topic || []) }).catch(() => {}) }, [])
  useEffect(() => { api.get(`/rights/guides?lang=${lang}${topic ? `&topic=${topic}` : ''}`).then(setList) }, [lang, topic])
  return (
    <>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Topic">
          {[{ key: '', label: 'All topics' }, ...topics].map((t) => (
            <button key={t.key} aria-pressed={topic === t.key} onClick={() => setTopic(t.key)} className={cx('rounded-full border px-3 py-1 text-sm', topic === t.key ? 'border-brand bg-brand-tint text-brand' : 'border-line hover:bg-line-soft')}>{t.label}</button>
          ))}
        </div>
        <div className="flex rounded-control border border-line text-sm" role="group" aria-label="Language">
          {[['en', 'English'], ['ur', 'اردو']].map(([k, l]) => <button key={k} aria-pressed={lang === k} onClick={() => setLang(k)} className={cx('px-3 py-1.5', lang === k ? 'bg-brand text-white' : 'hover:bg-line-soft', k === 'ur' && 'font-urdu')}>{l}</button>)}
        </div>
      </div>
      {!list ? <Spinner /> : list.length ? (
        <ul className="grid gap-3 md:grid-cols-2">
          {list.map((g) => (
            <li key={g.slug}><Link to={`/app/rights/guides/${g.slug}?lang=${g.language}`} className="block h-full rounded-panel border border-line bg-surface p-5 hover:border-brand/40" dir={g.language === 'ur' ? 'rtl' : undefined}>
              <div className="flex items-start justify-between gap-2"><h2 className={cx('!font-sans !text-base !font-semibold !tracking-normal', g.language === 'ur' && 'font-urdu leading-loose')}>{g.title}</h2>{read.includes(g.slug) && <CheckCircle2 className="size-4 shrink-0 text-ok" aria-label="Read" />}</div>
              <p className={cx('mt-1 text-sm text-muted', g.language === 'ur' && 'font-urdu leading-loose')}>{g.summary}</p></Link></li>
          ))}
        </ul>
      ) : <Panel><EmptyState icon={BookOpen} title="No guides here yet">Try another topic.</EmptyState></Panel>}
      {strength.length > 0 && <Panel className="mt-6 p-5"><h2 className="mb-3 !font-sans !text-base !font-semibold !tracking-normal">Your quiz strengths by topic</h2>
        <ul className="space-y-2">{strength.map((t) => { const pct = t.max ? Math.round((t.score / t.max) * 100) : 0; return <li key={t.topic} className="text-sm"><div className="flex justify-between"><span className="capitalize">{t.topic.replace(/[-_]/g, ' ')}</span><span className="text-muted">{pct}%{pct < 60 ? ' · worth revisiting' : ''}</span></div><div className="mt-1 h-1.5 rounded bg-line-soft"><div className={cx('h-full rounded', pct < 60 ? 'bg-brass' : 'bg-brand')} style={{ width: `${pct}%` }} /></div></li> })}</ul></Panel>}
    </>
  )
}

function Glossary() {
  const [q, setQ] = useState('')
  const [rows, setRows] = useState(null)
  useEffect(() => { const t = setTimeout(() => api.get(`/rights/glossary?q=${encodeURIComponent(q)}`).then(setRows), 200); return () => clearTimeout(t) }, [q])
  return (
    <>
      <div className="mb-4 max-w-md"><Input label="Search terms" placeholder="e.g. bail, ضمانت" value={q} onChange={(e) => setQ(e.target.value)} /></div>
      {!rows ? <Spinner /> : rows.length ? (
        <Panel><dl className="divide-y divide-line-soft">{rows.map((t) => (
          <div key={t.id} className="px-5 py-3.5"><dt className="flex flex-wrap items-baseline gap-2 font-medium">{t.term}{t.term_ur && <span className="font-urdu text-muted" dir="rtl">{t.term_ur}</span>}</dt>
            <dd className="mt-0.5 text-sm text-ink/80">{t.definition}{t.section_id && <Link to={`/app/laws/sections/${t.section_id}`} className="ml-2 text-brand hover:underline">Read the section</Link>}</dd></div>
        ))}</dl></Panel>
      ) : <Panel><EmptyState icon={Search} title="No matching terms" /></Panel>}
    </>
  )
}

function Quiz() {
  const [topics, setTopics] = useState([])
  const [topic, setTopic] = useState('')
  const [qs, setQs] = useState(null)
  const [picks, setPicks] = useState({})
  const [res, setRes] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => { api.get('/rights/topics').then(setTopics) }, [])
  const start = () => { setRes(null); setPicks({}); setQs(null); api.get(`/rights/quiz?n=5${topic ? `&topic=${topic}` : ''}`).then(setQs) }
  useEffect(start, [topic])
  async function submit() {
    setError('')
    try { setRes(await api.post('/rights/quiz/submit', { answers: picks, topic: topic || null })) } catch (e) { setError(e.message) }
  }
  const graded = (id) => res?.results.find((r) => r.id === id)
  return (
    <div className="max-w-2xl space-y-4">
      <div className="flex flex-wrap gap-1.5" role="group" aria-label="Quiz topic">
        {[{ key: '', label: 'Mixed' }, ...topics].map((t) => <button key={t.key} aria-pressed={topic === t.key} onClick={() => setTopic(t.key)} className={cx('rounded-full border px-3 py-1 text-sm', topic === t.key ? 'border-brand bg-brand-tint text-brand' : 'border-line hover:bg-line-soft')}>{t.label}</button>)}
      </div>
      {error && <Alert tone="error">{error}</Alert>}
      {res && <Alert tone={res.score === res.total ? 'success' : 'info'}>You scored {res.score} out of {res.total}.</Alert>}
      {!qs ? <Spinner /> : qs.map((q, i) => {
        const g = graded(q.id)
        return (
          <Panel key={q.id} className="p-5">
            <fieldset disabled={!!res}>
              <legend className="mb-3 font-medium">{i + 1}. {q.question}</legend>
              <div className="space-y-2">{q.options.map((o, k) => (
                <label key={k} className={cx('flex cursor-pointer items-center gap-3 rounded-control border px-4 py-2.5 text-sm', g && k === g.correct_index ? 'border-ok bg-ok-tint' : g && picks[q.id] === k ? 'border-danger bg-danger-tint' : picks[q.id] === k ? 'border-brand bg-brand-tint' : 'border-line hover:bg-paper')}>
                  <input type="radio" name={q.id} checked={picks[q.id] === k} onChange={() => setPicks((p) => ({ ...p, [q.id]: k }))} /> {o}
                  {g && k === g.correct_index && <CheckCircle2 className="ml-auto size-4 text-ok" aria-label="Correct answer" />}{g && picks[q.id] === k && k !== g.correct_index && <XCircle className="ml-auto size-4 text-danger" aria-label="Your answer" />}
                </label>))}</div>
            </fieldset>
            {g && <p className="mt-3 text-sm text-ink/80">{g.explanation}{g.section && <Link to={`/app/laws/sections/${g.section.id}`} className="ml-2 text-brand hover:underline">{g.section.label}</Link>}</p>}
          </Panel>
        )
      })}
      {qs && (res ? <Button onClick={start}>Try another set</Button> : <Button onClick={submit} disabled={Object.keys(picks).length < qs.length}>Check my answers</Button>)}
    </div>
  )
}

function Scenarios() {
  const [list, setList] = useState(null)
  const [done, setDone] = useState({})
  useEffect(() => { api.get('/rights/scenarios').then(setList) }, [])
  async function choose(s, index) {
    const r = await api.post(`/rights/scenarios/${s.id}/choose`, { index })
    setDone((d) => ({ ...d, [s.id]: { index, ...r } }))
  }
  if (!list) return <Spinner />
  return (
    <div className="grid max-w-3xl gap-4">
      {list.map((s) => {
        const d = done[s.id]
        return (
          <Panel key={s.id} className="p-5">
            <div className="flex items-center gap-2"><h2 className="!font-sans !text-base !font-semibold !tracking-normal">{s.title}</h2><Badge tone="neutral">{s.topic}</Badge></div>
            <p className="mt-2">{s.situation}</p>
            <p className="mb-2 mt-4 text-sm font-medium">What would you do?</p>
            <div className="space-y-2">{s.choices.map((c, i) => (
              <button key={i} disabled={!!d} onClick={() => choose(s, i)} className={cx('block w-full rounded-control border px-4 py-2.5 text-left text-sm', d && i === d.best_index ? 'border-ok bg-ok-tint' : d && i === d.index ? 'border-danger bg-danger-tint' : 'border-line hover:bg-paper disabled:opacity-70')}>{c}</button>))}</div>
            {d && <div className="mt-3"><Alert tone={d.correct ? 'success' : 'warn'}><p>{d.outcome}</p>{!d.correct && d.best_outcome && <p className="mt-1"><span className="font-medium">Better choice: </span>{d.best_outcome}</p>}{d.section && <Link className="mt-1 inline-block underline" to={`/app/laws/sections/${d.section.id}`}>Read {d.section.label}</Link>}</Alert></div>}
          </Panel>
        )
      })}
    </div>
  )
}

export default function RightsHome() {
  const [params, setParams] = useSearchParams()
  const tab = params.get('tab') || 'guides'
  return (
    <>
      <PageHeader title="Know your rights">Short guides in English and Urdu, a legal glossary, and practice questions. General information, not legal advice.</PageHeader>
      <Today />
      <div role="tablist" className="mb-5 flex gap-1 border-b border-line">
        {TABS.map(([k, l]) => <button key={k} role="tab" aria-selected={tab === k} onClick={() => setParams({ tab: k })} className={cx('-mb-px border-b-2 px-4 py-2.5 text-sm font-medium', tab === k ? 'border-brand text-brand' : 'border-transparent text-muted hover:text-ink')}>{l}</button>)}
      </div>
      {tab === 'guides' && <Guides />}{tab === 'glossary' && <Glossary />}{tab === 'quiz' && <Quiz />}{tab === 'scenarios' && <Scenarios />}
    </>
  )
}
