import { useState } from 'react'
import { useSearchParams } from 'react-router'
import { useDebounce } from './useDebounce'

export function useTaskListParams() {
  const [params, setParams] = useSearchParams()
  const [search, setSearch] = useState(params.get('search') ?? '')
  const debounced = useDebounce(search.trim())

  const update = (changes) => {
    const next = new URLSearchParams(params)
    Object.entries(changes).forEach(([k, v]) => (v ? next.set(k, v) : next.delete(k)))
    setParams(next, { replace: true })
  }

  const filters = {
    search: debounced || undefined,
    status: params.get('status') || undefined,
    priority: params.get('priority') || undefined,
    sort: params.get('sort') || '-created_at',
    page: Number(params.get('page')) || 1,
  }

  return {
    filters,
    search,
    setSearch: (value) => {
      setSearch(value)
      update({ search: value.trim(), page: null })
    },
    setFilter: (key, value) => update({ [key]: value, page: null }),
    setPage: (page) => update({ page: page > 1 ? page : null }),
    clear: () => {
      setSearch('')
      update({ search: null, status: null, priority: null, sort: null, page: null })
    },
    active: Boolean(debounced || filters.status || filters.priority),
  }
}
