import { PRIORITIES, STATUSES } from '../utils/format'

const SORTS = [
  { value: '-created_at', label: 'Newest first' },
  { value: 'created_at', label: 'Oldest first' },
  { value: 'due_date', label: 'Due date' },
  { value: '-priority', label: 'Priority' },
  { value: '-updated_at', label: 'Recently updated' },
]

const control = 'rounded-md border border-line-strong bg-surface px-3 py-2 text-sm'

function Select({ label, value, onChange, options, allLabel }) {
  return (
    <label className="flex flex-col gap-1 text-xs font-medium text-muted">
      {label}
      <select value={value ?? ''} onChange={(e) => onChange(e.target.value)} className={control}>
        {allLabel && <option value="">{allLabel}</option>}
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
    </label>
  )
}

export function TaskFilters({ list }) {
  const { filters, search, setSearch, setFilter, clear, active } = list
  return (
    <div className="mb-4 flex flex-wrap items-end gap-3">
      <label className="flex min-w-48 flex-1 flex-col gap-1 text-xs font-medium text-muted sm:max-w-xs">
        Search
        <input
          type="search"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Title or description"
          className={`${control} text-[15px] text-ink`}
        />
      </label>
      <Select
        label="Status"
        value={filters.status}
        onChange={(v) => setFilter('status', v)}
        options={STATUSES}
        allLabel="Any status"
      />
      <Select
        label="Priority"
        value={filters.priority}
        onChange={(v) => setFilter('priority', v)}
        options={PRIORITIES}
        allLabel="Any priority"
      />
      <Select
        label="Sort"
        value={filters.sort}
        onChange={(v) => setFilter('sort', v === '-created_at' ? '' : v)}
        options={SORTS}
      />
      {active && (
        <button
          type="button"
          onClick={clear}
          className="rounded-md px-2 py-2 text-sm text-accent hover:underline"
        >
          Clear filters
        </button>
      )}
    </div>
  )
}
