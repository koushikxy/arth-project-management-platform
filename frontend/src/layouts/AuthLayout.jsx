import { StatusIcon } from '../components/Badges'

const PREVIEW = [
  { status: 'todo', label: 'Todo', tasks: ['Design pricing table', 'Set up analytics'] },
  { status: 'in_progress', label: 'In progress', tasks: ['Write landing page copy'] },
  { status: 'completed', label: 'Completed', tasks: ['Pick a domain name'] },
]

function BoardPreview() {
  return (
    <div className="grid grid-cols-3 gap-2.5" aria-hidden>
      {PREVIEW.map((col) => (
        <div key={col.status} className="rounded-xl bg-white/5 p-2">
          <p className="mb-2 flex items-center gap-1.5 px-1 text-xs font-medium text-zinc-300">
            <StatusIcon status={col.status} className="size-3" />
            {col.label}
          </p>
          <div className="space-y-1.5">
            {col.tasks.map((t) => (
              <div
                key={t}
                className="rounded-lg border border-white/10 bg-zinc-900 px-2.5 py-2 text-xs text-zinc-200"
              >
                {t}
                <div className="mt-2 h-1 w-10 rounded-full bg-white/10" />
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}

export default function AuthLayout({ title, subtitle, children, footer }) {
  return (
    <div className="grid min-h-dvh lg:grid-cols-[1fr_minmax(0,560px)]">
      <section className="hidden flex-col justify-between bg-zinc-950 p-10 text-zinc-100 lg:flex">
        <div className="flex items-center gap-2.5 font-semibold tracking-tight">
          <img src="/favicon.svg" alt="" className="size-6" />
          Taskboard
        </div>
        <div className="max-w-lg">
          <p className="text-3xl leading-tight font-semibold tracking-tight text-balance">
            Plan the work, share it with your team, and see what is still open.
          </p>
          <p className="mt-4 text-zinc-400">
            Projects only the right people can see, a board for every project, and clear rules for
            who can change what.
          </p>
          <div className="mt-10">
            <BoardPreview />
          </div>
        </div>
        <p className="font-mono text-xs text-zinc-400">FastAPI · React · PostgreSQL</p>
      </section>

      <main className="flex items-center justify-center px-5 py-10 sm:px-10">
        <div className="w-full max-w-sm">
          <div className="mb-8 flex items-center gap-2.5 font-semibold tracking-tight lg:hidden">
            <img src="/favicon.svg" alt="" className="size-6" />
            Taskboard
          </div>
          <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
          <p className="mt-1 text-muted">{subtitle}</p>
          <div className="mt-8">{children}</div>
          <p className="mt-6 text-sm text-muted">{footer}</p>
        </div>
      </main>
    </div>
  )
}
