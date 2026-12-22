// Read expiry for the UI timer only. FastAPI verifies the signature and role.
export function accessExpiry(token: string, userId: string) {
  try {
    const parts = token.split('.')
    if (parts.length !== 3 || !parts[0] || !parts[2]) return 0
    const payload = JSON.parse(atob(parts[1].replace(/-/g, '+').replace(/_/g, '/')))
    if (payload.type === 'access' && payload.sub === userId && Number.isSafeInteger(payload.exp)) {
      return payload.exp * 1000
    }
  } catch {
    return 0
  }
  return 0
}
