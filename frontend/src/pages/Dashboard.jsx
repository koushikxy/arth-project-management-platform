import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router'
import { errorMessage } from '../api/client'
import { dashboardApi } from '../api/endpoints'
import { DueDate, StatusBadge } from '../components/Badges'
import { ProjectCard } from '../components/ProjectCard'
import { Avatar, EmptyState, ErrorState, PageHeader, Skeleton } from '../components/ui'
import { useAuth } from '../context/auth'

const STATS = [
  { key: 'total_projects', label: 'Total projects' },
  { key: 'active_projects', label: 'Active projects', hint: 'with open tasks' },
  { key: 'total_tasks', label: 'Total tasks' },
  { key: 'completed_tasks', label: 'Completed tasks' },
  { key: 'pending_tasks', label: 'Pending tasks', hint: 'todo or in progress' },
]

const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`

function summary(stats) {
  if (!stats?.my_open_tasks) return 'Here is where your projects stand.'
  const overdue = stats.overdue_tasks ? `, ${plural(stats.overdue_tasks, 'task')} overdue` : ''
  return `You have ${plural(stats.my_open_tasks, 'open task')} assigned to you${overdue}.`
}

function StatCard({ label, hint, value }) {
  return (
    <div className="rounded-lg border border-line bg-surface px-4 py-3.5">
      <dt className="text-sm text-muted">{label}</dt>
      <dd className="mt-1 font-mono text-2xl font-medium tabular-nums">{value}</dd>
      {hint && <dd className="text-xs text-muted">{hint}</dd>}
    </div>
  )
}

function Section({ title, link, children }) {
  return (
    <section className="mt-10">
      <div className="mb-3 flex items-baseline justify-between">
        <h2 className="font-semibold">{title}</h2>
        {link}
      </div>
      {children}
    </section>
  )
}

export default function Dashboard() {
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
            <Skeleton key={s.key} className="h-[92px]" />
          ) : (
            <StatCard
              key={s.key}
              label={s.label}
              hint={s.hint}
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
                className="inline-flex rounded-md bg-accent px-4 py-2 text-sm font-medium text-white hover:bg-accent-hover"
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
            <Link to="/projects" className="inline-block py-1 text-sm text-accent hover:underline">
              All projects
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
            <Link to="/my-tasks" className="inline-block py-1 text-sm text-accent hover:underline">
              My tasks
            </Link>
          }
        >
          <ul className="divide-y divide-line rounded-lg border border-line bg-surface">
            {dashboard.recent_tasks.map((t) => (
              <li key={t.id}>
                <Link
                  to={`/tasks/${t.id}`}
                  className="flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-3 hover:bg-subtle"
                >
                  <span className="min-w-0 flex-1 truncate font-medium">{t.title}</span>
                  <span className="text-sm text-muted">{t.project_name}</span>
                  <StatusBadge status={t.status} />
                  <DueDate value={t.due_date} overdue={t.is_overdue} />
                  <Avatar user={t.assignee} />
                </Link>
              </li>
            ))}
          </ul>
        </Section>
      )}
    </>
  )
}
