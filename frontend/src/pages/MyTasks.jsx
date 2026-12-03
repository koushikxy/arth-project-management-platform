import { Link } from 'react-router'
import { TaskList } from '../components/TaskList'
import { PageHeader } from '../components/ui'

export default function MyTasks() {
  return (
    <>
      <PageHeader title="My tasks" description="Tasks assigned to you across all your projects." />
      <TaskList
        scope={{ assignee: 'me' }}
        showProject
        emptyText="Nothing is assigned to you right now."
        emptyAction={
          <Link to="/projects" className="inline-block py-1 text-sm text-accent hover:underline">
            Go to projects
          </Link>
        }
      />
    </>
  )
}
