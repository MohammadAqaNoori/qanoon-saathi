// A rendered legal document, laid out like the PDF so what you see is what you download.
export default function Paper({ blocks }) {
  let n = 0
  return (
    <div className="mx-auto max-w-[44rem] rounded-sm border border-line bg-white px-8 py-10 font-serif text-[0.98rem] leading-[1.75] shadow-sm sm:px-14">
      {blocks.map((b, i) => {
        if (b.type === 'title') { n = 0; return <h2 key={i} className="mb-5 text-center text-lg font-semibold underline underline-offset-4">{b.text}</h2> }
        if (b.type === 'heading') { n = 0; return <h3 key={i} className="mb-3 mt-6 text-center text-base font-semibold">{b.text}</h3> }
        if (b.type === 'clause') { n += 1; return <p key={i} className="mb-2 grid grid-cols-[2rem_1fr] text-justify"><span>{n}.</span><span>{b.text}</span></p> }
        if (b.type === 'party') return <div key={i} className="mb-3"><p className="font-semibold">{b.label}</p>{b.lines.map((l, j) => <p key={j} className="pl-4">{l}</p>)}</div>
        if (b.type === 'signatures') return (
          <div key={i} className="mt-10 grid grid-cols-2 gap-x-8 gap-y-10">
            {b.parties.map((p, j) => <div key={j}><div className="border-b border-ink/60 pb-6" /><p className="mt-1 font-semibold">{p.label}</p><p className="text-sm">{p.name}</p></div>)}
          </div>
        )
        return <p key={i} className="mb-3 whitespace-pre-line text-justify">{b.text}</p>
      })}
    </div>
  )
}
