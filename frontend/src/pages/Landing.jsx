import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, Search } from 'lucide-react'
import { useAuth } from '../auth/AuthContext'
import { cx } from '../components/ui'

const EXAMPLES = ['cheque dishonoured', 'tenant eviction notice', 'unpaid salary', 'online harassment']

// [public path, app path, title, text, image, style]
const TILES = [
  ['/login', '/app/ask', 'AI legal assistant', 'Describe your situation. Get a plain answer with cited sections from the law library.', 'chat-empty-state', 'md:col-span-3 md:row-span-2'],
  ['/laws', '/app/laws', 'Law library', 'Search statutes by section number or in your own words. Save sections and add notes.', null, 'md:col-span-3 bg-brand text-white'],
  ['/login', '/app/judgments', 'Court judgments', 'See how courts applied the law, with a summary of facts, issue and decision.', null, 'md:col-span-3 bg-brand text-white'],
  ['/login', '/app/documents', 'Document generator', 'Rent agreements, affidavits, notices and more, ready to download.', 'document-generator', 'md:col-span-3 md:flex-row'],
  ['/login', '/app/documents', 'Contract analyzer', 'Upload a contract and see risky clauses flagged.', 'contract-analyzer', 'md:col-span-3 md:flex-row'],
  ['/login', '/app/cases', 'Case tracker', 'Hearing dates and reminders.', 'case-tracker-empty', 'md:col-span-2'],
  ['/login', '/app/complaints', 'Complaint navigator', 'Find the right office to approach.', 'complaint-navigator', 'md:col-span-2'],
  ['/login', '/app/lawyers', 'Verified lawyers', 'Book a consultation online.', 'lawyer-directory-banner', 'md:col-span-2'],
]

const STEPS = [
  ['You ask', 'Write your problem in your own words.'],
  ['We find the law', 'The assistant searches the statutes for the sections that match.'],
  ['You see the source', 'The answer lists each act and section. Tap one to read the text.'],
]

const RIGHTS = [
  ['rights-worker', 'Workers', 'Pay, contracts and fair dismissal.'],
  ['rights-women', 'Women', 'Equality, family and protection under law.'],
  ['rights-cyber', 'Online safety', 'Harassment, fraud and your data.'],
]

export default function Landing() {
  const [q, setQ] = useState('')
  const navigate = useNavigate()
  const { user } = useAuth()
  const go = (text) => navigate(`/laws?q=${encodeURIComponent(text)}`)
  const ask = user ? '/app/ask' : '/login'

  return (
    <>
      {/* Hero */}
      <section className="relative overflow-hidden bg-[#0b4a37] text-white">
        <img src="/images/hero-illustration.jpg" alt="Two people using a legal chat assistant beside scales of justice and law books" className="absolute inset-0 size-full object-cover object-right opacity-60 md:opacity-100" />
        <div className="relative mx-auto flex min-h-[520px] max-w-7xl items-center px-4 py-16 sm:px-8">
          <div className="max-w-xl">
            <p className="font-urdu text-xl text-gold" lang="ur" dir="rtl">قانون ساتھی</p>
            <h1 className="mt-3 !text-[clamp(2.2rem,5vw,3.9rem)] !leading-[1.1] text-white">Know the law behind your problem</h1>
            <p className="mt-5 text-lg text-[#d6e6dc]">Ask a question in your own words. Every answer shows the act and section it came from, so you can read the law yourself.</p>
            <div className="mt-7 flex flex-wrap gap-3">
              <Link to={ask} className="inline-flex h-12 items-center rounded-full bg-gold px-7 font-semibold text-brand-deep hover:bg-gold-hover">Ask a legal question</Link>
              <Link to="/laws" className="inline-flex h-12 items-center rounded-full border-[1.5px] border-white/80 px-7 font-semibold text-white hover:bg-white/10">Browse the law library</Link>
            </div>
            <form onSubmit={(e) => { e.preventDefault(); if (q.trim()) go(q.trim()) }} className="mt-7 flex max-w-md gap-2" role="search">
              <div className="relative flex-1">
                <Search className="pointer-events-none absolute left-3.5 top-1/2 size-[18px] -translate-y-1/2 text-muted" aria-hidden />
                <input value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search the law" placeholder="Search a problem or a section number"
                  className="h-11 w-full rounded-full border-0 bg-white pl-11 pr-3 text-[15px] text-ink placeholder:text-muted/70 focus:outline-none focus:ring-2 focus:ring-gold" />
              </div>
              <button type="submit" className="h-11 rounded-full bg-brand-deep/80 px-5 text-sm font-semibold text-white ring-1 ring-white/30 hover:bg-brand-deep">Search</button>
            </form>
            <p className="mt-3 text-sm text-[#d6e6dc]">
              Try{' '}
              {EXAMPLES.map((ex, i) => (
                <span key={ex}><button onClick={() => go(ex)} className="underline-offset-2 hover:underline">{ex}</button>{i < EXAMPLES.length - 1 ? ', ' : ''}</span>
              ))}
            </p>
          </div>
        </div>
      </section>

      {/* Tiles */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-8">
        <h2 className="max-w-md !text-[clamp(1.7rem,3vw,2.4rem)]">Everything you need, in one place</h2>
        <p className="mt-3 max-w-xl text-lg text-muted">From your first question to a verified lawyer and your next court date.</p>
        <div className="mt-9 grid gap-5 md:grid-cols-6">
          {TILES.map(([pub, app, title, text, img, cls]) => (
            <Link key={title} to={user ? app : pub}
              className={cx('group flex flex-col overflow-hidden rounded-[22px] border border-line bg-surface transition hover:border-gold hover:shadow-[0_14px_34px_-18px_rgba(7,59,44,.45)]', cls)}>
              {img && <img src={`/images/${img}.jpg`} alt="" className={cx('w-full object-cover', cls.includes('flex-row') ? 'aspect-square md:w-2/5 md:flex-none' : cls.includes('row-span-2') ? 'min-h-[260px] flex-1' : 'aspect-[4/3]')} />}
              <div className="p-5 pb-6">
                <h3 className={cx('!text-[1.2rem]', cls.includes('text-white') && '!text-white')}>{title}</h3>
                <p className={cx('mt-1.5 text-[0.95rem]', cls.includes('text-white') ? 'text-[#bfd8ca]' : 'text-muted')}>{text}</p>
              </div>
            </Link>
          ))}
        </div>
      </section>

      {/* How an answer is built */}
      <section className="border-y border-line bg-surface">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-8">
          <h2>How an answer is built</h2>
          <ol className="mt-9 grid gap-8 md:grid-cols-3">
            {STEPS.map(([t, d], i) => (
              <li key={t} className="border-t-[3px] border-gold pt-5">
                <span className="mb-3 grid size-9 place-items-center rounded-full bg-brand font-bold text-white">{i + 1}</span>
                <h3>{t}</h3>
                <p className="mt-1.5 text-muted">{d}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      {/* Trust */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-8">
        <div className="grid items-center gap-8 rounded-[28px] bg-brand p-8 text-white md:grid-cols-[200px_1fr] md:p-11"
          style={{ backgroundImage: 'linear-gradient(90deg,#0e4d3a 55%,rgba(14,77,58,.8)),url(/images/pattern-tile.jpg)', backgroundSize: 'cover' }}>
          <img src="/images/ai-assistant-avatar.jpg" alt="Qanoon Saathi assistant" className="w-32 rounded-full bg-white drop-shadow-xl md:w-[200px]" />
          <div>
            <h2 className="text-white">It says so when it does not know</h2>
            <p className="mt-3 max-w-xl text-[#cfe3d7]">The assistant answers only from the law it retrieves. If nothing relevant is found, it tells you, and points you to a lawyer instead of guessing.</p>
            <Link to={user ? '/app/lawyers' : '/login'} className="mt-5 inline-flex h-11 items-center rounded-full bg-gold px-6 font-semibold text-brand-deep hover:bg-gold-hover">Talk to a lawyer</Link>
          </div>
        </div>
      </section>

      {/* Rights */}
      <section className="mx-auto max-w-7xl px-4 pb-16 sm:px-8">
        <h2>Know your rights</h2>
        <div className="mt-7 grid gap-5 md:grid-cols-3">
          {RIGHTS.map(([img, t, d]) => (
            <Link key={t} to={user ? '/app/rights' : '/login'} className="overflow-hidden rounded-3xl bg-brand-tint pb-6 text-center transition hover:shadow-lg">
              <img src={`/images/${img}.jpg`} alt="" className="aspect-square w-full object-cover" />
              <h3 className="mb-1 mt-4">{t}</h3>
              <p className="px-5 text-[0.95rem] text-muted">{d}</p>
            </Link>
          ))}
        </div>
      </section>

      {/* Lawyers CTA */}
      <section className="bg-brand-deep px-4 py-20 text-center text-white" style={{ backgroundImage: 'url(/images/pattern-tile.jpg)', backgroundSize: '420px' }}>
        <h2 className="mx-auto max-w-md !text-[clamp(1.7rem,3vw,2.4rem)] text-white">Start with one question</h2>
        <div className="mt-6 flex flex-wrap justify-center gap-3">
          <Link to={ask} className="inline-flex h-12 items-center rounded-full bg-gold px-7 font-semibold text-brand-deep hover:bg-gold-hover">Open the assistant</Link>
          <Link to="/register" className="inline-flex h-12 items-center gap-2 rounded-full border-[1.5px] border-white/80 px-7 font-semibold text-white hover:bg-white/10">Register as a lawyer <ArrowRight className="size-4" aria-hidden /></Link>
        </div>
      </section>
    </>
  )
}
