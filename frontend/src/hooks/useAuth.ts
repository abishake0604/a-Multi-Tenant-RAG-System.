import { createContext, useContext } from 'react'
import type { AdminApi } from '../api/admin'
import type { LoginResponse, User } from '../types/api'

export interface Session {
  user: User
  expiresAt: number
  api: AdminApi
}

interface AuthState {
  session: Session | null
  notice: string
  login: (response: LoginResponse) => void
  logout: () => void
}

export const AuthContext = createContext<AuthState | null>(null)

export function useAuth() {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('Missing AuthProvider')
  return auth
}

export function useAdmin() {
  const { session } = useAuth()
  if (!session) throw new Error('Missing protected route')
  return session
}
