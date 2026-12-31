import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  Flag, Pencil, Plus, Send, ThumbsDown, ThumbsUp, Trash2,
  MessageSquareText, X, Menu, Sparkles,
} from 'lucide-react'
import { api, streamPost } from '../../lib/api'
import { useAuth } from '../../auth/AuthContext'
import { Alert, Button, Disclaimer, Spinner, cx } from '../../components/ui'

// Bilingual starter questions
const STARTERS = [
  { en: 'Can I get bail for a non-bailable offence?',         ur: 'کیا ناقابلِ ضمانت جرم میں ضمانت مل سکتی ہے؟' },
  { en: 'What are my rights if the police arrest me?',        ur: 'پولیس گرفتاری پر میرے کیا حقوق ہیں؟' },
  { en: 'Can my landlord evict me without notice?',           ur: 'کیا مالک مکان نوٹس کے بغیر نکال سکتا ہے؟' },
  { en: 'My employer has not paid salary for 2 months.',      ur: 'میرے آجر نے دو مہینے سے تنخواہ نہیں دی۔' },
  { en: 'How does khula divorce work in Pakistan?',           ur: 'پاکستان میں خلع کیسے ہوتی ہے؟' },
  { en: 'What is the punishment for cheque bounce under PPC?',ur: 'چیک باؤنس کی سزا کیا ہے؟' },
  { en: 'How do I register a property deed?',                 ur: 'زمین کی رجسٹری کیسے ہوتی ہے؟' },
  { en: 'What are my consumer rights for a defective product?',ur: 'خراب مال کے لیے میرے صارف حقوق کیا ہیں؟' },
]

// Markdown-style **bold** renderer — safe, no HTML injection
function Rich({ text }) {
  return (
    <div className="space-y-1.5">
      {text.split('\n').map((line, i) => (
        <p key={i} className={cx(!line && 'h-1.5')}>
          {line.split(/(\*\*[^*]+\*\*)/g).map((p, j) =>
            p.startsWith('**') ? <strong key={j} className="font-semibold">{p.slice(2, -2)}</strong> : p
          )}
        </p>
      ))}
    </div>
  )
}

function SourceTag({ s }) {
  return (
    <Link
      to={`/app/laws/sections/${s.id}`}
      className="inline-flex items-center gap-1 rounded-full border border-brand/30 bg-brand-tint px-2.5 py-0.5 text-[11px] font-medium text-brand hover:bg-brand hover:text-white transition-colors"
    >
      {s.label}
    </Link>
  )
}

function Bubble({ m, onRate, onFlag }) {
  const isUser = m.role === 'user'

  if (isUser) {
    return (
      <div className="flex justify-end px-4 sm:px-0">
        <div className="max-w-[85%] sm:max-w-[72%] rounded-[18px] rounded-br-sm bg-brand px-4 py-3 text-white shadow-sm">
          <p className="whitespace-pre-line text-[15px] leading-relaxed">{m.content}</p>
        </div>
      </div>
    )
  }

  return (
    <div className="flex gap-2.5 px-4 sm:px-0">
      <div className="mt-1 flex size-8 shrink-0 items-center justify-center rounded-full bg-brand-tint text-brand ring-1 ring-brand/20">
        <MessageSquareText className="size-4" strokeWidth={1.75} />
      </div>
      <div className="min-w-0 flex-1">
        <div className={cx(
          'rounded-[18px] rounded-bl-sm border border-line bg-surface px-4 py-3.5',
          'text-[15px] leading-relaxed shadow-sm',
          m.streaming && 'border-brand/30',
        )}>
          {m.content ? <Rich text={m.content} /> : (
            /* Loading dots animation while waiting for first token */
            <div className="flex items-center gap-1.5 py-1">
              <span className="size-2 rounded-full bg-brand/40 animate-bounce" style={{animationDelay: '0ms'}} />
              <span className="size-2 rounded-full bg-brand/40 animate-bounce" style={{animationDelay: '150ms'}} />
              <span className="size-2 rounded-full bg-brand/40 animate-bounce" style={{animationDelay: '300ms'}} />
            </div>
          )}
          {m.streaming && m.content && (
            <span className="ml-0.5 inline-block h-4 w-0.5 animate-pulse rounded-full bg-brand align-middle" />
          )}
        </div>

        {!m.streaming && (
          <div className="mt-2 space-y-2">
            {m.sources?.length > 0 && (
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-[11px] font-medium uppercase tracking-wide text-muted/70">Sources</span>
                {m.sources.map((s) => <SourceTag key={s.id} s={s} />)}
              </div>
            )}

            {m.suggestions?.length > 0 && (
              <div className="flex flex-wrap gap-1.5">
                {m.suggestions.map((s) => (
                  <Link
                    key={s.label}
                    to={s.link}
                    className="rounded-full bg-brass-tint px-3 py-1 text-xs font-semibold text-brass hover:bg-gold hover:text-brand-deep transition-colors"
                  >
                    {s.label} →
                  </Link>
                ))}
              </div>
            )}

            {m.id && (
              <div className="flex items-center gap-0.5 text-muted/60">
                <button
                  aria-label="Helpful" aria-pressed={m.rating === 1}
                  onClick={() => onRate(m, 1)}
                  className={cx('rounded-full p-1.5 hover:bg-line-soft transition-colors', m.rating === 1 && 'text-ok')}
                >
                  <ThumbsUp className="size-3.5" />
                </button>
                <button
                  aria-label="Not helpful" aria-pressed={m.rating === -1}
                  onClick={() => onRate(m, -1)}
                  className={cx('rounded-full p-1.5 hover:bg-line-soft transition-colors', m.rating === -1 && 'text-danger')}
                >
                  <ThumbsDown className="size-3.5" />
                </button>
                <button
                  aria-label="Report" onClick={() => onFlag(m)}
                  className={cx('rounded-full p-1.5 hover:bg-line-soft transition-colors', m.flagged && 'text-danger')}
                >
                  <Flag className="size-3.5" />
                </button>
                {m.flagged && <span className="ml-1 text-[11px] text-danger">Reported</span>}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

// Mobile conversation drawer
function ConvDrawer({ open, onClose, chats, chatId, find, setFind, onRename, onRemove, renaming, setRenaming, rename }) {
  return (
    <>
      {open && (
        <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="Conversations">
          <div className="absolute inset-0 bg-ink/50 backdrop-blur-sm" onClick={onClose} />
          <div className="absolute inset-y-0 left-0 flex w-72 flex-col bg-surface shadow-2xl">
            {/* Drawer header */}
            <div className="flex items-center justify-between border-b border-line px-4 py-3">
              <span className="font-semibold text-sm">Conversations</span>
              <button onClick={onClose} className="rounded-full p-1.5 hover:bg-line-soft">
                <X className="size-5" />
              </button>
            </div>
            {/* New chat */}
            <div className="px-3 py-2">
              <Button as={Link} to="/app/ask" variant="secondary" className="w-full" onClick={onClose}>
                <Plus className="size-4" /> New conversation
              </Button>
            </div>
            {/* Search */}
            <div className="px-3 pb-2">
              <input
                value={find}
                onChange={(e) => setFind(e.target.value)}
                placeholder="Search…"
                className="w-full rounded-control border border-line bg-paper px-3 py-2 text-sm"
              />
            </div>
            {/* List */}
            <ul className="flex-1 overflow-y-auto space-y-0.5 px-2 pb-4">
              {chats
                .filter((c) => c.title.toLowerCase().includes(find.toLowerCase()))
                .map((c) => (
                  <li key={c.id} className={cx('group flex items-center rounded-control', c.id === chatId ? 'bg-brand-tint' : 'hover:bg-line-soft')}>
                    {renaming === c.id ? (
                      <input
                        autoFocus defaultValue={c.title} maxLength={120}
                        onBlur={(e) => { rename(c, e.target.value); onClose() }}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter') e.currentTarget.blur()
                          if (e.key === 'Escape') setRenaming(null)
                        }}
                        className="m-1 min-w-0 flex-1 rounded border border-line px-2 py-1 text-sm"
                      />
                    ) : (
                      <Link to={`/app/ask/${c.id}`} onClick={onClose} className="min-w-0 flex-1 truncate px-3 py-2.5 text-sm">{c.title}</Link>
                    )}
                    <button onClick={() => setRenaming(c.id)} className="shrink-0 rounded p-1.5 text-muted opacity-0 group-hover:opacity-100 hover:text-ink">
                      <Pencil className="size-3.5" />
                    </button>
                    <button onClick={() => { onRemove(c); onClose() }} className="mr-1 shrink-0 rounded p-1.5 text-muted opacity-0 group-hover:opacity-100 hover:text-danger">
                      <Trash2 className="size-3.5" />
                    </button>
                  </li>
                ))}
            </ul>
          </div>
        </div>
      )}
    </>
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
  const [drawerOpen, setDrawerOpen] = useState(false)
  const end = useRef(null)
  const textareaRef = useRef(null)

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

    // Auto-detect language from content
    const urduChars = (q.match(/[؀-ۿ]/g) || []).length
    const isUrdu = user?.language === 'ur' || urduChars / q.replace(/\s/g, '').length > 0.3
    const lang = isUrdu ? 'ur' : 'en'

    let id = chatId
    try {
      if (!id) {
        const newChat = await api.post('/chats')
        id = newChat.id
        navigate(`/app/ask/${id}`, { replace: true })
      }
      setMsgs((m) => [...(m || []),
        { role: 'user', content: q, id: null },
        { role: 'assistant', content: '', streaming: true, sources: [], suggestions: [] },
      ])
      const patchLast = (f) => setMsgs((m) => {
        if (!m || m.length === 0) return m
        return [...m.slice(0, -1), f(m[m.length - 1])]
      })
      await streamPost(
        `/chats/${id}/messages`,
        { content: q, language: lang },
        (ev, d) => {
          if (ev === 'meta') patchLast((x) => ({ ...x, sources: d.sources ?? [], suggestions: d.suggestions ?? [] }))
          if (ev === 'token') patchLast((x) => ({ ...x, content: x.content + d }))
          if (ev === 'done') patchLast((x) => ({ ...x, id: d.id, streaming: false }))
        }
      )
      loadList()
      // Refocus textarea after response
      setTimeout(() => textareaRef.current?.focus(), 100)
    } catch (e) {
      setError(e.message)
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

  const activeChatTitle = chats.find(c => c.id === chatId)?.title

  return (
    <div className="-my-8 flex h-[calc(100vh-3.5rem)] overflow-hidden">

      {/* Desktop sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col border-r border-line lg:flex">
        <div className="px-4 py-4">
          <Button as={Link} to="/app/ask" variant="secondary" className="w-full">
            <Plus className="size-4" /> New conversation
          </Button>
        </div>
        <div className="px-4 pb-3">
          <input
            value={find} onChange={(e) => setFind(e.target.value)}
            placeholder="Search conversations"
            className="w-full rounded-control border border-line bg-surface px-3 py-2 text-sm"
          />
        </div>
        <ul className="flex-1 overflow-y-auto space-y-0.5 px-2 pb-4">
          {chats
            .filter((c) => c.title.toLowerCase().includes(find.toLowerCase()))
            .map((c) => (
              <li key={c.id} className={cx('group flex items-center rounded-control', c.id === chatId ? 'bg-brand-tint' : 'hover:bg-line-soft')}>
                {renaming === c.id ? (
                  <input
                    autoFocus defaultValue={c.title} maxLength={120}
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
                <button onClick={() => setRenaming(c.id)} className="rounded p-1.5 text-muted opacity-0 group-hover:opacity-100 hover:text-ink">
                  <Pencil className="size-3.5" />
                </button>
                <button onClick={() => remove(c)} className="mr-1 rounded p-1.5 text-muted opacity-0 group-hover:opacity-100 hover:text-danger">
                  <Trash2 className="size-3.5" />
                </button>
              </li>
            ))}
        </ul>
      </aside>

      {/* Mobile drawer */}
      <ConvDrawer
        open={drawerOpen} onClose={() => setDrawerOpen(false)}
        chats={chats} chatId={chatId} find={find} setFind={setFind}
        onRename={rename} onRemove={remove} renaming={renaming}
        setRenaming={setRenaming} rename={rename}
      />

      {/* Main chat area */}
      <div className="flex min-w-0 flex-1 flex-col">

        {/* Mobile top bar */}
        <div className="flex h-12 shrink-0 items-center gap-2 border-b border-line bg-paper px-4 lg:hidden">
          <button
            onClick={() => setDrawerOpen(true)}
            className="rounded-full p-1.5 hover:bg-line-soft"
            aria-label="Open conversations"
          >
            <Menu className="size-5" />
          </button>
          <span className="min-w-0 flex-1 truncate text-sm font-medium">
            {activeChatTitle || 'Ask about Pakistani law'}
          </span>
          <Link to="/app/ask" className="rounded-full p-1.5 hover:bg-line-soft" aria-label="New chat">
            <Plus className="size-5" />
          </Link>
        </div>

        {/* Messages */}
        <div
          className="flex-1 overflow-y-auto py-5 space-y-5"
          aria-live="polite" aria-label="Conversation"
        >
          {msgs === null ? (
            <Spinner />
          ) : msgs.length === 0 ? (
            /* Empty state */
            <div className="mx-auto max-w-xl px-4 pt-6 text-center">
              <div className="mx-auto mb-4 flex size-14 items-center justify-center rounded-full bg-brand-tint">
                <MessageSquareText className="size-7 text-brand" strokeWidth={1.5} />
              </div>
              <h1 className="!text-[1.5rem] font-bold">Ask about Pakistani law</h1>
              <p className="mt-2 text-sm text-muted leading-relaxed">
                Describe your situation in plain words — in English or Urdu.<br />
                I'll find the relevant sections and quote the law directly.
              </p>
              <p className="mt-1 text-xs text-muted/60">اردو میں بھی پوچھ سکتے ہیں</p>

              <div className="mt-6 grid gap-2 text-left sm:grid-cols-2">
                {STARTERS.map((s) => (
                  <button
                    key={s.en}
                    onClick={() => send(s.en)}
                    className="group flex items-start gap-2.5 rounded-[14px] border border-line bg-surface px-4 py-3 text-left text-sm transition-all hover:border-brand/40 hover:bg-brand-tint"
                  >
                    <Sparkles className="mt-0.5 size-3.5 shrink-0 text-gold group-hover:text-brand" />
                    <div>
                      <p className="font-medium text-ink group-hover:text-brand">{s.en}</p>
                      <p className="mt-0.5 text-[11px] text-muted font-urdu" dir="rtl">{s.ur}</p>
                    </div>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            msgs.map((m, i) => <Bubble key={m.id || i} m={m} onRate={rate} onFlag={flag} />)
          )}
          <div ref={end} className="h-1" />
        </div>

        {/* Input bar */}
        <div className="shrink-0 border-t border-line bg-paper px-4 pb-safe pt-3 pb-4">
          {error && <div className="mb-2"><Alert tone="error">{error}</Alert></div>}
          <form
            onSubmit={(e) => { e.preventDefault(); send() }}
            className="flex items-end gap-2"
          >
            <textarea
              ref={textareaRef}
              value={draft}
              onChange={(e) => {
                setDraft(e.target.value)
                // Auto-grow up to 5 rows
                e.target.style.height = 'auto'
                e.target.style.height = Math.min(e.target.scrollHeight, 120) + 'px'
              }}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() }
              }}
              rows={1}
              maxLength={2000}
              aria-label="Your question"
              placeholder="e.g. Can my landlord evict me without notice? / مالک مکان بغیر نوٹس کے نکال سکتا ہے؟"
              className={cx(
                'flex-1 resize-none overflow-hidden rounded-[16px] border border-line bg-surface',
                'px-4 py-3 text-[15px] leading-normal',
                'focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20',
                'placeholder:text-muted/60 transition-colors',
                'min-h-[48px]',
              )}
              style={{ height: '48px' }}
            />
            <button
              type="submit"
              disabled={draft.trim().length < 2 || busy}
              aria-label="Send"
              className={cx(
                'flex size-12 shrink-0 items-center justify-center rounded-full transition-all',
                draft.trim().length >= 2 && !busy
                  ? 'bg-brand text-white shadow-md hover:bg-brand-hover active:scale-95'
                  : 'bg-line text-muted cursor-not-allowed',
              )}
            >
              {busy ? (
                <span className="size-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
              ) : (
                <Send className="size-4" />
              )}
            </button>
          </form>
          <div className="mt-2 px-1">
            <Disclaimer />
          </div>
        </div>
      </div>
    </div>
  )
}
