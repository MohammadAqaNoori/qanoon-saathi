import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api } from '../lib/api'
import { useAuth } from '../auth/AuthContext'

const Ctx = createContext(null)
export const useNotifications = () => useContext(Ctx)

export function NotificationsProvider({ children }) {
  const { user } = useAuth()
  const [state, setState] = useState({ items: [], unread: 0, loaded: false })

  const refresh = useCallback(async () => {
    try { const d = await api.get('/notifications'); setState({ items: d.items, unread: d.unread, loaded: true }) } catch { /* the bell just stays as it was */ }
  }, [])

  useEffect(() => {
    if (!user) return undefined
    refresh()
    const t = setInterval(() => { if (!document.hidden) refresh() }, 60000)
    return () => clearInterval(t)
  }, [user, refresh])

  const markAll = useCallback(async () => {
    await api.post('/notifications/read-all')
    setState((s) => ({ ...s, unread: 0, items: s.items.map((i) => ({ ...i, read: true })) }))
  }, [])
  const markOne = useCallback(async (id) => {
    await api.post(`/notifications/${id}/read`).catch(() => {})
    setState((s) => ({ ...s, unread: Math.max(0, s.unread - (s.items.find((i) => i.id === id && !i.read) ? 1 : 0)), items: s.items.map((i) => (i.id === id ? { ...i, read: true } : i)) }))
  }, [])

  const value = useMemo(() => ({ ...state, refresh, markAll, markOne }), [state, refresh, markAll, markOne])
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}
