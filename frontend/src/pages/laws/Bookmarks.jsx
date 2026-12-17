import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Bookmark, Trash2 } from 'lucide-react'
import { api } from '../../lib/api'
import { Alert, Button, EmptyState, PageHeader, Panel, Spinner } from '../../components/ui'
import { ActBadge, sectionLabel } from './shared'

export default function Bookmarks() {
  const [items, setItems] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => { api.get('/laws/bookmarks').then(setItems).catch((e) => setError(e.message)) }, [])
  async function remove(id) {
    try { await api.del(`/laws/bookmarks/${id}`); setItems((xs) => xs.filter((x) => x.id !== id)) } catch (e) { setError(e.message) }
  }
  if (!items && !error) return <Spinner />
  return (
    <>
      <PageHeader title="Saved sections">Sections you bookmarked, with your private notes.</PageHeader>
      {error && <div className="mb-4"><Alert tone="error">{error}</Alert></div>}
      <Panel>
        {items?.length ? (
          <ul className="divide-y divide-line-soft">
            {items.map((b) => (
              <li key={b.id} className="flex items-start gap-3 px-5 py-4">
                <Link to={`/app/laws/sections/${b.section.id}`} className="flex-1">
                  <span className="flex flex-wrap items-center gap-2"><span className="font-serif font-semibold">{sectionLabel(b.section.act, b.section.section_no)}</span><span className="text-sm text-muted">{b.section.act_title}</span><ActBadge category={b.section.category} /></span>
                  <span className="mt-0.5 block font-medium">{b.section.title}</span>
                  {b.note && <span className="mt-1 block text-sm text-muted">Note: {b.note}</span>}
                </Link>
                <Button variant="ghost" size="sm" onClick={() => remove(b.id)} aria-label={`Remove ${sectionLabel(b.section.act, b.section.section_no)} from saved`}><Trash2 className="size-4" aria-hidden /></Button>
              </li>
            ))}
          </ul>
        ) : <EmptyState icon={Bookmark} title="Nothing saved yet" action={<Button as={Link} to="/app/laws">Browse laws</Button>}>Press Save on any section to keep it here with a note.</EmptyState>}
      </Panel>
    </>
  )
}
