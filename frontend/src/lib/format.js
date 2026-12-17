const TZ = 'Asia/Karachi'
export const fmtDate = (v, o = { day: 'numeric', month: 'short', year: 'numeric' }) => new Date(v).toLocaleDateString('en-GB', { timeZone: TZ, ...o })
export const fmtTime = (v) => new Date(v).toLocaleTimeString('en-GB', { timeZone: TZ, hour: 'numeric', minute: '2-digit', hour12: true })
export const fmtWhen = (v) => `${fmtDate(v, { weekday: 'short', day: 'numeric', month: 'short' })}, ${fmtTime(v)}`
export const dayKey = (v) => new Date(v).toLocaleDateString('en-CA', { timeZone: TZ })
export const ago = (v) => {
  const s = Math.max(1, Math.round((Date.now() - new Date(v)) / 1000))
  if (s < 60) return 'just now'
  if (s < 3600) return `${Math.floor(s / 60)} min ago`
  if (s < 86400) return `${Math.floor(s / 3600)} h ago`
  return fmtDate(v)
}
