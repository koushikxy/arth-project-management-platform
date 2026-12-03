import {
  DndContext,
  KeyboardSensor,
  PointerSensor,
  useDraggable,
  useDroppable,
  useSensor,
  useSensors,
} from '@dnd-kit/core'
import { CSS } from '@dnd-kit/utilities'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useRef } from 'react'
import { Link } from 'react-router'
import { toast } from 'sonner'
import { errorMessage } from '../api/client'
import { tasksApi } from '../api/endpoints'
import { explain, useInvalidateTasks } from '../hooks/useTaskMutations'
import { STATUSES } from '../utils/format'
import { DueDate, PriorityTag, StatusIcon } from './Badges'
import { StatusSelect } from './StatusSelect'
import { Avatar, ErrorState, Skeleton } from './ui'

const BOARD_LIMIT = 100

const MOVE_KEYS = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }

function jumpBetweenColumns(event, { context }) {
  const step = MOVE_KEYS[event.code]
  const { collisionRect, droppableRects } = context
  if (!step || !collisionRect) return undefined
  event.preventDefault()
  const columns = STATUSES.map((s) => droppableRects.get(s.value)).filter(Boolean)
  const x = collisionRect.left + collisionRect.width / 2
  const y = collisionRect.top + collisionRect.height / 2
  const current = Math.max(
    0,
    columns.findIndex((r) => x >= r.left && x <= r.right && y >= r.top && y <= r.bottom),
  )
  const target = columns[Math.min(columns.length - 1, Math.max(0, current + step))]
  return { x: target.left + (target.width - collisionRect.width) / 2, y: target.top + 40 }
}

function Card({ task, refocusRef }) {
  const handle = useRef(null)
  useEffect(() => {
    if (refocusRef.current !== task.id) return
    refocusRef.current = null
    handle.current?.focus()
  }, [refocusRef, task.id, task.status])
  const { attributes, listeners, setNodeRef, setActivatorNodeRef, transform, isDragging } =
    useDraggable({
      id: task.id,
      disabled: !task.permissions.update,
    })
  return (
    <li
      ref={setNodeRef}
      style={{ transform: CSS.Translate.toString(transform) }}
      className={`rounded-lg bg-surface p-3 shadow-[0_1px_1px_rgb(9_30_66/0.2),0_0_1px_rgb(9_30_66/0.3)] transition-[background-color,box-shadow] hover:bg-zinc-50 ${isDragging ? 'relative z-10 shadow-lg' : ''}`}
    >
      <div className="flex items-start gap-2">
        <div className="min-w-0 flex-1">
          <span className="font-mono text-[11px] text-muted">#{task.id}</span>
          <Link
            to={`/tasks/${task.id}`}
            className={`block py-0.5 text-[13.5px] leading-5 font-medium [overflow-wrap:anywhere] hover:underline ${task.status === 'completed' ? 'text-muted' : ''}`}
          >
            {task.title}
          </Link>
        </div>
        {task.permissions.update && (
          <button
            type="button"
            className="-m-1 touch-none rounded-md p-1 text-zinc-400 hover:bg-subtle hover:text-ink"
            aria-label={`Move ${task.title}`}
            ref={(node) => {
              handle.current = node
              setActivatorNodeRef(node)
            }}
            {...attributes}
            {...listeners}
          >
            <svg viewBox="0 0 16 16" className="size-4" aria-hidden>
              {[4, 8, 12].map((y) =>
                [6, 10].map((x) => (
                  <circle key={`${x}${y}`} cx={x} cy={y} r="1.2" fill="currentColor" />
                )),
              )}
            </svg>
          </button>
        )}
      </div>
      {task.description && (
        <p className="mt-0.5 line-clamp-2 text-xs leading-[18px] text-muted [overflow-wrap:anywhere]">
          {task.description}
        </p>
      )}
      <div className="mt-3 flex flex-wrap items-center gap-1.5">
        <PriorityTag priority={task.priority} />
        <DueDate value={task.due_date} overdue={task.is_overdue} />
        <span className="ml-auto">
          {task.assignee ? (
            <Avatar user={task.assignee} size="size-6" />
          ) : (
            <span className="text-xs text-muted">Unassigned</span>
          )}
        </span>
      </div>
      {task.permissions.update && (
        <div className="mt-2.5 border-t border-line pt-2.5 md:hidden">
          <StatusSelect task={task} />
        </div>
      )}
    </li>
  )
}

function Column({ status, tasks, refocusRef }) {
  const { setNodeRef, isOver } = useDroppable({ id: status.value })
  return (
    <section
      ref={setNodeRef}
      aria-labelledby={`col-${status.value}`}
      className={`flex min-h-48 flex-col rounded-xl border p-2 ${isOver ? 'border-accent bg-accent-soft' : 'border-transparent bg-subtle'}`}
    >
      <h3
        id={`col-${status.value}`}
        className="mb-2 flex items-center gap-2 px-1.5 pt-1 text-xs font-semibold tracking-wide text-muted uppercase"
      >
        <StatusIcon status={status.value} />
        {status.label}
        <span className="font-mono text-xs font-normal text-muted">{tasks.length}</span>
      </h3>
      <ul className="flex flex-col gap-1.5">
        {tasks.map((t) => (
          <Card key={t.id} task={t} refocusRef={refocusRef} />
        ))}
      </ul>
      {tasks.length === 0 && (
        <p className="mx-0.5 rounded-lg border border-dashed border-line-strong px-3 py-6 text-center text-[13px] text-muted">
          Nothing here
        </p>
      )}
    </section>
  )
}

export function Board({ projectId }) {
  const queryClient = useQueryClient()
  const invalidate = useInvalidateTasks()
  const queryKey = ['tasks', { project_id: projectId, board: true }]
  const query = useQuery({
    queryKey,
    queryFn: () => tasksApi.list({ project_id: projectId, limit: BOARD_LIMIT, sort: '-priority' }),
  })
  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 6 } }),
    useSensor(KeyboardSensor, { coordinateGetter: jumpBetweenColumns }),
  )

  const refocusRef = useRef(null)
  const move = useMutation({
    mutationFn: ({ id, status }) => tasksApi.update(id, { status }),
    onMutate: async ({ id, status }) => {
      await queryClient.cancelQueries({ queryKey })
      const previous = queryClient.getQueryData(queryKey)
      queryClient.setQueryData(queryKey, (old) => ({
        ...old,
        data: old.data.map((t) => (t.id === id ? { ...t, status } : t)),
      }))
      return { previous }
    },
    onError: (error, variables, context) => {
      queryClient.setQueryData(queryKey, context.previous)
      refocusRef.current = variables.id
      toast.error(explain(error))
    },
    onSettled: invalidate,
  })

  if (query.isPending) {
    return (
      <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
        {STATUSES.map((s) => (
          <Skeleton key={s.value} className="h-64" />
        ))}
      </div>
    )
  }
  if (query.isError) {
    return <ErrorState message={errorMessage(query.error)} onRetry={() => query.refetch()} />
  }

  const tasks = query.data.data
  const onDragEnd = ({ active, over }) => {
    const task = tasks.find((t) => t.id === active.id)
    if (!over || !task || task.status === over.id) return
    refocusRef.current = task.id
    move.mutate({ id: task.id, status: over.id })
  }

  return (
    <>
      <DndContext
        sensors={sensors}
        onDragEnd={onDragEnd}
        accessibility={{
          screenReaderInstructions: {
            draggable:
              'Press space to pick up the task, arrow keys to move it to another column, space to drop.',
          },
        }}
      >
        <div className="grid grid-cols-1 items-start gap-3 md:grid-cols-3">
          {STATUSES.map((s) => (
            <Column
              key={s.value}
              status={s}
              tasks={tasks.filter((t) => t.status === s.value)}
              refocusRef={refocusRef}
            />
          ))}
        </div>
      </DndContext>
      {query.data.meta.total > BOARD_LIMIT && (
        <p className="mt-3 text-sm text-muted">
          The board shows the first {BOARD_LIMIT} tasks. Use the List tab to see all{' '}
          {query.data.meta.total}.
        </p>
      )}
    </>
  )
}
