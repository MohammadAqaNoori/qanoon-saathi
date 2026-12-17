import { Star } from 'lucide-react'
import { cx } from './ui'

export function Rating({ value, count }) {
  if (!count) return <span className="text-sm text-muted">No reviews yet</span>
  return (
    <span className="inline-flex items-center gap-1 text-sm" title={`${value} out of 5`}>
      <Star className="size-4 fill-brass text-brass" aria-hidden />
      <span className="font-medium">{Number(value).toFixed(1)}</span>
      <span className="text-muted">({count})</span>
    </span>
  )
}

export function StarPicker({ value, onChange }) {
  return (
    <div role="radiogroup" aria-label="Rating" className="flex gap-1">
      {[1, 2, 3, 4, 5].map((n) => (
        <button key={n} type="button" role="radio" aria-checked={value === n} aria-label={`${n} star${n > 1 ? 's' : ''}`} onClick={() => onChange(n)} className="rounded p-0.5 hover:bg-line-soft">
          <Star className={cx('size-6', n <= value ? 'fill-brass text-brass' : 'text-line')} aria-hidden />
        </button>
      ))}
    </div>
  )
}
