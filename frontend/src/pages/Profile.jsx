import { useState } from 'react'
import { api } from '../lib/api'
import { useAuth } from '../auth/AuthContext'
import { Alert, Button, Input, PageHeader, Panel, Select } from '../components/ui'

export default function Profile() {
  const { user, setUser } = useAuth()
  const [form, setForm] = useState({ full_name: user.full_name, phone: user.phone || '', language: user.language, default_category: user.default_category || '' })
  const [pw, setPw] = useState({ current_password: '', new_password: '' })
  const [msg, setMsg] = useState(null)
  const [pwMsg, setPwMsg] = useState(null)

  async function save(e) {
    e.preventDefault(); setMsg(null)
    try {
      const updated = await api.patch('/auth/me', { ...form, phone: form.phone || null, default_category: form.default_category || null })
      setUser(updated); setMsg({ tone: 'success', text: 'Profile saved.' })
    } catch (err) { setMsg({ tone: 'error', text: err.message }) }
  }
  async function changePassword(e) {
    e.preventDefault(); setPwMsg(null)
    try { await api.post('/auth/change-password', pw); setPw({ current_password: '', new_password: '' }); setPwMsg({ tone: 'success', text: 'Password changed. Other devices have been signed out.' }) }
    catch (err) { setPwMsg({ tone: 'error', text: err.message }) }
  }

  return (
    <>
      <PageHeader title="Profile and settings" />
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel className="p-6">
          <h2 className="mb-4">Your details</h2>
          <form onSubmit={save} className="space-y-4">
            {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
            <Input label="Full name" required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
            <Input label="Email" value={user.email} disabled hint="Email can’t be changed." readOnly />
            <Input label="Mobile number" inputMode="tel" pattern="(\+92|0)3\d{9}" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
            <Select label="Language" value={form.language} onChange={(e) => setForm({ ...form, language: e.target.value })}>
              <option value="en">English</option><option value="ur">اردو (Urdu)</option>
            </Select>
            <Select label="Default legal category" hint="Pre-selects filters when you search laws." value={form.default_category} onChange={(e) => setForm({ ...form, default_category: e.target.value })}>
              <option value="">No preference</option>
              {['criminal', 'civil', 'family', 'property', 'labour', 'cyber', 'consumer', 'commercial'].map((c) => <option key={c} value={c}>{c[0].toUpperCase() + c.slice(1)}</option>)}
            </Select>
            <Button type="submit">Save changes</Button>
          </form>
        </Panel>
        <Panel className="h-fit p-6">
          <h2 className="mb-4">Change password</h2>
          <form onSubmit={changePassword} className="space-y-4">
            {pwMsg && <Alert tone={pwMsg.tone}>{pwMsg.text}</Alert>}
            <Input label="Current password" type="password" autoComplete="current-password" required value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} />
            <Input label="New password" type="password" autoComplete="new-password" required minLength={10} hint="At least 10 characters with a letter and a number." value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} />
            <Button type="submit" variant="secondary">Change password</Button>
          </form>
        </Panel>
      </div>
    </>
  )
}
