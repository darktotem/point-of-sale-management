import { useState, type FormEvent } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { Input } from '@/components/ui/Input'
import { Spinner } from '@/components/ui/Spinner'
import { errorMessage } from '@/lib/errors'
import { homePathFor } from '@/lib/navigation'
import { useAuth } from './useAuth'

export function LoginPage() {
  const { user, status, login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  // Send people back to the page they were trying to open, if any.
  const from = (location.state as { from?: { pathname?: string } } | null)?.from?.pathname

  if (status === 'loading') return <Spinner label="Checking your session…" fullPage />
  if (user) return <Navigate to={from ?? homePathFor(user.role)} replace />

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      const loggedIn = await login(email, password)
      void navigate(from ?? homePathFor(loggedIn.role), { replace: true })
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="login">
      <div className="login-card">
        <Card>
          <form className="form" onSubmit={handleSubmit}>
            <h1>Sign in</h1>
            <Input label="Email" type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} />
            <Input
              label="Password"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
            {error && <Alert>{error}</Alert>}
            <Button type="submit" className="btn-block" loading={submitting}>
              Sign in
            </Button>
          </form>
        </Card>
      </div>
    </main>
  )
}
