import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useEffect } from 'react'
import { Link } from 'react-router'
import { errorMessage } from '../api/client'
import { tasksApi } from '../api/endpoints'
import { useTaskListParams } from '../hooks/useTaskListParams'
import { projectColor } from '../utils/format'
import { DueDate, PriorityTag, StatusIcon } from './Badges'
import { Pagination } from './Pagination'
import { StatusSelect } from './StatusSelect'
import { TaskFilters } from './TaskFilters'
import { Avatar, EmptyState, ErrorState, Skeleton } from './ui'

const PAGE_SIZE = 10

export function TaskList({ scope, showProject = false, emptyText, emptyAction }) {
  const list = useTaskListParams()
  const params = { ...scope, ...list.filters, limit: PAGE_SIZE }
  const query = useQuery({
    queryKey: ['tasks', params],
    queryFn: () => tasksApi.list(params),
    placeholderData: keepPreviousData,
  })
  const tasks = query.data?.data ?? []
  const meta = query.data?.meta

  useEffect(() => {
    if (meta && meta.total > 0 && meta.page > meta.total_pages) list.setPage(meta.total_pages)
  }, [meta, list])

  return (
    <>
      <TaskFilters list={list} />
      {query.isError && (
        <ErrorState message={errorMessage(query.error)} onRetry={() => query.refetch()} />
      )}
      {query.isPending ? (
        <div className="space-y-2">
          {Array.from({ length: 5 }, (_, i) => (
            <Skeleton key={i} className="h-14" />
          ))}
        </div>
      ) : tasks.length === 0 && !query.isError ? (
        list.active ? (
          <EmptyState
            title="No tasks match these filters"
            text="Try a different search or clear the filters."
            action={
              <button
                type="button"
                onClick={list.clear}
                className="py-1 text-sm text-accent hover:underline"
              >
                Clear filters
              </button>
            }
          />
        ) : (
          <EmptyState title="No tasks yet" text={emptyText} action={emptyAction} />
        )
      ) : (
        <ul
          className={`divide-y divide-line overflow-hidden rounded-xl border border-line bg-surface shadow-xs ${query.isFetching ? 'opacity-70' : ''}`}
        >
          {tasks.map((t) => (
            <li
              key={t.id}
              className="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-2.5 hover:bg-zinc-50"
            >
              <div className="flex min-w-0 flex-1 basis-64 items-start gap-2.5">
                <StatusIcon status={t.status} className="mt-1 size-3.5" />
                <div className="min-w-0">
                  <Link
                    to={`/tasks/${t.id}`}
                    className="inline-block font-medium [overflow-wrap:anywhere] hover:underline"
                  >
                    {t.title}
                  </Link>
                  <div className="mt-1 flex flex-wrap items-center gap-1.5 text-xs text-muted">
                    <span className="font-mono">#{t.id}</span>
                    {showProject && (
                      <span className="inline-flex h-5 items-center gap-1.5 rounded-md border border-line px-1.5">
                        <span
                          className={`size-2 rounded-[2px] ${projectColor(t.project_id)}`}
                          aria-hidden
                        />
                        {t.project_name}
                      </span>
                    )}
                    <PriorityTag priority={t.priority} />
                    <DueDate value={t.due_date} overdue={t.is_overdue} />
                  </div>
                </div>
              </div>
              <StatusSelect task={t} />
              <span className="flex w-36 items-center gap-2 text-[13px] text-muted">
                {t.assignee ? (
                  <>
                    <Avatar user={t.assignee} size="size-6" />
                    <span className="truncate text-ink">{t.assignee.name}</span>
                  </>
                ) : (
                  'Unassigned'
                )}
              </span>
            </li>
          ))}
        </ul>
      )}
      <Pagination meta={query.data?.meta} onPage={list.setPage} />
    </>
  )
}
