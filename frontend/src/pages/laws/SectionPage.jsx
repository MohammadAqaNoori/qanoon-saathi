import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft, ArrowRight, Bookmark, BookmarkCheck, Sparkles } from 'lucide-react'
import { api } from '../../lib/api'
import { useAuth } from '../../auth/AuthContext'
import { Alert, Button, Spinner, Textarea } from '../../components/ui'
import { ActBadge, sectionLabel } from './shared'

function CitedBy({ id }) {
  const [rows, setRows] = useState([])
  useEffect(() => { api.get(`/laws/sections/${id}/judgments`).then(setRows).catch(() => {}) }, [id])
  if (!rows.length) return null
  return (
    <div className="mt-6 rounded-panel border border-line bg-surface p-5">
      <h2 className="mb-2 !font-sans !text-base !font-semibold !tracking-normal">Judgments that apply this section</h2>
      <ul className="divide-y divide-line-soft">{rows.map((j) => <li key={j.id}><Link to={`/app/judgments/${j.id}`} className="block py-2.5 text-sm hover:text-brand"><span className="font-medium">{j.title}</span><span className="block text-xs text-muted">{j.citation} · {j.court}</span></Link></li>)}</ul>
    </div>
  )
}

function Body({ text }) {
  return (
    <div className="statute">
      {text.split('\n').filter(Boolean).map((line, i) => {
        const clause = /^\((\w{1,4})\)\s/.exec(line)
        return clause
          ? <p key={i} className="grid grid-cols-[2.5rem_1fr]"><span className="text-muted">({clause[1]})</span><span>{line.slice(clause[0].length)}</span></p>
          : <p key={i} className={/^(Provided|Explanation|Illustration)/.test(line) ? 'pl-10 italic' : ''}>{line}</p>
      })}
    </div>
  )
}

export default function SectionPage({ base, bare = false }) {
  const { sectionId } = useParams()
  const { user } = useAuth()
  const navigate = useNavigate()
  const [sec, setSec] = useState(null)
  const [error, setError] = useState('')
  const [note, setNote] = useState('')
  const [editing, setEditing] = useState(false)
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    setSec(null); setError(''); setEditing(false)
    api.get(`/laws/sections/${sectionId}`).then((s) => { setSec(s); setNote(s.bookmark?.note || '') }).catch((e) => setError(e.message))
    window.scrollTo({ top: 0 })
  }, [sectionId, user?.id])

  async function toggle() {
    if (!user) return navigate('/login', { state: { from: `${base}/sections/${sectionId}` } })
    try {
      if (sec.bookmark) { await api.del(`/laws/bookmarks/${sec.bookmark.id}`); setSec({ ...sec, bookmark: null }); setNote(''); setEditing(false) }
      else { const b = await api.post('/laws/bookmarks', { section_id: sec.id }); setSec({ ...sec, bookmark: { id: b.id, note: null } }); setEditing(true) }
    } catch (e) { setError(e.message) }
  }
  async function saveNote() {
    try { await api.patch(`/laws/bookmarks/${sec.bookmark.id}`, { note: note.trim() || null }); setSec({ ...sec, bookmark: { ...sec.bookmark, note: note.trim() || null } }); setEditing(false); setSaved(true); setTimeout(() => setSaved(false), 2000) }
    catch (e) { setError(e.message) }
  }

  const Wrapper = bare ? ({ children }) => <div className="mx-auto max-w-3xl px-4 py-10 sm:px-8">{children}</div> : ({ children }) => <>{children}</>
  if (error && !sec) return <Wrapper><Alert tone="error">{error}</Alert></Wrapper>
  if (!sec) return <Spinner />

  return (
    <Wrapper>
      <Link to={`${base}/${sec.act_id}`} className="mb-5 inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink"><ArrowLeft className="size-4" aria-hidden /> {sec.act_title}</Link>
      <article className="rounded-panel border border-line bg-surface px-6 py-8 sm:px-10">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2"><ActBadge category={sec.category} />{sec.chapter && <span className="text-sm text-muted">{sec.chapter}</span>}</div>
          <Button variant={sec.bookmark ? 'secondary' : 'ghost'} size="sm" onClick={toggle} aria-pressed={!!sec.bookmark}>
            {sec.bookmark ? <BookmarkCheck className="size-4 text-brand" aria-hidden /> : <Bookmark className="size-4" aria-hidden />}{sec.bookmark ? 'Saved' : 'Save'}
          </Button>
        </div>
        <p className="mt-5 text-sm text-muted">{sec.act_title}</p>
        <h1 className="mt-1 !text-[1.6rem]"><span className="text-brand">{sectionLabel(sec.act, sec.section_no)}.</span> {sec.title}</h1>
        <div className="mt-6 border-l-2 border-line pl-5"><Body text={sec.body} /></div>

        {error && <div className="mt-5"><Alert tone="error">{error}</Alert></div>}

        {sec.bookmark && (
          <div className="mt-8 rounded-control bg-brass-tint px-4 py-3">
            {editing ? (
              <div className="space-y-3">
                <Textarea label="Your private note" rows={3} maxLength={2000} value={note} onChange={(e) => setNote(e.target.value)} />
                <div className="flex gap-2"><Button size="sm" onClick={saveNote}>Save note</Button><Button size="sm" variant="ghost" onClick={() => { setNote(sec.bookmark.note || ''); setEditing(false) }}>Cancel</Button></div>
              </div>
            ) : (
              <div className="flex items-start justify-between gap-3">
                <p className="text-sm">{sec.bookmark.note ? <><span className="font-medium text-brass">Your note: </span>{sec.bookmark.note}</> : <span className="text-muted">No note yet.</span>}{saved && <span className="ml-2 text-ok">Saved.</span>}</p>
                <Button size="sm" variant="ghost" onClick={() => setEditing(true)}>{sec.bookmark.note ? 'Edit note' : 'Add note'}</Button>
              </div>
            )}
          </div>
        )}

        <div className="mt-6 flex items-center gap-2 rounded-control border border-dashed border-line px-4 py-3 text-sm text-muted">
          <Sparkles className="size-4 shrink-0" aria-hidden /> Plain-language explanations will appear here once the AI assistant is switched on.
        </div>
      </article>
      {user && !bare && <CitedBy id={sec.id} />}

      <nav aria-label="Neighbouring sections" className="mt-4 grid gap-3 sm:grid-cols-2">
        {sec.previous ? <Link to={`${base}/sections/${sec.previous.id}`} className="rounded-panel border border-line bg-surface px-4 py-3 hover:border-brand/40"><span className="flex items-center gap-1.5 text-xs text-muted"><ArrowLeft className="size-3.5" aria-hidden /> Previous</span><span className="mt-0.5 block truncate text-sm font-medium">{sec.previous.section_no.replace('-', '')}. {sec.previous.title}</span></Link> : <span />}
        {sec.next && <Link to={`${base}/sections/${sec.next.id}`} className="rounded-panel border border-line bg-surface px-4 py-3 text-right hover:border-brand/40"><span className="flex items-center justify-end gap-1.5 text-xs text-muted">Next <ArrowRight className="size-3.5" aria-hidden /></span><span className="mt-0.5 block truncate text-sm font-medium">{sec.next.section_no.replace('-', '')}. {sec.next.title}</span></Link>}
      </nav>
    </Wrapper>
  )
}
