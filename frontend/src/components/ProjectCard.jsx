import { Link } from 'react-router'
import { longDate } from '../utils/format'

export function ProjectCard({ project }) {
  const done = project.task_count - project.open_task_count
  const progress = project.task_count ? Math.round((done / project.task_count) * 100) : 0
  return (
    <Link
      to={`/projects/${project.id}`}
      className="flex min-w-0 flex-col rounded-lg border border-line bg-surface p-4 hover:border-line-strong"
    >
      <h3 className="truncate font-semibold">{project.name}</h3>
      <p className="mt-1 line-clamp-2 min-h-12 text-sm text-muted [overflow-wrap:anywhere]">
        {project.description || 'No description'}
      </p>
      <div
        className="mt-4 h-1.5 overflow-hidden rounded-full bg-subtle"
        role="progressbar"
        aria-label="Tasks completed"
        aria-valuenow={progress}
        aria-valuemin={0}
        aria-valuemax={100}
      >
        <div className="h-full bg-done" style={{ width: `${progress}%` }} />
      </div>
      <dl className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted">
        <div>
          <dt className="sr-only">Tasks</dt>
          <dd>
            <span className="font-mono">
              {done}/{project.task_count}
            </span>{' '}
            done
          </dd>
        </div>
        <div>
          <dt className="sr-only">Members</dt>
          <dd>
            <span className="font-mono">{project.member_count}</span>{' '}
            {project.member_count === 1 ? 'member' : 'members'}
          </dd>
        </div>
        <div className="truncate">
          <dt className="sr-only">Owner</dt>
          <dd>Owner {project.owner.name}</dd>
        </div>
        <div>
          <dt className="sr-only">Created</dt>
          <dd>{longDate(project.created_at)}</dd>
        </div>
      </dl>
    </Link>
  )
}
