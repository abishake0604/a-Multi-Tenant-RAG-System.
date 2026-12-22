import { useState, type FormEvent } from 'react'
import { ShieldCheck, Mail, Lock, Eye, EyeOff, LoaderCircle } from 'lucide-react'
import { Navigate } from 'react-router-dom'
import axios from 'axios'
import { loginAdmin } from '../api/auth'
import { useAuth } from '../hooks/useAuth'
import { Alert } from '../components/UI'

export default function Login() {
  const { login, session, notice } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  if (session) return <Navigate to="/dashboard" replace />

  async function handleLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (loading) return
    setError('')
    setLoading(true)
    try {
      const response = await loginAdmin({ email: email.trim(), password })
      setPassword('')
      login(response)
    } catch (err: unknown) {
      const status = axios.isAxiosError(err) && err.response?.status
      if (status === 401) setError('Invalid email or password.')
      else if (status === 403) setError('Super Admin access is required.')
      else setError('Unable to sign in. Check your connection and try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="login">
      <div className="login-wrap">
        <div className="brand justify-center">
          <img src="/favicon.svg" alt="" />
          SupportAI
        </div>
        <div className="panel login-card">
          <div className="text-center">
            <h1>Super Admin</h1>
            <p className="muted mt-2">AI Customer Support Platform</p>
          </div>
          <form onSubmit={handleLogin} className="stack">
            <div>
              <label htmlFor="email">Email address</label>
              <div className="field-icon">
                <Mail />
                <input
                  id="email"
                  type="email"
                  value={email}
                  maxLength={255}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="Enter your email"
                  autoComplete="username"
                  required
                  disabled={loading}
                />
              </div>
            </div>
            <div>
              <label htmlFor="password">Password</label>
              <div className="field-icon">
                <Lock />
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  maxLength={128}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="Enter your password"
                  autoComplete="current-password"
                  required
                  disabled={loading}
                />
                <button
                  type="button"
                  className="icon"
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  onClick={() => setShowPassword(!showPassword)}
                >
                  {showPassword ? <EyeOff /> : <Eye />}
                </button>
              </div>
            </div>
            {(error || notice) && !loading && <Alert message={error || notice} />}
            <button type="submit" disabled={loading} className="btn primary">
              {loading ? (
                <>
                  <LoaderCircle className="animate-spin" />
                  Signing in…
                </>
              ) : (
                'Sign In'
              )}
            </button>
          </form>
          <p className="muted flex items-center justify-center gap-2 text-xs">
            <ShieldCheck /> Authorized administrators only
          </p>
        </div>
      </div>
    </main>
  )
}
