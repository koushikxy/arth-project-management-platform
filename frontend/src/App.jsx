import { lazy, Suspense } from 'react'
import { Route, Routes } from 'react-router'
import { GuestOnly, RequireAuth } from './components/RouteGuards'
import { Spinner } from './components/ui'
import AppLayout from './layouts/AppLayout'

const Account = lazy(() => import('./pages/Account'))
const Dashboard = lazy(() => import('./pages/Dashboard'))
const Login = lazy(() => import('./pages/Login'))
const MyTasks = lazy(() => import('./pages/MyTasks'))
const NotFound = lazy(() => import('./pages/NotFound'))
const ProjectDetail = lazy(() => import('./pages/ProjectDetail'))
const Projects = lazy(() => import('./pages/Projects'))
const Register = lazy(() => import('./pages/Register'))
const TaskDetail = lazy(() => import('./pages/TaskDetail'))

function PageLoader() {
  return (
    <div className="grid min-h-60 place-items-center">
      <Spinner label="Loading" />
    </div>
  )
}

export default function App() {
  return (
    <Suspense fallback={<PageLoader />}>
      <Routes>
        <Route element={<GuestOnly />}>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
        </Route>
        <Route element={<RequireAuth />}>
          <Route element={<AppLayout />}>
            <Route index element={<Dashboard />} />
            <Route path="projects" element={<Projects />} />
            <Route path="projects/:projectId" element={<ProjectDetail />} />
            <Route path="tasks/:taskId" element={<TaskDetail />} />
            <Route path="my-tasks" element={<MyTasks />} />
            <Route path="account" element={<Account />} />
            <Route path="*" element={<NotFound />} />
          </Route>
        </Route>
      </Routes>
    </Suspense>
  )
}
