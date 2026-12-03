import { useQuery } from '@tanstack/react-query'
import { CircleCheck, FolderKanban, LayoutGrid, LogOut, Menu, UserRound, X } from 'lucide-react'
import { Suspense, useState } from 'react'
import { Link, NavLink, Outlet } from 'react-router'
import { projectsApi } from '../api/endpoints'
import { Avatar, Spinner } from '../components/ui'
import { useAuth } from '../context/auth'
import { projectColor } from '../utils/format'

const links = [
  { to: '/', label: 'Dashboard', icon: LayoutGrid, end: true },
  { to: '/my-tasks', label: 'My tasks', icon: CircleCheck },
  { to: '/projects', label: 'Projects', icon: FolderKanban },
  { to: '/account', label: 'Account', icon: UserRound },
]

const navClass = ({ isActive }) =>
  `flex items-center gap-2.5 rounded-lg px-2.5 py-1.5 text-[13.5px] font-medium ${
    isActive ? 'bg-zinc-200/60 text-ink' : 'text-zinc-600 hover:bg-zinc-200/40 hover:text-ink'
  }`

function Logo() {
  return (
    <Link
      to="/"
      className="flex items-center gap-2.5 px-1.5 text-[15px] font-semibold tracking-tight"
    >
      <img src="/favicon.svg" alt="" className="size-6" />
      Taskboard
    </Link>
  )
}

function Nav({ onNavigate }) {
  return (
    <nav aria-label="Main" className="flex flex-col gap-0.5">
      {links.map(({ to, label, icon: Icon, end }) => (
        <NavLink key={to} to={to} end={end} onClick={onNavigate} className={navClass}>
          <Icon className="size-4 shrink-0" aria-hidden />
          {label}
        </NavLink>
      ))}
    </nav>
  )
}

function ProjectLinks({ onNavigate }) {
  const { data } = useQuery({
    queryKey: ['projects', { sidebar: true }],
    queryFn: () => projectsApi.list({ limit: 6 }),
  })
  const projects = data?.data ?? []
  if (projects.length === 0) return null
  return (
    <nav aria-labelledby="sidebar-projects" className="flex flex-col gap-0.5">
      <h2 id="sidebar-projects" className="px-2.5 pb-1.5 text-xs font-medium text-muted">
        Your projects
      </h2>
      {projects.map((p) => (
        <NavLink key={p.id} to={`/projects/${p.id}`} onClick={onNavigate} className={navClass}>
          <span className={`size-2.5 shrink-0 rounded-[3px] ${projectColor(p.id)}`} aria-hidden />
          <span className="truncate">{p.name}</span>
        </NavLink>
      ))}
    </nav>
  )
}

function UserBox() {
  const { user, logout } = useAuth()
  return (
    <div className="flex items-center gap-2.5 border-t border-line px-1 pt-3">
      <Avatar user={user} size="size-8" />
      <div className="min-w-0 flex-1">
        <p className="truncate text-[13px] font-medium">{user?.name}</p>
        <p className="truncate text-xs text-muted">{user?.email}</p>
      </div>
      <button
        type="button"
        onClick={logout}
        aria-label="Log out"
        title="Log out"
        className="grid size-8 place-items-center rounded-lg text-muted hover:bg-zinc-200/60 hover:text-ink"
      >
        <LogOut className="size-4" aria-hidden />
      </button>
    </div>
  )
}

export default function AppLayout() {
  const [menuOpen, setMenuOpen] = useState(false)
  const close = () => setMenuOpen(false)
  return (
    <div className="min-h-dvh md:grid md:grid-cols-[244px_minmax(0,1fr)]">
      <a
        href="#main"
        className="sr-only z-50 rounded bg-surface px-3 py-2 focus:not-sr-only focus:fixed focus:top-2 focus:left-2"
      >
        Skip to content
      </a>

      <aside className="sticky top-0 hidden h-dvh flex-col gap-5 overflow-y-auto border-r border-line bg-bg px-3 py-4 md:flex">
        <Logo />
        <Nav />
        <ProjectLinks />
        <div className="mt-auto">
          <UserBox />
        </div>
      </aside>

      <header className="sticky top-0 z-30 flex items-center justify-between border-b border-line bg-surface/95 px-4 py-2.5 backdrop-blur md:hidden">
        <Logo />
        <button
          type="button"
          onClick={() => setMenuOpen((v) => !v)}
          aria-expanded={menuOpen}
          aria-controls="mobile-menu"
          aria-label={menuOpen ? 'Close menu' : 'Open menu'}
          className="grid size-10 place-items-center rounded-lg border border-line bg-surface"
        >
          {menuOpen ? (
            <X className="size-5" aria-hidden />
          ) : (
            <Menu className="size-5" aria-hidden />
          )}
        </button>
      </header>
      {menuOpen && (
        <div
          id="mobile-menu"
          className="fixed inset-x-0 top-[61px] z-20 flex max-h-[calc(100dvh-61px)] flex-col gap-5 overflow-y-auto border-b border-line bg-surface p-4 shadow-lg md:hidden"
        >
          <Nav onNavigate={close} />
          <ProjectLinks onNavigate={close} />
          <UserBox />
        </div>
      )}

      <main id="main" className="mx-auto w-full max-w-[1240px] px-4 py-6 sm:px-6 md:py-7 lg:px-9">
        <Suspense fallback={<Spinner label="Loading" />}>
          <Outlet />
        </Suspense>
      </main>
    </div>
  )
}
