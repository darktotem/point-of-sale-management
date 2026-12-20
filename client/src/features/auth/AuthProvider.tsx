import { useEffect, useState, type ReactNode } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { setAuthToken, setUnauthorizedHandler } from '@/api/client'
import { authApi } from '@/api/auth.api'
import type { User } from '@/api/types'
import { tokenStorage } from './tokenStorage'
import { AuthContext, type AuthStatus } from './useAuth'

function forgetStoredSession() {
  tokenStorage.clear()
  setAuthToken(null)
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const [user, setUser] = useState<User | null>(null)
  // If a token is saved we must check it with the server before showing anything.
  const [status, setStatus] = useState<AuthStatus>(() => (tokenStorage.get() ? 'loading' : 'anonymous'))

  // Restore the session after a page refresh.
  useEffect(() => {
    const token = tokenStorage.get()
    if (!token) return

    setAuthToken(token)
    let cancelled = false
    authApi
      .me()
      .then((me) => {
        if (cancelled) return
        setUser(me)
        setStatus('authenticated')
      })
      .catch(() => {
        if (cancelled) return
        forgetStoredSession()
        setStatus('anonymous')
      })
    return () => {
      cancelled = true
    }
  }, [])

  // If the server later rejects the token (expired, user deactivated), sign out.
  useEffect(() => {
    setUnauthorizedHandler(() => {
      forgetStoredSession()
      queryClient.clear()
      setUser(null)
      setStatus('anonymous')
    })
    return () => setUnauthorizedHandler(null)
  }, [queryClient])

  async function login(email: string, password: string) {
    const { token, user: loggedIn } = await authApi.login(email, password)
    queryClient.clear() // never show the previous person's cached data
    tokenStorage.set(token)
    setAuthToken(token)
    setUser(loggedIn)
    setStatus('authenticated')
    return loggedIn
  }

  function logout() {
    forgetStoredSession()
    queryClient.clear()
    setUser(null)
    setStatus('anonymous')
  }

  async function refresh() {
    setUser(await authApi.me())
  }

  return <AuthContext value={{ user, status, login, logout, refresh }}>{children}</AuthContext>
}
