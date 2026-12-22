import { useEffect, useState, type ReactNode } from 'react'
import { createAdminApi } from '../api/admin'
import { createAdminClient } from '../api/client'
import { AuthContext, type Session } from '../hooks/useAuth'
import type { LoginResponse } from '../types/api'
import { accessExpiry } from '../utils/session'

const expired = 'Your session expired. Please sign in again.'
const denied = 'Super Admin access is required.'

interface State {
  session: Session | null
  notice: string
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [{ session, notice }, setState] = useState<State>({ session: null, notice: '' })

  function login(response: LoginResponse) {
    const { access_token, user_id, full_name, role } = response
    const expiresAt = accessExpiry(access_token, user_id)
    if (role !== 'super_admin' || expiresAt <= Date.now()) {
      setState({ session: null, notice: role !== 'super_admin' ? denied : expired })
      return
    }

    const client = createAdminClient(access_token, (status) => {
      // A late response from a previous login must not end a new session.
      setState((current) =>
        current.session?.api === api
          ? { session: null, notice: status === 403 ? denied : 'Please sign in again to continue.' }
          : current,
      )
    })
    const api = createAdminApi(client)
    setState({ session: { user: { user_id, full_name, role }, expiresAt, api }, notice: '' })
  }

  useEffect(() => {
    if (!session) return
    const { expiresAt } = session
    let timer: number
    function checkExpiry() {
      window.clearTimeout(timer)
      const remaining = expiresAt - Date.now()
      if (remaining <= 0) {
        setState((current) =>
          current.session === session ? { session: null, notice: expired } : current,
        )
      } else {
        timer = window.setTimeout(checkExpiry, Math.min(remaining, 2_147_483_647))
      }
    }
    timer = window.setTimeout(checkExpiry, 0)
    document.addEventListener('visibilitychange', checkExpiry)
    return () => {
      window.clearTimeout(timer)
      document.removeEventListener('visibilitychange', checkExpiry)
    }
  }, [session])

  const logout = () => setState({ session: null, notice: '' })
  return (
    <AuthContext.Provider value={{ session, notice, login, logout }}>{children}</AuthContext.Provider>
  )
}
