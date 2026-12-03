import { Navigate, Outlet, useLocation } from 'react-router'
import { useAuth } from '../context/auth'
import { Button, Spinner } from './ui'

function FullPageLoader() {
  return (
    <div className="grid min-h-dvh place-items-center">
      <Spinner label="Loading your workspace" />
    </div>
  )
}

function Offline({ onRetry }) {
  return (
    <div className="grid min-h-dvh place-items-center p-6 text-center">
      <div>
        <h1 className="text-xl font-semibold">Can’t reach the server</h1>
        <p className="mt-2 text-muted">Check your connection, then try again.</p>
        <Button className="mt-5" onClick={onRetry}>
          Try again
        </Button>
      </div>
    </div>
  )
}

export function RequireAuth() {
  const { status, restore } = useAuth()
  const location = useLocation()
  if (status === 'loading') return <FullPageLoader />
  if (status === 'offline') return <Offline onRetry={restore} />
  if (status === 'anonymous') return <Navigate to="/login" replace state={{ from: location }} />
  return <Outlet />
}

export function GuestOnly() {
  const { status, restore } = useAuth()
  if (status === 'loading') return <FullPageLoader />
  if (status === 'offline') return <Offline onRetry={restore} />
  if (status === 'authenticated') return <Navigate to="/" replace />
  return <Outlet />
}
