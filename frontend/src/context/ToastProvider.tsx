import { useEffect, useState, type ReactNode } from 'react'
import { CircleCheck, CircleAlert, X } from 'lucide-react'
import { ToastContext } from '../hooks/useToast'

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toast, setToast] = useState<{ message: string; failed: boolean }>()
  useEffect(() => {
    if (!toast) return
    const id = setTimeout(() => setToast(undefined), 5000)
    return () => clearTimeout(id)
  }, [toast])

  return (
    <ToastContext.Provider value={(message, failed = false) => setToast({ message, failed })}>
      {children}
      <div role="status" className="toast-area">
        {toast && (
          <div className="toast panel">
            {toast.failed ? (
              <CircleAlert className="text-rose-400" />
            ) : (
              <CircleCheck className="text-emerald-400" />
            )}
            {toast.message}
            <button
              className="icon"
              aria-label="Dismiss notification"
              onClick={() => setToast(undefined)}
            >
              <X />
            </button>
          </div>
        )}
      </div>
    </ToastContext.Provider>
  )
}
