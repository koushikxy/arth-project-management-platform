export const STATUSES = [
  { value: 'todo', label: 'Todo', color: 'bg-todo' },
  { value: 'in_progress', label: 'In progress', color: 'bg-progress' },
  { value: 'completed', label: 'Completed', color: 'bg-done' },
]

export const PRIORITIES = [
  { value: 'high', label: 'High', color: 'text-danger' },
  { value: 'medium', label: 'Medium', color: 'text-progress' },
  { value: 'low', label: 'Low', color: 'text-muted' },
]

export const statusOf = (value) => STATUSES.find((s) => s.value === value) ?? STATUSES[0]
export const priorityOf = (value) => PRIORITIES.find((p) => p.value === value) ?? PRIORITIES[1]

const dateFormat = new Intl.DateTimeFormat(undefined, { day: 'numeric', month: 'short' })
const fullDateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' })
const dateTimeFormat = new Intl.DateTimeFormat(undefined, {
  dateStyle: 'medium',
  timeStyle: 'short',
})

export function parseDay(value) {
  const [y, m, d] = value.split('-').map(Number)
  return new Date(y, m - 1, d)
}

export const shortDate = (value) => (value ? dateFormat.format(parseDay(value)) : '')
export const longDate = (value) => (value ? fullDateFormat.format(new Date(value)) : '')
export const dateTime = (value) => (value ? dateTimeFormat.format(new Date(value)) : '')

export function todayIso() {
  const now = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

export function timeAgo(value) {
  const seconds = Math.round((Date.now() - new Date(value).getTime()) / 1000)
  if (seconds < 60) return 'just now'
  const minutes = Math.round(seconds / 60)
  if (minutes < 60) return `${minutes} min ago`
  const hours = Math.round(minutes / 60)
  if (hours < 24) return `${hours} h ago`
  const days = Math.round(hours / 24)
  return days < 30 ? `${days} d ago` : longDate(value)
}

export function initials(name = '') {
  const parts = name.trim().split(/\s+/)
  return ((parts[0]?.[0] ?? '') + (parts.length > 1 ? parts.at(-1)[0] : '')).toUpperCase()
}
