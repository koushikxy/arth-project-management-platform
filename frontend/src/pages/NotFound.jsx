import { Link } from 'react-router'
import { BackLink, PageHeader } from '../components/ui'
import { usePageTitle } from '../hooks/usePageTitle'

export default function NotFound() {
  usePageTitle('Page not found')
  return (
    <>
      <BackLink to="/">Dashboard</BackLink>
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
