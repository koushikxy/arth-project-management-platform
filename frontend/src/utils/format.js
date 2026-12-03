export const STATUSES = [
  { value: 'todo', label: 'Todo' },
  { value: 'in_progress', label: 'In progress' },
  { value: 'completed', label: 'Completed' },
]

export const PRIORITIES = [
  { value: 'high', label: 'High', color: 'text-high' },
  { value: 'medium', label: 'Medium', color: 'text-medium' },
  { value: 'low', label: 'Low', color: 'text-low' },
]

const PROJECT_COLORS = [
  'bg-indigo-500',
  'bg-amber-500',
  'bg-emerald-500',
  'bg-sky-500',
  'bg-rose-500',
  'bg-violet-500',
  'bg-teal-500',
  'bg-orange-500',
]

export const projectColor = (id) => PROJECT_COLORS[Number(id) % PROJECT_COLORS.length]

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
