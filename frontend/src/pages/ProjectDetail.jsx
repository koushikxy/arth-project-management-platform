import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Activity, Columns3, List, Plus, Users } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router'
import { toast } from 'sonner'
import { errorMessage } from '../api/client'
import { projectsApi, tasksApi } from '../api/endpoints'
import { ActivityList } from '../components/ActivityList'
import { Board } from '../components/Board'
import { MemberPanel } from '../components/MemberPanel'
import { ConfirmDialog, Modal } from '../components/Modal'
import { ProjectForm } from '../components/ProjectForm'
import { TaskForm } from '../components/TaskForm'
import { TaskList } from '../components/TaskList'
import { Avatar, BackLink, Button, ErrorState, PageHeader, Skeleton } from '../components/ui'
import { useProjectEvents } from '../hooks/useProjectEvents'
import { useInvalidateTasks } from '../hooks/useTaskMutations'
import { usePageTitle } from '../hooks/usePageTitle'

const TABS = [
  { id: 'board', label: 'Board', icon: Columns3 },
  { id: 'list', label: 'List', icon: List },
  { id: 'members', label: 'Members', icon: Users },
  { id: 'activity', label: 'Activity', icon: Activity },
]

function Tabs({ current, onChange, counts }) {
  return (
    <div
      role="tablist"
      aria-label="Project views"
      className="mb-5 flex gap-1 overflow-x-auto overflow-y-hidden border-b border-line"
    >
      {TABS.map((tab) => (
        <button
          key={tab.id}
          type="button"
          role="tab"
          id={`tab-${tab.id}`}
          aria-selected={current === tab.id}
          aria-controls={`panel-${tab.id}`}
          onClick={() => onChange(tab.id)}
          className={`inline-flex shrink-0 items-center gap-1.5 border-b-2 px-2.5 py-2 text-[13px] font-medium ${
            current === tab.id
              ? 'border-ink text-ink'
              : 'border-transparent text-muted hover:text-ink'
          }`}
        >
          <tab.icon className="size-4" aria-hidden />
          {tab.label}
          {counts[tab.id] !== undefined && (
            <span className="font-mono text-xs text-muted">{counts[tab.id]}</span>
          )}
        </button>
      ))}
    </div>
  )
}

export default function ProjectDetail() {
  const { projectId } = useParams()
  const id = Number(projectId)
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const invalidateTasks = useInvalidateTasks()
  const [params, setParams] = useSearchParams()
  const tab = TABS.some((t) => t.id === params.get('view')) ? params.get('view') : 'board'
  const [dialog, setDialog] = useState(null)

  const query = useQuery({ queryKey: ['project', id], queryFn: () => projectsApi.get(id) })
  const live = useProjectEvents(query.isSuccess ? id : null)
  const project = query.data?.data
  usePageTitle(project?.name)

  const createTask = useMutation({
    mutationFn: (body) => tasksApi.create(id, body),
    onSuccess: async () => {
      toast.success('Task created')
      setDialog(null)
      await invalidateTasks()
    },
  })

  const updateProject = useMutation({
    mutationFn: (body) => projectsApi.update(id, body),
    onSuccess: () => {
      toast.success('Project updated')
      setDialog(null)
      queryClient.invalidateQueries({ queryKey: ['project', id] })
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      queryClient.invalidateQueries({ queryKey: ['activity', id] })
    },
  })

  const deleteProject = useMutation({
    mutationFn: () => projectsApi.remove(id),
    onSuccess: () => {
      toast.success('Project deleted')
      queryClient.removeQueries({ queryKey: ['project', id] })
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      navigate('/projects')
    },
    onError: (error) => toast.error(errorMessage(error)),
  })

  if (query.isPending) {
    return (
      <>
        <Skeleton className="mb-3 h-8 w-64" />
        <Skeleton className="mb-8 h-5 w-96 max-w-full" />
        <Skeleton className="h-72" />
      </>
    )
  }

  if (query.isError) {
    const status = query.error.response?.status
    const message =
      status === 403
        ? 'You are not a member of this project. Ask its owner to add you.'
        : status === 404
          ? 'This project does not exist or was deleted.'
          : errorMessage(query.error)
    return (
      <>
        <BackLink to="/projects">All projects</BackLink>
        <PageHeader title="Project unavailable" />
        <ErrorState message={message} onRetry={status >= 500 || !status ? query.refetch : null} />
        <Link to="/projects" className="mt-4 inline-block py-1 text-sm text-accent hover:underline">
          Back to projects
        </Link>
      </>
    )
  }

  const counts = project.task_counts
  const total = counts.todo + counts.in_progress + counts.completed

  return (
    <>
      <BackLink to="/projects">All projects</BackLink>
      <PageHeader
        title={project.name}
        description={project.description}
        actions={
          <>
            {project.permissions.update && (
              <Button variant="secondary" onClick={() => setDialog('edit')}>
                Edit
              </Button>
            )}
            {project.permissions.delete && (
              <Button variant="dangerOutline" onClick={() => setDialog('delete')}>
                Delete
              </Button>
            )}
            <Button onClick={() => setDialog('task')}>
              <Plus className="size-4" aria-hidden />
              New task
            </Button>
          </>
        }
      >
        <nav
          aria-label="Breadcrumb"
          className="mb-1 flex items-center gap-1.5 text-[13px] text-muted"
        >
          <Link to="/projects" className="hover:text-ink hover:underline">
            Projects
          </Link>
          <span aria-hidden>/</span>
          <span className="truncate text-ink">{project.name}</span>
        </nav>
      </PageHeader>

      <div className="-mt-3 mb-5 flex flex-wrap items-center gap-x-5 gap-y-2 text-[13px] text-muted">
        <span className="inline-flex items-center gap-2">
          <Avatar user={project.owner} size="size-5" />
          Owner {project.owner.name}
        </span>
        <span className="inline-flex items-center gap-2">
          <span
            className="h-1.5 w-28 overflow-hidden rounded-full bg-zinc-200"
            role="progressbar"
            aria-label="Tasks completed"
            aria-valuenow={total ? Math.round((counts.completed / total) * 100) : 0}
            aria-valuemin={0}
            aria-valuemax={100}
          >
            <span
              className="block h-full rounded-full bg-done"
              style={{ width: `${total ? (counts.completed / total) * 100 : 0}%` }}
            />
          </span>
          <span>
            <span className="font-mono">{counts.completed}</span> of{' '}
            <span className="font-mono">{total}</span> done
          </span>
        </span>
        {live && (
          <span
            className="inline-flex items-center gap-1.5 font-medium text-done"
            title="Changes by teammates show up here without a refresh"
          >
            <span className="relative flex size-1.5">
              <span className="absolute inline-flex size-full animate-ping rounded-full bg-done opacity-60" />
              <span className="relative inline-flex size-1.5 rounded-full bg-done" />
            </span>
            Live
          </span>
        )}
      </div>

      <Tabs
        current={tab}
        onChange={(next) => setParams(next === 'board' ? {} : { view: next }, { replace: true })}
        counts={{ list: total, members: project.member_count }}
      />

      <div role="tabpanel" id={`panel-${tab}`} aria-labelledby={`tab-${tab}`}>
        {tab === 'board' && <Board projectId={id} />}
        {tab === 'list' && (
          <TaskList
            scope={{ project_id: id }}
            emptyText="Add the first task for this project."
            emptyAction={<Button onClick={() => setDialog('task')}>New task</Button>}
          />
        )}
        {tab === 'members' && <MemberPanel project={project} />}
        {tab === 'activity' && <ActivityList projectId={id} />}
      </div>

      <Modal open={dialog === 'task'} onClose={() => setDialog(null)} title="New task">
        <TaskForm
          members={project.members}
          submitLabel="Create task"
          onSubmit={(body) => createTask.mutateAsync(body)}
          onCancel={() => setDialog(null)}
        />
      </Modal>
      <Modal open={dialog === 'edit'} onClose={() => setDialog(null)} title="Edit project">
        <ProjectForm
          project={project}
          submitLabel="Save changes"
          onSubmit={(body) => updateProject.mutateAsync(body)}
          onCancel={() => setDialog(null)}
        />
      </Modal>
      <ConfirmDialog
        open={dialog === 'delete'}
        title="Delete this project?"
        text={`“${project.name}” and all ${total} of its tasks will be deleted for everyone. This can’t be undone.`}
        confirmLabel="Delete project"
        loading={deleteProject.isPending}
        onConfirm={() => deleteProject.mutate()}
        onClose={() => setDialog(null)}
      />
    </>
  )
}
