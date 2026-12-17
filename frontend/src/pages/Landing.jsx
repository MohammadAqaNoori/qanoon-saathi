import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, Search } from 'lucide-react'
import { Button } from '../components/ui'

const EXAMPLES = ['cheque dishonoured', 'tenant eviction notice', 'unpaid salary', 'online harassment']

const OFFER = [
  ['Read the actual law', 'Search the Constitution, the Penal Code and the procedure codes by problem or by section number, with a plain-language explanation beside each section.'],
  ['Prepare your paperwork', 'Fill in a guided form for a rent agreement, affidavit, legal notice, power of attorney, employment letter or NOC, then download it as PDF or Word.'],
  ['Find where to complain', 'Describe what happened and get the right office, the evidence to collect and a draft application to start from.'],
  ['Meet a verified lawyer', 'Compare advocates by city, practice area and language, then book a consultation slot online.'],
]

export default function Landing() {
  const [q, setQ] = useState('')
  const navigate = useNavigate()
  const go = (text) => navigate(`/laws?q=${encodeURIComponent(text)}`)

  return (
    <>
      <section className="mx-auto grid max-w-6xl gap-12 px-4 pb-20 pt-14 sm:px-8 lg:grid-cols-[1.05fr_1fr] lg:items-center lg:pt-20">
        <div>
          <h1>Read the law behind your problem, in words you can follow.</h1>
          <p className="mt-5 max-w-xl text-[17px] text-muted">
            Qanoon Saathi puts Pakistani statutes, plain-language explanations, legal paperwork and verified lawyers in one place.
          </p>
          <form onSubmit={(e) => { e.preventDefault(); if (q.trim()) go(q.trim()) }} className="mt-8 flex max-w-xl gap-2" role="search">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3.5 top-1/2 size-[18px] -translate-y-1/2 text-muted" aria-hidden />
              <input
                value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search the law"
                placeholder="Search a problem or a section number"
                className="h-12 w-full rounded-control border border-line bg-surface pl-11 pr-3 text-[15px] focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20"
              />
            </div>
            <Button type="submit" size="lg" className="h-12">Search</Button>
          </form>
          <p className="mt-3 text-sm text-muted">
            Try{' '}
            {EXAMPLES.map((ex, i) => (
              <span key={ex}>
                <button onClick={() => go(ex)} className="text-brand underline-offset-2 hover:underline">{ex}</button>
                {i < EXAMPLES.length - 1 ? ', ' : ''}
              </span>
            ))}
          </p>
        </div>

        {/* A section as it reads inside the app: statute text with a plain-language note in the margin. */}
        <figure className="rounded-panel border border-line bg-surface p-6 sm:p-8" aria-label="Example of a statute section with explanation">
          <figcaption className="text-sm text-muted">Contract Act, 1872</figcaption>
          <p className="mt-1 font-serif text-xl font-semibold">Section 10. What agreements are contracts</p>
          <div className="statute mt-4 border-l-2 border-line pl-4 text-ink/90">
            <p>All agreements are contracts if they are made by the free consent of parties competent to contract, for a lawful consideration and with a lawful object, and are not hereby expressly declared to be void.</p>
          </div>
          <div className="mt-5 rounded-control bg-brass-tint px-4 py-3 text-sm text-ink">
            <p className="font-medium text-brass">In plain words</p>
            <p className="mt-1">A promise is legally binding when both sides agreed freely, both were allowed to make the deal, each gets something of value, and the purpose is lawful.</p>
          </div>
        </figure>
      </section>

      <section className="border-y border-line bg-surface">
        <div className="mx-auto max-w-6xl px-4 py-16 sm:px-8">
          <h2 className="max-w-lg">Four things you can do here today</h2>
          <dl className="mt-10 grid gap-x-12 gap-y-10 md:grid-cols-2">
            {OFFER.map(([t, d]) => (
              <div key={t} className="border-t border-line pt-5">
                <dt className="font-serif text-lg font-semibold">{t}</dt>
                <dd className="mt-2 max-w-md text-muted">{d}</dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-16 sm:px-8">
        <div className="flex flex-col gap-6 rounded-panel bg-brand px-8 py-10 text-white md:flex-row md:items-center md:justify-between">
          <div className="max-w-xl">
            <h2 className="text-white">Are you a practising advocate?</h2>
            <p className="mt-2 text-white/80">List your practice, publish your weekly availability and receive consultation requests with the client’s issue already summarised.</p>
          </div>
          <Link to="/register" className="inline-flex h-11 shrink-0 items-center gap-2 self-start rounded-control bg-white px-5 text-sm font-medium text-brand hover:bg-brand-tint md:self-auto">
            Register as a lawyer <ArrowRight className="size-4" aria-hidden />
          </Link>
        </div>
      </section>
    </>
  )
}
