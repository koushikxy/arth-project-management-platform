import { Suspense, useState } from 'react'
import { Link, NavLink, Outlet } from 'react-router'
import { Avatar, Spinner } from '../components/ui'
import { useAuth } from '../context/auth'

const links = [
  { to: '/', label: 'Dashboard', end: true },
  { to: '/projects', label: 'Projects' },
  { to: '/my-tasks', label: 'My tasks' },
  { to: '/account', label: 'Account' },
]

function Logo() {
  return (
    <Link to="/" className="flex items-center gap-2 font-semibold tracking-tight">
      <img src="/favicon.svg" alt="" className="size-6" />
      Taskboard
    </Link>
  )
}

function Nav({ onNavigate }) {
  return (
    <nav aria-label="Main" className="flex flex-col gap-0.5">
      {links.map((link) => (
        <NavLink
          key={link.to}
          to={link.to}
          end={link.end}
          onClick={onNavigate}
          className={({ isActive }) =>
            `rounded-md px-3 py-2 text-sm font-medium ${
              isActive ? 'bg-subtle text-ink' : 'text-muted hover:bg-subtle hover:text-ink'
            }`
          }
        >
          {link.label}
        </NavLink>
      ))}
    </nav>
  )
}

function UserBox() {
  const { user, logout } = useAuth()
  return (
    <div className="flex items-center gap-2.5 border-t border-line pt-4">
      <Avatar user={user} size="size-8" />
      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-medium">{user?.name}</p>
        <p className="truncate text-xs text-muted">{user?.email}</p>
      </div>
      <button
        type="button"
        onClick={logout}
        className="rounded-md px-2 py-1.5 text-sm text-muted hover:bg-subtle hover:text-ink"
      >
        Log out
      </button>
    </div>
  )
}

export default function AppLayout() {
  const [menuOpen, setMenuOpen] = useState(false)
  return (
    <div className="min-h-dvh md:grid md:grid-cols-[232px_minmax(0,1fr)]">
      <a
        href="#main"
        className="sr-only z-50 rounded bg-surface px-3 py-2 focus:not-sr-only focus:fixed focus:top-2 focus:left-2"
      >
        Skip to content
      </a>

      <aside className="sticky top-0 hidden h-dvh flex-col gap-6 border-r border-line bg-surface p-4 md:flex">
        <Logo />
        <Nav />
        <div className="mt-auto">
          <UserBox />
        </div>
      </aside>

      <header className="sticky top-0 z-30 flex items-center justify-between border-b border-line bg-surface px-4 py-3 md:hidden">
        <Logo />
        <button
          type="button"
          onClick={() => setMenuOpen((v) => !v)}
          aria-expanded={menuOpen}
          aria-controls="mobile-menu"
          className="rounded-md border border-line-strong px-3 py-1.5 text-sm font-medium"
        >
          {menuOpen ? 'Close' : 'Menu'}
        </button>
      </header>
      {menuOpen && (
        <div
          id="mobile-menu"
          className="fixed inset-x-0 top-[57px] z-20 flex flex-col gap-4 border-b border-line bg-surface p-4 shadow-lg md:hidden"
        >
          <Nav onNavigate={() => setMenuOpen(false)} />
          <UserBox />
        </div>
      )}

      <main id="main" className="mx-auto w-full max-w-[1200px] px-4 py-6 sm:px-6 md:py-8 lg:px-10">
        <Suspense fallback={<Spinner label="Loading" />}>
          <Outlet />
        </Suspense>
      </main>
    </div>
  )
}
