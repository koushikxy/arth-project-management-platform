export default function AuthLayout({ title, subtitle, children, footer }) {
  return (
    <div className="grid min-h-dvh lg:grid-cols-[1fr_minmax(0,560px)]">
      <section className="hidden flex-col justify-between bg-stone-900 p-10 text-stone-100 lg:flex">
        <div className="flex items-center gap-2 font-semibold tracking-tight">
          <img src="/favicon.svg" alt="" className="size-6" />
          Taskboard
        </div>
        <div className="max-w-md">
          <p className="text-3xl leading-tight font-semibold text-balance">
            Plan the work, share it with your team, and see what is still open.
          </p>
          <ul className="mt-8 space-y-3 text-stone-300">
            <li>Projects with the people who need them, nobody else.</li>
            <li>A board for every project, from Todo to Completed.</li>
            <li>Clear rules for who can change and delete what.</li>
          </ul>
        </div>
        <p className="font-mono text-xs text-stone-400">FastAPI · React · PostgreSQL</p>
      </section>

      <main className="flex items-center justify-center px-5 py-10 sm:px-10">
        <div className="w-full max-w-sm">
          <div className="mb-8 flex items-center gap-2 font-semibold tracking-tight lg:hidden">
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
