import { useQuery } from '@tanstack/react-query'
import {
  ArrowRight,
  CircleCheck,
  CircleDashed,
  FolderKanban,
  FolderOpen,
  ListTodo,
} from 'lucide-react'
import { Link } from 'react-router'
import { errorMessage } from '../api/client'
import { dashboardApi } from '../api/endpoints'
import { DueDate, StatusIcon } from '../components/Badges'
import { ProjectCard } from '../components/ProjectCard'
import { Avatar, EmptyState, ErrorState, PageHeader, Skeleton } from '../components/ui'
import { useAuth } from '../context/auth'
import { projectColor, statusOf } from '../utils/format'
import { usePageTitle } from '../hooks/usePageTitle'

const STATS = [
  { key: 'total_projects', label: 'Total projects', icon: FolderKanban },
  { key: 'active_projects', label: 'Active projects', hint: 'with open tasks', icon: FolderOpen },
  { key: 'total_tasks', label: 'Total tasks', icon: ListTodo },
  { key: 'completed_tasks', label: 'Completed tasks', icon: CircleCheck },
  { key: 'pending_tasks', label: 'Pending tasks', hint: 'todo or in progress', icon: CircleDashed },
]

const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`

function summary(stats) {
  if (!stats?.my_open_tasks) return 'Here is where your projects stand.'
  const overdue = stats.overdue_tasks ? `, ${plural(stats.overdue_tasks, 'task')} overdue` : ''
  return `You have ${plural(stats.my_open_tasks, 'open task')} assigned to you${overdue}.`
}

function StatCard({ label, hint, value, icon: Icon }) {
  return (
    <div className="rounded-xl border border-line bg-surface px-4 py-3.5 shadow-xs">
      <dt className="flex items-center justify-between gap-2 text-[13px] text-muted">
        {label}
        <Icon className="size-4 shrink-0 text-zinc-400" aria-hidden />
      </dt>
      <dd className="mt-1.5 text-[26px] leading-8 font-semibold tracking-tight tabular-nums">
        {value}
      </dd>
      <dd className="min-h-4 text-xs leading-4 text-muted">{hint}</dd>
    </div>
  )
}

function Section({ title, link, children }) {
  return (
    <section className="mt-9">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-[15px] font-semibold">{title}</h2>
        {link}
      </div>
      {children}
    </section>
  )
}

export default function Dashboard() {
  usePageTitle('Dashboard')
  const { user } = useAuth()
  const { data, isPending, isError, error, refetch } = useQuery({
    queryKey: ['dashboard'],
    queryFn: dashboardApi.get,
  })
  const dashboard = data?.data
  const firstName = user?.name.split(' ')[0]

  return (
    <>
      <PageHeader title={`Hi ${firstName}`} description={summary(dashboard?.stats)} />

      {isError && <ErrorState message={errorMessage(error)} onRetry={refetch} />}

      <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5" aria-busy={isPending}>
        {STATS.map((s) =>
          isPending ? (
            <Skeleton key={s.key} className="h-[106px]" />
          ) : (
            <StatCard
              key={s.key}
              label={s.label}
              hint={s.hint}
              icon={s.icon}
              value={dashboard?.stats[s.key] ?? 0}
            />
          ),
        )}
      </dl>

      {dashboard && dashboard.stats.total_projects === 0 && (
        <div className="mt-10">
          <EmptyState
            title="No projects yet"
            text="Create a project, add your teammates, and start adding tasks."
            action={
              <Link
                to="/projects?new=1"
                className="inline-flex min-h-9 items-center rounded-lg bg-primary px-3 text-[13px] font-medium text-white hover:bg-primary-hover"
              >
                Create a project
              </Link>
            }
          />
        </div>
      )}

      {dashboard && dashboard.recent_projects.length > 0 && (
        <Section
          title="Recent projects"
          link={
            <Link
              to="/projects"
              className="inline-flex items-center gap-1 py-1 text-[13px] font-medium text-muted hover:text-ink"
            >
              All projects
              <ArrowRight className="size-3.5" aria-hidden />
            </Link>
          }
        >
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {dashboard.recent_projects.slice(0, 3).map((p) => (
              <ProjectCard key={p.id} project={p} />
            ))}
          </div>
        </Section>
      )}

      {dashboard && dashboard.recent_tasks.length > 0 && (
        <Section
          title="Recently updated tasks"
          link={
            <Link
              to="/my-tasks"
              className="inline-flex items-center gap-1 py-1 text-[13px] font-medium text-muted hover:text-ink"
            >
              My tasks
              <ArrowRight className="size-3.5" aria-hidden />
            </Link>
          }
        >
          <ul className="divide-y divide-line overflow-hidden rounded-xl border border-line bg-surface shadow-xs">
            {dashboard.recent_tasks.map((t) => (
              <li key={t.id}>
                <Link
                  to={`/tasks/${t.id}`}
                  className="flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-2.5 hover:bg-zinc-50"
                >
                  <StatusIcon status={t.status} />
                  <span className="min-w-0 flex-1 truncate font-medium">{t.title}</span>
                  <span className="flex items-center gap-1.5 text-[13px] text-muted sm:w-44 sm:shrink-0">
                    <span
                      className={`size-2 shrink-0 rounded-[2px] ${projectColor(t.project_id)}`}
                      aria-hidden
                    />
                    <span className="truncate">{t.project_name}</span>
                  </span>
                  <span className="text-[13px] text-muted sm:w-24 sm:shrink-0">
                    {statusOf(t.status).label}
                  </span>
                  <span className="flex sm:w-32 sm:shrink-0 sm:justify-end">
                    <DueDate value={t.due_date} overdue={t.is_overdue} />
                  </span>
                  <span className="grid size-6 shrink-0 place-items-center">
                    <Avatar user={t.assignee} size="size-6" />
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </Section>
      )}
    </>
  )
}
