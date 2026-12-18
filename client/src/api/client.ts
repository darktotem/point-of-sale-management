// Single door to the backend. Components never call fetch directly.

const BASE_URL = `${import.meta.env.VITE_API_URL ?? ''}/api`

export class ApiError extends Error {
  status: number // 0 = could not reach the server
  details?: unknown

  constructor(message: string, status: number, details?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.details = details
  }
}

type QueryValue = string | number | boolean | null | undefined
export type Query = { [key: string]: QueryValue }

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE'
  body?: unknown
  query?: object
}

let authToken: string | null = null
let onUnauthorized: (() => void) | null = null

export function setAuthToken(token: string | null) {
  authToken = token
}

/** Called when the server rejects a logged-in session (expired token, deactivated user). */
export function setUnauthorizedHandler(handler: (() => void) | null) {
  onUnauthorized = handler
}

function buildUrl(path: string, query?: object) {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(query ?? {})) {
    if (value !== undefined && value !== null && value !== '') params.set(key, String(value))
  }
  const qs = params.toString()
  return `${BASE_URL}${path}${qs ? `?${qs}` : ''}`
}

function isErrorBody(data: unknown): data is { error: string; details?: unknown } {
  return typeof data === 'object' && data !== null && typeof (data as { error?: unknown }).error === 'string'
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, query } = options

  const headers: Record<string, string> = {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (authToken) headers.Authorization = `Bearer ${authToken}`

  let response: Response
  try {
    response = await fetch(buildUrl(path, query), {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError('Cannot reach the server. Check your connection.', 0)
  }

  const data: unknown = await response.json().catch(() => null)

  if (!response.ok) {
    if (response.status === 401 && authToken) onUnauthorized?.()
    throw new ApiError(
      isErrorBody(data) ? data.error : `Request failed (${response.status})`,
      response.status,
      isErrorBody(data) ? data.details : undefined,
    )
  }
  return data as T
}

/** Turn a 422 validation error into { fieldName: "first message" } for forms. */
export function fieldErrors(error: unknown): Record<string, string> {
  const result: Record<string, string> = {}
  if (!(error instanceof ApiError) || error.status !== 422) return result
  if (typeof error.details !== 'object' || error.details === null) return result
  for (const [field, messages] of Object.entries(error.details)) {
    if (Array.isArray(messages) && typeof messages[0] === 'string') result[field] = messages[0]
  }
  return result
}
