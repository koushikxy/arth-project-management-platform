import { Link } from 'react-router'
import { longDate, projectColor } from '../utils/format'
import { Avatar } from './ui'

export function ProjectCard({ project }) {
  const done = project.task_count - project.open_task_count
  const progress = project.task_count ? Math.round((done / project.task_count) * 100) : 0
  return (
    <Link
      to={`/projects/${project.id}`}
      className="flex min-w-0 flex-col rounded-xl border border-line bg-surface p-4 shadow-xs transition-[border-color,box-shadow] hover:border-line-strong hover:shadow-sm"
    >
      <div className="flex items-center gap-2.5">
        <span className={`size-3 shrink-0 rounded-[4px] ${projectColor(project.id)}`} aria-hidden />
        <h3 className="truncate font-semibold">{project.name}</h3>
      </div>
      <p className="mt-1.5 line-clamp-2 min-h-12 text-[13px] text-muted [overflow-wrap:anywhere]">
        {project.description || 'No description'}
      </p>
      <div className="mt-4 flex items-center gap-3">
        <div
          className="h-1.5 flex-1 overflow-hidden rounded-full bg-zinc-200"
          role="progressbar"
          aria-label="Tasks completed"
          aria-valuenow={progress}
          aria-valuemin={0}
          aria-valuemax={100}
        >
          <div className="h-full rounded-full bg-done" style={{ width: `${progress}%` }} />
        </div>
        <span className="text-xs text-muted">
          <span className="font-mono">
            {done}/{project.task_count}
          </span>{' '}
          done
        </span>
      </div>
      <dl className="mt-4 flex items-center gap-x-3 gap-y-1 border-t border-line pt-3 text-xs text-muted">
        <div className="flex min-w-0 items-center gap-1.5">
          <dt className="sr-only">Owner</dt>
          <dd className="flex min-w-0 items-center gap-1.5">
            <Avatar user={project.owner} size="size-5" />
            <span className="truncate">{project.owner.name}</span>
          </dd>
        </div>
        <div>
          <dt className="sr-only">Members</dt>
          <dd>
            <span className="font-mono">{project.member_count}</span>{' '}
            {project.member_count === 1 ? 'member' : 'members'}
          </dd>
        </div>
        <div className="ml-auto whitespace-nowrap">
          <dt className="sr-only">Created</dt>
          <dd>{longDate(project.created_at)}</dd>
        </div>
      </dl>
    </Link>
  )
}
