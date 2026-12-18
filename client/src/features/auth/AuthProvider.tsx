import { useEffect, useState, type ReactNode } from 'react'
import { authApi } from '@/api/auth'
import { setAuthToken, setUnauthorizedHandler } from '@/api/client'
import type { User } from '@/api/types'
import { AuthContext } from './useAuth'
import { getStoredToken, setStoredToken } from './tokenStorage'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [status, setStatus] = useState<'loading' | 'authenticated' | 'anonymous'>(() =>
    getStoredToken() ? 'loading' : 'anonymous',
  )

  const logout = () => {
    setStoredToken(null)
    setAuthToken(null)
    setUser(null)
    setStatus('anonymous')
  }

  useEffect(() => {
    setUnauthorizedHandler(logout)
    const token = getStoredToken()
    if (!token) {
      return
    }

    setAuthToken(token)
    authApi.me()
      .then((currentUser) => {
        setUser(currentUser)
        setStatus('authenticated')
      })
      .catch(logout)

    return () => setUnauthorizedHandler(null)
  }, [])

  const login = async (email: string, password: string) => {
    const result = await authApi.login(email, password)
    setStoredToken(result.token)
    setAuthToken(result.token)
    setUser(result.user)
    setStatus('authenticated')
    return result.user
  }

  return (
    <AuthContext.Provider value={{ user, status, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}
