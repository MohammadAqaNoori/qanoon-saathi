import { Fragment } from 'react'
import { Badge } from '../../components/ui'
import { categoryLabel } from '../../lib/constants'

// ts_headline wraps matches in <mark>…</mark>. Render them as React nodes instead of injecting HTML.
export function Highlight({ text }) {
  const parts = String(text || '').split(/(<mark>.*?<\/mark>)/g)
  return (
    <>
      {parts.map((p, i) =>
        p.startsWith('<mark>')
          ? <mark key={i} className="rounded-sm bg-brass-tint px-0.5 text-ink">{p.slice(6, -7)}</mark>
          : <Fragment key={i}>{p.replace(/<\/?mark>/g, '')}</Fragment>,
      )}
    </>
  )
}

export const ActBadge = ({ category }) => <Badge tone="brand">{categoryLabel(category)}</Badge>

// "10-A" reads better as "10A" in running text; keep the stored form for links.
export const sectionLabel = (act, no) => `${act === 'Constitution' ? 'Article' : act.toLowerCase().includes('rules') ? 'Rule' : 'Section'} ${no.replace('-', '')}`
