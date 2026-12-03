import { useMutation, useQuery } from '@tanstack/react-query'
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
import { Avatar, Button, ErrorState, PageHeader, Skeleton } from '../components/ui'
import { useProjectEvents } from '../hooks/useProjectEvents'
import { useDeleteTask, useInvalidateTasks } from '../hooks/useTaskMutations'
import { dateTime, longDate } from '../utils/format'

function Row({ label, children }) {
  return (
    <div className="grid grid-cols-[120px_minmax(0,1fr)] items-center gap-3 py-2.5">
      <dt className="text-sm text-muted">{label}</dt>
      <dd className="min-w-0">{children}</dd>
    </div>
  )
}

function Person({ user, empty }) {
  if (!user) return <span className="text-muted">{empty}</span>
  return (
    <span className="flex items-center gap-2">
      <Avatar user={user} />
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
        <Skeleton className="h-80 max-w-3xl" />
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
    <div className="max-w-3xl">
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
              <Button variant="secondary" onClick={() => setDialog('delete')}>
                Delete
              </Button>
            )}
          </>
        }
      >
        <nav aria-label="Breadcrumb" className="mb-1 text-sm text-muted">
          <Link to={`/projects/${task.project_id}`} className="hover:underline">
            {task.project_name}
          </Link>
        </nav>
      </PageHeader>

      <div className="rounded-lg border border-line bg-surface px-5 py-2">
        <dl className="divide-y divide-line">
          <Row label="Status">
            <StatusSelect task={task} />
          </Row>
          <Row label="Priority">
            <PriorityTag priority={task.priority} />
          </Row>
          <Row label="Due date">
            {task.due_date ? (
              <span className="flex flex-wrap items-center gap-2">
                {longDate(`${task.due_date}T00:00`)}
                {task.is_overdue && <DueDate value={task.due_date} overdue />}
              </span>
            ) : (
              <span className="text-muted">No due date</span>
            )}
          </Row>
          <Row label="Assignee">
            <Person user={task.assignee} empty="Unassigned" />
          </Row>
          <Row label="Created by">
            <Person user={task.creator} />
          </Row>
          <Row label="Created">
            <span className="text-sm">{dateTime(task.created_at)}</span>
          </Row>
          <Row label="Updated">
            <span className="text-sm">{dateTime(task.updated_at)}</span>
          </Row>
          {task.completed_at && (
            <Row label="Completed">
              <span className="text-sm">{dateTime(task.completed_at)}</span>
            </Row>
          )}
        </dl>
      </div>

      <section className="mt-6">
        <h2 className="mb-2 font-semibold">Description</h2>
        {task.description ? (
          <p className="whitespace-pre-wrap">{task.description}</p>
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
