import { Navigate, Outlet, useLocation } from 'react-router'
import { useAuth } from '../context/auth'
import { Spinner } from './ui'

function FullPageLoader() {
  return (
    <div className="grid min-h-dvh place-items-center">
      <Spinner label="Loading your workspace" />
    </div>
  )
}

export function RequireAuth() {
  const { status } = useAuth()
  const location = useLocation()
  if (status === 'loading') return <FullPageLoader />
  if (status === 'anonymous') return <Navigate to="/login" replace state={{ from: location }} />
  return <Outlet />
}

export function GuestOnly() {
  const { status } = useAuth()
  if (status === 'loading') return <FullPageLoader />
  if (status === 'authenticated') return <Navigate to="/" replace />
  return <Outlet />
}
