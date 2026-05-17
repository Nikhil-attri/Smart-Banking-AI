const API = import.meta.env.VITE_API_URL || ''

export function getToken(): string | null {
  return localStorage.getItem('token')
}

export async function api<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const token = getToken()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  }
  if (token) headers.Authorization = `Bearer ${token}`

  const res = await fetch(`${API}${path}`, { ...options, headers })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(typeof err.detail === 'string' ? err.detail : JSON.stringify(err.detail))
  }
  return res.json()
}

export const authApi = {
  login: (email: string, password: string) =>
    api<{ access_token: string; user: User; requires_otp?: boolean }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password, device_id: 'web-' + navigator.userAgent.slice(0, 20) }),
    }),
  verifyOtp: (email: string, code: string) =>
    api<{ access_token: string; user: User }>('/api/auth/verify-otp', {
      method: 'POST',
      body: JSON.stringify({ email, code, purpose: 'login' }),
    }),
  sendOtp: (email: string) =>
    api<{ demo_otp?: string }>(`/api/auth/send-otp?email=${encodeURIComponent(email)}&purpose=login`, { method: 'POST' }),
  me: () => api<User>('/api/auth/me'),
}

export interface User {
  id: number
  email: string
  full_name: string
  role: string
  preferred_language?: string
  accessibility_mode?: string
}
