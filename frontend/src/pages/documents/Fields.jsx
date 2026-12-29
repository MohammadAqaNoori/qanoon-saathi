import { Input, Select, Textarea } from '../../components/ui'

export const PATTERNS = {
  cnic: [/^\d{5}-\d{7}-\d$/, 'Use the format 12345-1234567-1.'],
  phone: [/^(\+92|0)3\d{9}$/, 'Use the format 03XXXXXXXXX.'],
  number: [/^\d{1,12}(\.\d{1,2})?$/, 'Enter a number without commas or symbols.'],
}

export function checkField(f, value) {
  const v = (value ?? '').trim()
  if (!v) return f.required === false ? '' : `${f.label} is required.`
  if (PATTERNS[f.type] && !PATTERNS[f.type][0].test(v)) return PATTERNS[f.type][1]
  if (f.type === 'date' && Number.isNaN(Date.parse(v))) return 'Enter a valid date.'
  return ''
}

// 6110112345671 -> 61101-1234567-1 while typing
const formatCnic = (raw) => {
  const d = raw.replace(/\D/g, '').slice(0, 13)
  return [d.slice(0, 5), d.slice(5, 12), d.slice(12)].filter(Boolean).join('-')
}

export function FieldInput({ field, value, error, onChange }) {
  const common = { label: field.label + (field.required === false ? ' (optional)' : ''), hint: field.hint, error, value: value ?? '' }
  if (field.type === 'textarea') return <Textarea {...common} rows={4} maxLength={4000} onChange={(e) => onChange(e.target.value)} />
  if (field.type === 'select') {
    return (
      <Select {...common} onChange={(e) => onChange(e.target.value)}>
        <option value="">Choose…</option>
        {field.options.map((o) => <option key={o}>{o}</option>)}
      </Select>
    )
  }
  if (field.type === 'cnic') return <Input {...common} inputMode="numeric" placeholder="12345-1234567-1" onChange={(e) => onChange(formatCnic(e.target.value))} />
  if (field.type === 'number') return <Input {...common} inputMode="decimal" onChange={(e) => onChange(e.target.value.replace(/[^\d.]/g, ''))} />
  if (field.type === 'date') return <Input {...common} type="date" onChange={(e) => onChange(e.target.value)} />
  if (field.type === 'phone') return <Input {...common} inputMode="tel" placeholder="03001234567" onChange={(e) => onChange(e.target.value)} />
  return <Input {...common} maxLength={field.max_length || 300} onChange={(e) => onChange(e.target.value)} />
}
