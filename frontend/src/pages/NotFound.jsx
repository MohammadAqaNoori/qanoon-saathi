import { Link } from 'react-router-dom'
import { Button } from '../components/ui'

export default function NotFound() {
  return (
    <main className="grid min-h-screen place-items-center px-4 text-center">
      <div>
        <p className="font-serif text-6xl font-semibold text-brand">404</p>
        <h1 className="mt-3 !text-2xl">We can’t find that page</h1>
        <p className="mt-2 text-muted">The link may be old, or the page may have moved.</p>
        <Button as={Link} to="/" className="mt-6">Go to the home page</Button>
      </div>
    </main>
  )
}
