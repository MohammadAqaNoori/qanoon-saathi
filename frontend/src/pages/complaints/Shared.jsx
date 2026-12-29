import { AlertTriangle, Clock, ListChecks, Scale } from 'lucide-react'
import { Alert, Panel } from '../../components/ui'

export const H = ({ icon: Icon, children }) => (
  <h2 className="mb-2.5 flex items-center gap-2 !font-sans !text-base !font-semibold !tracking-normal">{Icon && <Icon className="size-[18px] text-brand" aria-hidden />}{children}</h2>
)

export function Recommendation({ r }) {
  return (
    <div className="space-y-5">
      <Panel className="border-brand/30 bg-brand-tint/40 p-6">
        <p className="text-sm text-muted">Go to</p>
        <p className="font-serif text-2xl font-semibold">{r.forum}</p>
        <p className="mt-2 text-[15px]">{r.how}</p>
        {r.time_limit && <p className="mt-3 flex gap-2 text-sm"><Clock className="mt-0.5 size-4 shrink-0 text-brass" aria-hidden /><span><span className="font-medium">Time limit.</span> {r.time_limit}</span></p>}
      </Panel>
      {r.estimate?.timeline && (
        <Panel className="p-5"><H icon={Clock}>Roughly how long and how much</H>
          <dl className="grid gap-3 text-sm sm:grid-cols-2"><div><dt className="font-medium">Time</dt><dd className="text-muted">{r.estimate.timeline}</dd></div><div><dt className="font-medium">Cost</dt><dd className="text-muted">{r.estimate.cost}</dd></div></dl>
          <p className="mt-3 text-xs text-muted">{r.estimate.note}</p></Panel>
      )}
      {r.needs_lawyer && (
        <Alert tone="warn"><p className="font-medium">Speak to a lawyer for this one</p><ul className="mt-1 list-disc pl-4">{(r.lawyer_reasons || []).map((x) => <li key={x}>{x}</li>)}</ul></Alert>
      )}
      <div className="grid gap-5 md:grid-cols-2">
        <Panel className="p-5"><H icon={ListChecks}>What to bring</H><ul className="list-disc space-y-1 pl-5 text-sm">{r.evidence.map((e) => <li key={e}>{e}</li>)}</ul></Panel>
        <Panel className="p-5"><H icon={Scale}>The law behind it</H><ul className="list-disc space-y-1 pl-5 text-sm">{r.law.map((e) => <li key={e}>{e}</li>)}</ul>
          {r.alternates?.length > 0 && <><p className="mb-1 mt-4 text-sm font-medium">Other options</p><ul className="list-disc space-y-1 pl-5 text-sm text-muted">{r.alternates.map((e) => <li key={e}>{e}</li>)}</ul></>}</Panel>
      </div>
      <p className="flex gap-2 text-[13px] text-muted"><AlertTriangle className="mt-0.5 size-4 shrink-0" aria-hidden />{r.caveat}</p>
    </div>
  )
}
