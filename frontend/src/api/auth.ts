import api from './client'
import type { LoginResponse } from '../types/api'

interface LoginCredentials {
  email: string
  password: string
}

export async function loginAdmin(credentials: LoginCredentials) {
  const response = await api.post<LoginResponse>('/auth/login', credentials)
  return response.data
}
