import { useInfiniteQuery } from '@tanstack/react-query'
import { Link } from 'react-router'
import { errorMessage } from '../api/client'
import { projectsApi } from '../api/endpoints'
import { statusOf, timeAgo } from '../utils/format'
import { Avatar, Button, EmptyState, ErrorState, Skeleton } from './ui'

function describe({ action, details }) {
  switch (action) {
    case 'project.created':
      return `created the project`
    case 'project.updated':
      return `updated the project details`
    case 'member.added':
      return `added ${details.name}`
    case 'member.removed':
      return `removed ${details.name}`
    case 'task.created':
      return `created “${details.title}”`
    case 'task.deleted':
      return `deleted “${details.title}”`
    case 'task.status_changed':
      return `moved “${details.title}” from ${statusOf(details.old).label} to ${statusOf(details.new).label}`
    case 'task.assigned':
      return details.assignee
        ? `assigned “${details.title}” to ${details.assignee}`
        : `unassigned “${details.title}”`
    case 'attachment.added':
      return `attached ${details.file} to “${details.title}”`
    case 'attachment.removed':
      return `removed ${details.file} from “${details.title}”`
    default:
      return `updated “${details.title}”`
  }
}

export function ActivityList({ projectId }) {
  const query = useInfiniteQuery({
    queryKey: ['activity', projectId],
    queryFn: ({ pageParam }) => projectsApi.activity(projectId, { page: pageParam, limit: 20 }),
    initialPageParam: 1,
    getNextPageParam: (last) =>
      last.meta.page < last.meta.total_pages ? last.meta.page + 1 : undefined,
  })

  if (query.isPending) return <Skeleton className="h-64 max-w-2xl" />
  if (query.isError) {
    return <ErrorState message={errorMessage(query.error)} onRetry={() => query.refetch()} />
  }
  const items = query.data.pages.flatMap((p) => p.data)
  if (items.length === 0) return <EmptyState title="No activity yet" />

  return (
    <div className="max-w-2xl">
      <ol className="relative space-y-5 before:absolute before:top-3 before:bottom-3 before:left-3.5 before:w-px before:bg-line">
        {items.map((item) => (
          <li key={item.id} className="relative flex gap-3">
            <span className="rounded-full ring-4 ring-bg">
              <Avatar user={item.actor ?? { name: '?' }} />
            </span>
            <p className="min-w-0 flex-1 pt-0.5 text-[13.5px] [overflow-wrap:anywhere]">
              <span className="font-medium">{item.actor?.name ?? 'Someone'}</span>{' '}
              {item.task_id ? (
                <Link to={`/tasks/${item.task_id}`} className="hover:underline">
                  {describe(item)}
                </Link>
              ) : (
                describe(item)
              )}
              <time dateTime={item.created_at} className="block text-xs text-muted">
                {timeAgo(item.created_at)}
              </time>
            </p>
          </li>
        ))}
      </ol>
      {query.hasNextPage && (
        <Button
          variant="secondary"
          className="mt-6"
          loading={query.isFetchingNextPage}
          onClick={() => query.fetchNextPage()}
        >
          Show older activity
        </Button>
      )}
    </div>
  )
}
