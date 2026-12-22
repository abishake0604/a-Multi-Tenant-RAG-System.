import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'

export default function ProtectedRoute() {
  const { session } = useAuth()
  return session?.user.role === 'super_admin' ? <Outlet /> : <Navigate to="/login" replace />
}
