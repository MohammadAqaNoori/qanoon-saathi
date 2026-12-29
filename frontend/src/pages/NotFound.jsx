import { Link } from 'react-router-dom'

export default function NotFound() {
  return (
    <main className="grid min-h-screen place-items-center px-4 py-16 text-center">
      <div>
        <img src="/images/404-error.jpg" alt="Confused scales of justice among scattered papers" className="mx-auto mb-5 w-[min(420px,90%)] rounded-3xl" />
        <h1 className="!text-[2.2rem]">This page could not be found</h1>
        <p className="mb-6 mt-2 text-muted">The link may be old or mistyped. Go back home or ask the assistant.</p>
        <Link to="/" className="inline-flex h-11 items-center rounded-full bg-gold px-6 font-semibold text-brand-deep hover:bg-gold-hover">Back to home</Link>
      </div>
    </main>
  )
}
