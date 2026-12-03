import { useMutation, useQuery } from '@tanstack/react-query'
import {
  CalendarDays,
  CircleCheckBig,
  CircleDot,
  Clock,
  History,
  Signal,
  UserRound,
  UserRoundPen,
} from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { toast } from 'sonner'
import { errorMessage } from '../api/client'
import { projectsApi, tasksApi } from '../api/endpoints'
import { Attachments } from '../components/Attachments'
import { DueDate, PriorityTag } from '../components/Badges'
import { ConfirmDialog, Modal } from '../components/Modal'
import { StatusSelect } from '../components/StatusSelect'
import { TaskForm } from '../components/TaskForm'
import { Avatar, BackLink, Button, ErrorState, PageHeader, Skeleton } from '../components/ui'
import { useProjectEvents } from '../hooks/useProjectEvents'
import { useDeleteTask, useInvalidateTasks } from '../hooks/useTaskMutations'
import { dateTime, longDate, projectColor } from '../utils/format'
import { usePageTitle } from '../hooks/usePageTitle'

function Row({ label, icon: Icon, children }) {
  return (
    <div className="grid min-h-11 grid-cols-[112px_minmax(0,1fr)] items-center gap-3 py-1.5">
      <dt className="flex items-center gap-2 text-[13px] text-muted">
        <Icon className="size-4 shrink-0 text-zinc-400" aria-hidden />
        {label}
      </dt>
      <dd className="min-w-0 text-[13px]">{children}</dd>
    </div>
  )
}

function Person({ user, empty }) {
  if (!user) return <span className="text-muted">{empty}</span>
  return (
    <span className="flex items-center gap-2">
      <Avatar user={user} size="size-6" />
      <span className="truncate">{user.name}</span>
    </span>
  )
}

export default function TaskDetail() {
  const { taskId } = useParams()
  const id = Number(taskId)
  const navigate = useNavigate()
  const invalidate = useInvalidateTasks()
  const [dialog, setDialog] = useState(null)

  const query = useQuery({ queryKey: ['task', id], queryFn: () => tasksApi.get(id) })
  const task = query.data?.data
  usePageTitle(task?.title)
  useProjectEvents(task?.project_id)
  const project = useQuery({
    queryKey: ['project', task?.project_id],
    queryFn: () => projectsApi.get(task.project_id),
    enabled: Boolean(task && dialog === 'edit'),
  })

  const save = useMutation({
    mutationFn: (changes) => tasksApi.update(id, changes),
    onSuccess: async () => {
      toast.success('Task saved')
      setDialog(null)
      await invalidate()
    },
  })
  const remove = useDeleteTask(() => navigate(`/projects/${task.project_id}`))

  if (query.isPending) {
    return (
      <>
        <Skeleton className="mb-3 h-8 w-80 max-w-full" />
        <Skeleton className="h-80" />
      </>
    )
  }

  if (query.isError) {
    const status = query.error.response?.status
    const message =
      status === 403
        ? 'This task belongs to a project you are not a member of.'
        : status === 404
          ? 'This task does not exist or was deleted.'
          : errorMessage(query.error)
    return (
      <>
        <BackLink to="/my-tasks">My tasks</BackLink>
        <PageHeader title="Task unavailable" />
        <ErrorState message={message} onRetry={status >= 500 || !status ? query.refetch : null} />
      </>
    )
  }

  const cannotEdit = !task.permissions.update
  const deleteHint =
    task.status !== 'todo'
      ? 'Only tasks in Todo can be deleted.'
      : 'Only the project owner can delete tasks.'

  return (
    <div>
      <BackLink to={`/projects/${task.project_id}`}>{task.project_name}</BackLink>
      <PageHeader
        title={task.title}
        actions={
          <>
            {task.permissions.update && (
              <Button variant="secondary" onClick={() => setDialog('edit')}>
                Edit
              </Button>
            )}
            {task.permissions.delete && (
              <Button variant="dangerOutline" onClick={() => setDialog('delete')}>
                Delete
              </Button>
            )}
          </>
        }
      >
        <nav
          aria-label="Breadcrumb"
          className="mb-1 flex items-center gap-1.5 text-[13px] text-muted"
        >
          <span className={`size-2.5 rounded-[3px] ${projectColor(task.project_id)}`} aria-hidden />
          <Link to={`/projects/${task.project_id}`} className="hover:text-ink hover:underline">
            {task.project_name}
          </Link>
          <span aria-hidden>/</span>
          <span className="font-mono text-xs">#{task.id}</span>
        </nav>
      </PageHeader>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1fr)_300px] lg:gap-10">
        <div className="min-w-0">
          <section>
            <h2 className="mb-2 text-[13px] font-semibold text-muted">Description</h2>
            {task.description ? (
              <p className="text-[15px] leading-7 whitespace-pre-wrap [overflow-wrap:anywhere]">
                {task.description}
              </p>
            ) : (
              <p className="text-muted">No description yet. Add one before completing the task.</p>
            )}
          </section>

          <Attachments task={task} />

          {(cannotEdit || !task.permissions.delete) && (
            <p className="mt-8 border-t border-line pt-4 text-sm text-muted">
              {cannotEdit && 'Only the creator or the assignee can edit this task. '}
              {!task.permissions.delete && deleteHint}
            </p>
          )}
        </div>
        <aside className="rounded-xl border border-line bg-surface px-4 py-2 shadow-xs lg:sticky lg:top-6">
          <h2 className="sr-only">Details</h2>
          <dl className="divide-y divide-line">
            <Row label="Status" icon={CircleDot}>
              <StatusSelect task={task} />
            </Row>
            <Row label="Priority" icon={Signal}>
              <PriorityTag priority={task.priority} />
            </Row>
            <Row label="Due date" icon={CalendarDays}>
              {task.due_date ? (
                <span className="flex flex-wrap items-center gap-2">
                  {longDate(`${task.due_date}T00:00`)}
                  {task.is_overdue && <DueDate value={task.due_date} overdue />}
                </span>
              ) : (
                <span className="text-muted">No due date</span>
              )}
            </Row>
            <Row label="Assignee" icon={UserRound}>
              <Person user={task.assignee} empty="Unassigned" />
            </Row>
            <Row label="Created by" icon={UserRoundPen}>
              <Person user={task.creator} />
            </Row>
            <Row label="Created" icon={Clock}>
              <span>{dateTime(task.created_at)}</span>
            </Row>
            <Row label="Updated" icon={History}>
              <span>{dateTime(task.updated_at)}</span>
            </Row>
            {task.completed_at && (
              <Row label="Completed" icon={CircleCheckBig}>
                <span>{dateTime(task.completed_at)}</span>
              </Row>
            )}
          </dl>
        </aside>
      </div>

      <Modal open={dialog === 'edit'} onClose={() => setDialog(null)} title="Edit task">
        {project.data ? (
          <TaskForm
            task={task}
            members={project.data.data.members}
            submitLabel="Save task"
            onSubmit={(changes) => save.mutateAsync(changes)}
            onCancel={() => setDialog(null)}
          />
        ) : project.isError ? (
          <ErrorState message={errorMessage(project.error)} />
        ) : (
          <Skeleton className="h-72" />
        )}
      </Modal>
      <ConfirmDialog
        open={dialog === 'delete'}
        title="Delete this task?"
        text={`“${task.title}” will be removed from the project. This can’t be undone.`}
        confirmLabel="Delete task"
        loading={remove.isPending}
        onConfirm={() => remove.mutate(id)}
        onClose={() => setDialog(null)}
      />
    </div>
  )
}
