// Access token lives in memory only; the refresh token is an HttpOnly cookie the page can't read.
let accessToken = null
let refreshing = null

export class ApiError extends Error {
  constructor(status, message, details) {
    super(message)
    this.status = status
    this.details = details
  }
}

export const setAccessToken = (t) => { accessToken = t }

function messageFrom(data, status) {
  if (!data) return 'Something went wrong. Please try again.'
  if (typeof data.detail === 'string') return data.detail
  if (data.detail && typeof data.detail === 'object' && !Array.isArray(data.detail) && data.detail.message) return data.detail.message
  if (Array.isArray(data.detail) && data.detail.length) {
    const first = data.detail[0]
    const field = (first.loc || []).filter((p) => p !== 'body').join(' ')
    const msg = (first.msg || '').replace(/^Value error, /, '')
    return field && !msg.toLowerCase().includes(field.toLowerCase()) ? `${field}: ${msg}` : msg
  }
  return status >= 500 ? 'Something went wrong on our side. Please try again.' : 'Request failed.'
}

async function refreshSession() {
  if (!refreshing) {
    refreshing = fetch('/api/auth/refresh', { method: 'POST', credentials: 'include', headers: { 'X-Requested-With': 'fetch' } })
      .then(async (r) => {
        if (!r.ok) return null
        const data = await r.json()
        accessToken = data.access_token
        return data
      })
      .catch(() => null)
      .finally(() => { refreshing = null })
  }
  return refreshing
}

export async function request(path, { method = 'GET', body, form, auth = true, retry = true, signal } = {}) {
  const headers = { 'X-Requested-With': 'fetch' }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (auth && accessToken) headers.Authorization = `Bearer ${accessToken}`
  const res = await fetch(`/api${path}`, {
    method,
    headers,
    credentials: 'include',
    signal,
    body: form ?? (body !== undefined ? JSON.stringify(body) : undefined),
  })
  if (res.status === 401 && auth && retry && path !== '/auth/login') {
    const data = await refreshSession()
    if (data) return request(path, { method, body, form, auth, retry: false, signal })
  }
  if (res.status === 204) return null
  const ct = res.headers.get('content-type') || ''
  const data = ct.includes('json') ? await res.json().catch(() => null) : null
  if (!res.ok) throw new ApiError(res.status, messageFrom(data, res.status), data)
  return ct.includes('json') ? data : res
}

export async function download(path, fallbackName) {
  const res = await request(path)
  const blob = await res.blob()
  const cd = res.headers.get('content-disposition') || ''
  const m = /filename\*=UTF-8''([^;]+)/.exec(cd)
  const name = m ? decodeURIComponent(m[1]) : fallbackName
  const url = URL.createObjectURL(blob)
  const a = Object.assign(document.createElement('a'), { href: url, download: name })
  document.body.appendChild(a); a.click(); a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export const api = {
  get: (p, o) => request(p, o),
  post: (p, body, o) => request(p, { method: 'POST', body, ...o }),
  patch: (p, body, o) => request(p, { method: 'PATCH', body, ...o }),
  put: (p, body, o) => request(p, { method: 'PUT', body, ...o }),
  del: (p, o) => request(p, { method: 'DELETE', ...o }),
  upload: (p, form) => request(p, { method: 'POST', form }),
  restore: refreshSession,
}

// POST that returns a text/event-stream. Calls onEvent(name, data) for each event.
export async function streamPost(path, body, onEvent, signal) {
  const send = () => fetch(`/api${path}`, { method: 'POST', signal, credentials: 'include', headers: { 'Content-Type': 'application/json', 'X-Requested-With': 'fetch', ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}) }, body: JSON.stringify(body) })
  let res = await send()
  if (res.status === 401 && (await refreshSession())) res = await send()
  if (!res.ok) {
    const data = await res.json().catch(() => null)
    throw new ApiError(res.status, messageFrom(data, res.status), data)
  }
  const reader = res.body.getReader()
  const dec = new TextDecoder()
  let buf = ''
  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    buf += dec.decode(value, { stream: true })
    let i
    while ((i = buf.indexOf('\n\n')) >= 0) {
      const block = buf.slice(0, i)
      buf = buf.slice(i + 2)
      const ev = /^event: (.*)$/m.exec(block)?.[1]
      const data = /^data: (.*)$/m.exec(block)?.[1]
      if (ev && data) onEvent(ev, JSON.parse(data))
    }
  }
}
