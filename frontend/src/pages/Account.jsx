import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { errorMessage } from '../api/client'
import { authApi } from '../api/endpoints'
import { Pagination } from '../components/Pagination'
import { Avatar, EmptyState, ErrorState, PageHeader, Skeleton } from '../components/ui'
import { useAuth } from '../context/auth'
import { dateTime, longDate } from '../utils/format'
import { usePageTitle } from '../hooks/usePageTitle'

const LABELS = {
  'account.created': 'Account created',
  'login.succeeded': 'Signed in',
  'login.failed': 'Failed sign-in attempt',
  logout: 'Signed out',
  'session.reuse_detected': 'Old session token reused, all sessions on that device were ended',
}

function browserName(agent) {
  if (!agent) return 'Unknown device'
  if (/edg\//i.test(agent)) return 'Edge'
  if (/firefox\//i.test(agent)) return 'Firefox'
  if (/chrome\//i.test(agent)) return 'Chrome'
  if (/safari\//i.test(agent)) return 'Safari'
  return agent.split(' ')[0]
}

export default function Account() {
  usePageTitle('Account')
  const { user } = useAuth()
  const [page, setPage] = useState(1)
  const query = useQuery({
    queryKey: ['audit', page],
    queryFn: () => authApi.activity({ page, limit: 10 }),
    placeholderData: keepPreviousData,
  })
  const events = query.data?.data ?? []

  return (
    <div className="max-w-3xl">
      <PageHeader title="Account" />
      <section className="flex items-center gap-4 rounded-xl border border-line bg-surface p-5 shadow-xs">
        <Avatar user={user} size="size-12" />
        <div className="min-w-0">
          <p className="truncate text-lg font-semibold">{user?.name}</p>
          <p className="truncate text-muted">{user?.email}</p>
          <p className="text-sm text-muted">Member since {longDate(user?.created_at)}</p>
        </div>
      </section>

      <section className="mt-8">
        <h2 className="text-[15px] font-semibold">Security activity</h2>
        <p className="mb-3 text-sm text-muted">
          Sign-ins and sign-outs on your account. If you see something you don’t recognise, change
          devices and sign in again.
        </p>
        {query.isPending && <Skeleton className="h-48" />}
        {query.isError && (
          <ErrorState message={errorMessage(query.error)} onRetry={() => query.refetch()} />
        )}
        {query.isSuccess && events.length === 0 && <EmptyState title="Nothing recorded yet" />}
        {events.length > 0 && (
          <ul className="divide-y divide-line overflow-hidden rounded-xl border border-line bg-surface shadow-xs">
            {events.map((e) => (
              <li key={e.id} className="flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-3">
                <span
                  className={`min-w-0 flex-1 basis-56 text-sm font-medium ${
                    e.event === 'login.failed' || e.event === 'session.reuse_detected'
                      ? 'text-danger'
                      : ''
                  }`}
                >
                  {LABELS[e.event] ?? e.event}
                </span>
                <span className="text-sm text-muted">
                  {browserName(e.user_agent)}
                  {e.ip && <span className="font-mono"> · {e.ip}</span>}
                </span>
                <time dateTime={e.created_at} className="text-sm text-muted">
                  {dateTime(e.created_at)}
                </time>
              </li>
            ))}
          </ul>
        )}
        <Pagination meta={query.data?.meta} onPage={setPage} />
      </section>
    </div>
  )
}
