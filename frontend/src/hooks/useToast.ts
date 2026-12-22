import { createContext, useContext } from 'react'

export const ToastContext = createContext<((message: string, failed?: boolean) => void) | null>(null)

export function useToast() {
  const notify = useContext(ToastContext)
  if (!notify) throw new Error('Missing ToastProvider')
  return notify
}
