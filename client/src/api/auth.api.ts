import { request } from './client'
import type { LoginResponse, User } from './types'

export const authApi = {
  login: (email: string, password: string) =>
    request<LoginResponse>('/auth/login', { method: 'POST', body: { email, password } }),

  me: () => request<User>('/auth/me'),

  /** Supervisor / general manager, once: returns the secret and the QR link. */
  setupTotp: () => request<{ secret: string; otpauth_uri: string }>('/auth/totp/setup', { method: 'POST' }),
}
