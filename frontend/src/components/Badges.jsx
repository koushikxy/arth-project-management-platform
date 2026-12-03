import { priorityOf, shortDate, statusOf } from '../utils/format'

export function StatusBadge({ status }) {
  const s = statusOf(status)
  return (
    <span className="inline-flex items-center gap-1.5 text-sm whitespace-nowrap">
      <span className={`size-2 rounded-full ${s.color}`} aria-hidden />
      {s.label}
    </span>
  )
}

export function PriorityTag({ priority }) {
  const p = priorityOf(priority)
  return (
    <span
      className={`inline-flex items-center rounded border border-line px-1.5 text-xs font-medium whitespace-nowrap ${p.color}`}
    >
      {p.label}
      <span className="sr-only"> priority</span>
    </span>
  )
}

export function DueDate({ value, overdue }) {
  if (!value) return null
  return (
    <span
      className={`font-mono text-xs whitespace-nowrap ${overdue ? 'font-medium text-danger' : 'text-muted'}`}
    >
      {overdue ? 'Overdue · ' : 'Due '}
      {shortDate(value)}
    </span>
  )
}
