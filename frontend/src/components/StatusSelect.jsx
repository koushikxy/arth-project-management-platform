import { toast } from 'sonner'
import { useUpdateTask } from '../hooks/useTaskMutations'
import { STATUSES } from '../utils/format'
import { StatusBadge } from './Badges'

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
    <label className={`inline-flex items-center ${className}`}>
      <span className="sr-only">Status of {task.title}</span>
      <select
        value={task.status}
        disabled={update.isPending}
        onChange={(e) => change(e.target.value)}
        className="rounded-md border border-line-strong bg-surface py-1 pr-7 pl-2 text-sm disabled:opacity-60"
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
