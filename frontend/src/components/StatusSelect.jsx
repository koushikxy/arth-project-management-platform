import { toast } from 'sonner'
import { useUpdateTask } from '../hooks/useTaskMutations'
import { STATUSES } from '../utils/format'
import { StatusBadge, StatusIcon } from './Badges'

export function StatusSelect({ task, className = '' }) {
  const update = useUpdateTask()
  if (!task.permissions.update) return <StatusBadge status={task.status} />

  const change = (status) =>
    update.mutate(
      { id: task.id, changes: { status } },
      {
        onSuccess: () =>
          toast.success(`Moved to ${STATUSES.find((s) => s.value === status).label}`),
      },
    )

  return (
    <label className={`relative inline-flex items-center ${className}`}>
      <span className="sr-only">Status of {task.title}</span>
      <StatusIcon status={task.status} className="pointer-events-none absolute left-2.5 size-3.5" />
      <select
        value={task.status}
        disabled={update.isPending}
        onChange={(e) => change(e.target.value)}
        className="h-8 rounded-lg border border-line bg-surface pr-7 pl-7 text-[13px] shadow-xs disabled:opacity-60"
      >
        {STATUSES.map((s) => (
          <option key={s.value} value={s.value}>
            {s.label}
          </option>
        ))}
      </select>
    </label>
  )
}
