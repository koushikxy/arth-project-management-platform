import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Plus, Search } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router'
import { toast } from 'sonner'
import { errorMessage } from '../api/client'
import { projectsApi } from '../api/endpoints'
import { Modal } from '../components/Modal'
import { Pagination } from '../components/Pagination'
import { ProjectCard } from '../components/ProjectCard'
import { ProjectForm } from '../components/ProjectForm'
import { Button, EmptyState, ErrorState, PageHeader, Skeleton } from '../components/ui'
import { useDebounce } from '../hooks/useDebounce'
import { usePageTitle } from '../hooks/usePageTitle'

const PAGE_SIZE = 12

export default function Projects() {
  usePageTitle('Projects')
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [params, setParams] = useSearchParams()
  const [search, setSearch] = useState(params.get('search') ?? '')
  const debounced = useDebounce(search.trim())
  const page = Number(params.get('page')) || 1
  const creating = params.get('new') === '1'

  const query = useQuery({
    queryKey: ['projects', { search: debounced, page }],
    queryFn: () => projectsApi.list({ search: debounced || undefined, page, limit: PAGE_SIZE }),
    placeholderData: keepPreviousData,
  })

  const create = useMutation({
    mutationFn: projectsApi.create,
    onSuccess: async ({ data }) => {
      toast.success('Project created')
      await queryClient.invalidateQueries({ queryKey: ['projects'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      navigate(`/projects/${data.id}`)
    },
  })

  const update = (changes) => {
    const next = new URLSearchParams(params)
    Object.entries(changes).forEach(([k, v]) => (v ? next.set(k, v) : next.delete(k)))
    setParams(next, { replace: true })
  }

  const onSearch = (value) => {
    setSearch(value)
    update({ search: value.trim(), page: null })
  }

  const projects = query.data?.data ?? []
  const meta = query.data?.meta
  const lastPage = meta && meta.total > 0 && meta.page > meta.total_pages ? meta.total_pages : null

  useEffect(() => {
    if (lastPage)
      setParams((p) => ({ ...Object.fromEntries(p), page: String(lastPage) }), { replace: true })
  }, [lastPage, setParams])

  return (
    <>
      <PageHeader
        title="Projects"
        description="Projects you own or were added to."
        actions={
          <Button onClick={() => update({ new: '1' })}>
            <Plus className="size-4" aria-hidden />
            New project
          </Button>
        }
      />

      <div className="relative mb-5 max-w-sm">
        <Search
          className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-zinc-400"
          aria-hidden
        />
        <label htmlFor="project-search" className="sr-only">
          Search projects
        </label>
        <input
          id="project-search"
          type="search"
          value={search}
          onChange={(e) => onSearch(e.target.value)}
          placeholder="Search by name or description"
          className="h-9 w-full rounded-lg border border-line bg-surface pr-3 pl-9 text-[15px] shadow-xs focus:border-accent sm:text-[13px]"
        />
      </div>

      {query.isError && (
        <ErrorState message={errorMessage(query.error)} onRetry={() => query.refetch()} />
      )}

      {query.isPending ? (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }, (_, i) => (
            <Skeleton key={i} className="h-[178px]" />
          ))}
        </div>
      ) : projects.length === 0 && !query.isError ? (
        debounced ? (
          <EmptyState title="No matching projects" text={`Nothing matches “${debounced}”.`} />
        ) : (
          <EmptyState
            title="No projects yet"
            text="Create your first project, then add teammates by email."
            action={<Button onClick={() => update({ new: '1' })}>New project</Button>}
          />
        )
      ) : (
        <div
          className={`grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3 ${query.isFetching ? 'opacity-70' : ''}`}
        >
          {projects.map((p) => (
            <ProjectCard key={p.id} project={p} />
          ))}
        </div>
      )}

      <Pagination meta={query.data?.meta} onPage={(p) => update({ page: p > 1 ? p : null })} />

      <Modal open={creating} onClose={() => update({ new: null })} title="New project">
        <ProjectForm
          submitLabel="Create project"
          onSubmit={(values) => create.mutateAsync(values)}
          onCancel={() => update({ new: null })}
        />
      </Modal>
    </>
  )
}
