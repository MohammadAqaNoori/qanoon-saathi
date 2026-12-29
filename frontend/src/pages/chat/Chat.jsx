import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { Flag, Pencil, Plus, Send, ThumbsDown, ThumbsUp, Trash2 } from 'lucide-react'
import { api, streamPost } from '../../lib/api'
import { useAuth } from '../../auth/AuthContext'
import { Alert, Button, Disclaimer, Spinner, cx } from '../../components/ui'

const STARTERS = [
  'Can I get bail for a non-bailable offence?',
  'What are my rights if the police arrest me?',
  'Can my landlord evict me without notice?',
  "My employer has not paid my salary for 2 months — what can I do?",
  'What does article 10-A of the Constitution say?',
  'How does khula divorce work in Pakistan?',
  'What is the punishment for cheque bounce under PPC?',
  'What are my rights as a consumer for a defective product?',
]

function Rich({ text }) {
  // Only **bold** is supported; everything else is plain text so user/model output cannot inject markup.
  return text.split('\n').map((line, i) => (
    <p key={i} className={cx(line ? '' : 'h-2')}>
      {line.split(/(\*\*[^*]+\*\*)/g).map((p, j) =>
        p.startsWith('**') ? <strong key={j}>{p.slice(2, -2)}</strong> : p
      )}
    </p>
  ))
}

function Bubble({ m, onRate, onFlag }) {
  if (m.role === 'user') {
    return (
      <div className="ml-auto max-w-[85%] rounded-panel rounded-br-sm bg-brand px-4 py-2.5 text-white sm:max-w-[70%]">
        <p className="whitespace-pre-line text-[15px]">{m.content}</p>
      </div>
    )
  }
  return (
    <div className="flex max-w-[92%] gap-2.5 sm:max-w-[80%]">
      <img src="/images/ai-assistant-avatar.jpg" alt="" className="mt-1 size-8 shrink-0 rounded-full" />
      <div className="min-w-0 flex-1">
        <div className="rounded-panel rounded-bl-sm border border-line bg-surface px-4 py-3 text-[15px] leading-relaxed">
          <Rich text={m.content} />
          {m.streaming && <span className="ml-0.5 inline-block h-4 w-0.5 animate-pulse bg-ink align-middle" />}
        </div>
        {!m.streaming && (
          <>
            {m.sources?.length > 0 && (
              <div className="mt-2 flex flex-wrap items-center gap-1.5 text-xs">
                <span className="text-muted">Sources</span>
                {m.sources.map((s) => (
                  <Link key={s.id} to={`/app/laws/sections/${s.id}`}
                    className="rounded-full border border-line bg-surface px-2.5 py-1 hover:border-brand/50 hover:text-brand">
                    {s.label}
                  </Link>
                ))}
              </div>
            )}
            {m.suggestions?.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1.5">
                {m.suggestions.map((s) => (
                  <Link key={s.label} to={s.link}
                    className="rounded-control bg-brand-tint px-3 py-1.5 text-sm font-medium text-brand hover:bg-brand-tint/70">
                    {s.label}
                  </Link>
                ))}
              </div>
            )}
            {m.id && (
              <div className="mt-1.5 flex items-center gap-1 text-muted">
                <button aria-label="Helpful" aria-pressed={m.rating === 1}
                  onClick={() => onRate(m, 1)}
                  className={cx('rounded p-1.5 hover:bg-line-soft', m.rating === 1 && 'text-ok')}>
                  <ThumbsUp className="size-4" />
                </button>
                <button aria-label="Not helpful" aria-pressed={m.rating === -1}
                  onClick={() => onRate(m, -1)}
                  className={cx('rounded p-1.5 hover:bg-line-soft', m.rating === -1 && 'text-danger')}>
                  <ThumbsDown className="size-4" />
                </button>
                <button aria-label="Report this answer" onClick={() => onFlag(m)}
                  className={cx('rounded p-1.5 hover:bg-line-soft', m.flagged && 'text-danger')}>
                  <Flag className="size-4" />
                </button>
                {m.flagged && <span className="text-xs">Reported. Thank you.</span>}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}

export default function Chat() {
  const { chatId } = useParams()
  const navigate = useNavigate()
  const { user } = useAuth() || {}
  const [find, setFind] = useState('')
  const [renaming, setRenaming] = useState(null)
  const [chats, setChats] = useState([])
  const [msgs, setMsgs] = useState(null)
  const [draft, setDraft] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const end = useRef(null)

  const loadList = useCallback(() => api.get('/chats').then(setChats), [])
  useEffect(() => { loadList() }, [loadList])
  useEffect(() => {
    setError('')
    if (!chatId) { setMsgs([]); return }
    setMsgs(null)
    api.get(`/chats/${chatId}`)
      .then((c) => setMsgs(c.messages))
      .catch((e) => { setError(e.message); setMsgs([]) })
  }, [chatId])
  useEffect(() => {
    end.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [msgs])

  async function send(text) {
    const q = (text ?? draft).trim()
    if (q.length < 2 || busy) return
    setBusy(true); setError(''); setDraft('')
    let id = chatId
    try {
      if (!id) {
        const newChat = await api.post('/chats')
        id = newChat.id
        navigate(`/app/ask/${id}`, { replace: true })
      }
      // Add user message + empty streaming assistant bubble to local state
      const userMsg = { role: 'user', content: q, id: null }
      const asstMsg = { role: 'assistant', content: '', streaming: true, sources: [], suggestions: [] }
      setMsgs((m) => [...(m || []), userMsg, asstMsg])

      // patchLast always targets the last item (the streaming bubble we just added)
      const patchLast = (f) => setMsgs((m) => {
        if (!m || m.length === 0) return m
        return [...m.slice(0, -1), f(m[m.length - 1])]
      })

      await streamPost(
        `/chats/${id}/messages`,
        { content: q, language: user?.language === 'ur' ? 'ur' : 'en' },
        (ev, d) => {
          if (ev === 'meta') patchLast((x) => ({ ...x, sources: d.sources ?? [], suggestions: d.suggestions ?? [] }))
          if (ev === 'token') patchLast((x) => ({ ...x, content: x.content + d }))
          if (ev === 'done') patchLast((x) => ({ ...x, id: d.id, streaming: false }))
        }
      )
      // Only refresh the sidebar list (titles), not the full message thread
      loadList()
    } catch (e) {
      setError(e.message)
      // Remove the streaming bubble on error
      setMsgs((m) => (m || []).filter((x) => !x.streaming))
    } finally { setBusy(false) }
  }

  async function rate(m, r) {
    const next = m.rating === r ? 0 : r
    await api.post(`/chats/messages/${m.id}/rating`, { rating: next })
    setMsgs((x) => x.map((y) => (y.id === m.id ? { ...y, rating: next || null } : y)))
  }

  async function flag(m) {
    await api.post(`/chats/messages/${m.id}/flag`)
    setMsgs((x) => x.map((y) => (y.id === m.id ? { ...y, flagged: true } : y)))
  }

  async function rename(c, title) {
    setRenaming(null)
    const t = title.trim()
    if (!t || t === c.title) return
    await api.patch(`/chats/${c.id}`, { title: t })
    loadList()
  }

  async function remove(c) {
    if (!window.confirm(`Delete "${c.title}"?`)) return
    await api.del(`/chats/${c.id}`)
    if (c.id === chatId) navigate('/app/ask')
    loadList()
  }

  return (
    <div className="-my-8 grid h-[calc(100vh-3.5rem)] lg:grid-cols-[260px_1fr]">
      {/* Sidebar */}
      <aside className="hidden overflow-y-auto border-r border-line py-6 pr-4 lg:block">
        <Button as={Link} to="/app/ask" variant="secondary" className="mb-4 w-full">
          <Plus className="size-4" aria-hidden /> New conversation
        </Button>
        <input
          value={find}
          onChange={(e) => setFind(e.target.value)}
          placeholder="Search conversations"
          aria-label="Search conversations"
          className="mb-3 w-full rounded-control border border-line bg-surface px-3 py-2 text-sm"
        />
        <ul className="space-y-0.5">
          {chats
            .filter((c) => c.title.toLowerCase().includes(find.toLowerCase()))
            .map((c) => (
              <li key={c.id} className={cx('group flex items-center rounded-control', c.id === chatId ? 'bg-brand-tint' : 'hover:bg-line-soft')}>
                {renaming === c.id ? (
                  <input
                    autoFocus
                    defaultValue={c.title}
                    maxLength={120}
                    aria-label="Rename conversation"
                    onBlur={(e) => rename(c, e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') e.currentTarget.blur()
                      if (e.key === 'Escape') setRenaming(null)
                    }}
                    className="m-1 min-w-0 flex-1 rounded border border-line px-2 py-1 text-sm"
                  />
                ) : (
                  <Link
                    to={`/app/ask/${c.id}`}
                    onDoubleClick={() => setRenaming(c.id)}
                    className="min-w-0 flex-1 truncate px-3 py-2 text-sm"
                  >
                    {c.title}
                  </Link>
                )}
                <button
                  onClick={() => setRenaming(c.id)}
                  aria-label={`Rename ${c.title}`}
                  className="rounded p-1.5 text-muted opacity-0 hover:text-ink focus:opacity-100 group-hover:opacity-100"
                >
                  <Pencil className="size-3.5" />
                </button>
                <button
                  onClick={() => remove(c)}
                  aria-label={`Delete ${c.title}`}
                  className="mr-1 rounded p-1.5 text-muted opacity-0 hover:text-danger focus:opacity-100 group-hover:opacity-100"
                >
                  <Trash2 className="size-3.5" />
                </button>
              </li>
            ))}
        </ul>
      </aside>

      {/* Chat area */}
      <section className="flex min-h-0 flex-col lg:pl-8">
        <div className="min-h-0 flex-1 space-y-4 overflow-y-auto py-6" aria-live="polite">
          {msgs === null ? (
            <Spinner />
          ) : msgs.length === 0 ? (
            <div className="mx-auto max-w-xl pt-8 text-center">
              <img src="/images/chat-empty-state.jpg" alt="" className="mx-auto w-56 mix-blend-multiply" />
              <h1 className="mt-3 !text-[1.6rem]">Ask about Pakistani law</h1>
              <p className="mt-1.5 text-muted">
                Describe your situation in plain words. I will find the relevant sections from the law library and quote them directly.
              </p>
              <div className="mt-6 grid gap-2 text-left sm:grid-cols-2">
                {STARTERS.map((s) => (
                  <button
                    key={s}
                    onClick={() => send(s)}
                    className="rounded-panel border border-line bg-surface px-4 py-3 text-sm text-left hover:border-brand/50 hover:bg-paper"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            msgs.map((m, i) => <Bubble key={m.id || i} m={m} onRate={rate} onFlag={flag} />)
          )}
          <div ref={end} />
        </div>

        {/* Input bar */}
        <div className="border-t border-line bg-paper py-4">
          {error && <div className="mb-3"><Alert tone="error">{error}</Alert></div>}
          <form onSubmit={(e) => { e.preventDefault(); send() }} className="flex items-end gap-2">
            <textarea
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() }
              }}
              rows={2}
              maxLength={2000}
              aria-label="Your question"
              placeholder="e.g. My landlord wants me out by Friday. What are my rights?"
              className="min-h-[3rem] flex-1 resize-none rounded-control border border-line bg-surface px-3.5 py-2.5 text-[15px] focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20"
            />
            <Button type="submit" size="lg" loading={busy} disabled={draft.trim().length < 2} aria-label="Send">
              <Send className="size-4" aria-hidden />
            </Button>
          </form>
          <div className="mt-2"><Disclaimer /></div>
        </div>
      </section>
    </div>
  )
}
