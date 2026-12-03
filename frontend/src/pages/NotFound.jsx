import { Link } from 'react-router'
import { PageHeader } from '../components/ui'

export default function NotFound() {
  return (
    <>
      <PageHeader
        title="Page not found"
        description="The link may be old, or the page was moved."
      />
      <Link to="/" className="inline-block py-1 text-sm text-accent hover:underline">
        Go to the dashboard
      </Link>
    </>
  )
}
