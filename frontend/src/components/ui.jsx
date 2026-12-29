import { forwardRef, useId } from 'react'
import { Loader2, AlertCircle, CheckCircle2, Info } from 'lucide-react'

const cx = (...c) => c.filter(Boolean).join(' ')

const variants = {
  primary: 'bg-brand text-white hover:bg-brand-hover disabled:bg-brand/50',
  gold: 'bg-gold text-brand-deep hover:bg-gold-hover disabled:bg-gold/50',
  secondary: 'bg-surface text-ink border border-line hover:bg-paper disabled:text-muted',
  ghost: 'text-ink hover:bg-line-soft disabled:text-muted',
  danger: 'bg-danger text-white hover:bg-[#962d22] disabled:bg-danger/50',
}
const sizes = { sm: 'h-8 px-4 text-sm', md: 'h-10 px-5 text-sm', lg: 'h-11 px-6 text-[15px]' }

export const Button = forwardRef(function Button(
  { variant = 'primary', size = 'md', loading, className, children, disabled, as: As = 'button', ...rest },
  ref,
) {
  return (
    <As
      ref={ref}
      disabled={disabled || loading}
      className={cx(
        'inline-flex items-center justify-center gap-2 rounded-full font-semibold transition-colors disabled:cursor-not-allowed',
        variants[variant], sizes[size], className,
      )}
      {...rest}
    >
      {loading && <Loader2 className="size-4 animate-spin" aria-hidden />}
      {children}
    </As>
  )
})

export const Field = ({ label, hint, error, children, htmlFor }) => (
  <div className="space-y-1.5">
    {label && <label htmlFor={htmlFor} className="block text-sm font-medium">{label}</label>}
    {children}
    {hint && !error && <p className="text-[13px] text-muted">{hint}</p>}
    {error && <p className="text-[13px] text-danger" role="alert">{error}</p>}
  </div>
)

const inputBase =
  'w-full rounded-control border border-line bg-surface px-3 text-[15px] placeholder:text-muted/70 focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20 disabled:bg-paper'

export const Input = forwardRef(function Input({ label, hint, error, className, id, ...rest }, ref) {
  const auto = useId()
  const fid = id || auto
  return (
    <Field label={label} hint={hint} error={error} htmlFor={fid}>
      <input ref={ref} id={fid} aria-invalid={!!error} className={cx(inputBase, 'h-10', className)} {...rest} />
    </Field>
  )
})

export const Textarea = forwardRef(function Textarea({ label, hint, error, className, id, rows = 4, ...rest }, ref) {
  const auto = useId()
  const fid = id || auto
  return (
    <Field label={label} hint={hint} error={error} htmlFor={fid}>
      <textarea ref={ref} id={fid} rows={rows} aria-invalid={!!error} className={cx(inputBase, 'py-2', className)} {...rest} />
    </Field>
  )
})

export const Select = forwardRef(function Select({ label, hint, error, className, id, children, ...rest }, ref) {
  const auto = useId()
  const fid = id || auto
  return (
    <Field label={label} hint={hint} error={error} htmlFor={fid}>
      <select ref={ref} id={fid} className={cx(inputBase, 'h-10', className)} {...rest}>{children}</select>
    </Field>
  )
})

export const Panel = ({ className, children, ...rest }) => (
  <section className={cx('rounded-panel border border-line bg-surface', className)} {...rest}>{children}</section>
)

const tones = {
  neutral: 'bg-line-soft text-muted',
  brand: 'bg-brand-tint text-brand',
  brass: 'bg-brass-tint text-brass',
  ok: 'bg-ok-tint text-ok',
  danger: 'bg-danger-tint text-danger',
}
export const Badge = ({ tone = 'neutral', children }) => (
  <span className={cx('inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium', tones[tone])}>{children}</span>
)

const alertTone = {
  error: ['bg-danger-tint text-danger border-danger/20', AlertCircle],
  success: ['bg-ok-tint text-ok border-ok/20', CheckCircle2],
  info: ['bg-brand-tint text-brand border-brand/20', Info],
  warn: ['bg-brass-tint text-brass border-brass/20', Info],
}
export const Alert = ({ tone = 'info', children }) => {
  const [cls, Icon] = alertTone[tone]
  return (
    <div role={tone === 'error' ? 'alert' : 'status'} className={cx('flex gap-2.5 rounded-control border px-3.5 py-3 text-sm', cls)}>
      <Icon className="mt-0.5 size-4 shrink-0" aria-hidden />
      <div>{children}</div>
    </div>
  )
}

export const Spinner = ({ label = 'Loading' }) => (
  <div className="flex items-center justify-center gap-2 py-16 text-muted" role="status">
    <Loader2 className="size-5 animate-spin" aria-hidden /> <span className="text-sm">{label}</span>
  </div>
)

export const EmptyState = ({ icon: Icon, title, children, action }) => (
  <div className="flex flex-col items-center px-6 py-14 text-center">
    {Icon && <Icon className="mb-3 size-8 text-muted" aria-hidden strokeWidth={1.5} />}
    <h3 className="font-sans text-base font-semibold tracking-normal">{title}</h3>
    {children && <p className="mt-1 max-w-sm text-sm text-muted">{children}</p>}
    {action && <div className="mt-4">{action}</div>}
  </div>
)

export const PageHeader = ({ title, children, actions, image, dark }) => {
  if (image) {
    return (
      <header
        className={cx('relative mb-8 overflow-hidden rounded-panel border border-line', dark ? 'bg-brand-deep text-white' : 'bg-paper')}
        style={{ backgroundImage: `url(/images/${image}.jpg)`, backgroundSize: 'cover', backgroundPosition: 'right center' }}
      >
        <div className={cx('flex min-h-[170px] flex-wrap items-end justify-between gap-4 px-6 py-8 sm:px-8', dark ? '' : 'bg-gradient-to-r from-paper via-paper/90 to-transparent')}>
          <div className="max-w-xl">
            <h1 className="!text-[1.9rem]">{title}</h1>
            {children && <p className={cx('mt-1.5', dark ? 'text-white/80' : 'text-muted')}>{children}</p>}
          </div>
          {actions && <div className="flex gap-2">{actions}</div>}
        </div>
      </header>
    )
  }
  return (
    <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div className="max-w-2xl">
        <h1 className="!text-[1.75rem]">{title}</h1>
        {children && <p className="mt-1.5 text-muted">{children}</p>}
      </div>
      {actions && <div className="flex gap-2">{actions}</div>}
    </header>
  )
}

export const Disclaimer = () => (
  <p className="text-[13px] leading-snug text-muted">
    Qanoon Saathi explains the law and helps you prepare. It is not a lawyer and does not give legal advice. For your own case, speak to a licensed advocate.
  </p>
)

export { cx }
