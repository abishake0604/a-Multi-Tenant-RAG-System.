import { useEffect, useId, useRef, type ReactNode } from 'react'
import { AlertCircle, Copy, Inbox, RefreshCw, X, type LucideIcon } from 'lucide-react'
import { useToast } from '../hooks/useToast'

export function PageHeader({
  title,
  description,
  children,
}: {
  title: string
  description: string
  children?: ReactNode
}) {
  return (
    <div className="page-header">
      <div>
        <h1>{title}</h1>
        <p className="muted mt-1">{description}</p>
      </div>
      {children && <div className="actions">{children}</div>}
    </div>
  )
}

export function Empty({
  title,
  children,
  icon: Icon = Inbox,
}: {
  title: string
  children?: ReactNode
  icon?: LucideIcon
}) {
  return (
    <div className="empty">
      <span className="tile blue">
        <Icon />
      </span>
      <h2>{title}</h2>
      {children && <div className="muted">{children}</div>}
    </div>
  )
}

export function Skeleton({ rows = 3 }: { rows?: number }) {
  return (
    <div role="status" className="grid gap-4 p-5">
      <span className="sr-only">Loading…</span>
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="skeleton h-9" />
      ))}
    </div>
  )
}

export function Alert({ message, retry }: { message: string; retry?: () => void }) {
  return (
    <div className="alert" role="alert">
      <AlertCircle />
      <span className="flex-1">{message}</span>
      {retry && (
        <button className="btn" onClick={retry}>
          <RefreshCw /> Retry
        </button>
      )}
    </div>
  )
}

export function Status({ value }: { value: string }) {
  const tone = ['active', 'indexed'].includes(value) ? 'green' : value === 'failed' ? 'red' : 'amber'
  return <span className={`badge ${tone}`}>{value.replaceAll('_', ' ')}</span>
}

export function CopyId({ value }: { value: string }) {
  const notify = useToast()
  async function copy() {
    try {
      await navigator.clipboard.writeText(value)
      notify('ID copied')
    } catch {
      notify('Could not copy. Select the ID to copy it manually.', true)
    }
  }
  return (
    <span className="copy-id">
      <code>{value}</code>
      <button title="Copy ID" aria-label="Copy ID" className="icon" onClick={copy}>
        <Copy />
      </button>
    </span>
  )
}

export function Modal({
  title,
  children,
  close,
  busy = false,
}: {
  title: string
  children: ReactNode
  close: () => void
  busy?: boolean
}) {
  const ref = useRef<HTMLDialogElement>(null)
  const titleId = useId()
  useEffect(() => {
    const dialog = ref.current!
    dialog.showModal()
    return () => dialog.close()
  }, [])
  return (
    <dialog
      ref={ref}
      aria-labelledby={titleId}
      onCancel={(event) => {
        event.preventDefault()
        if (!busy) close()
      }}
    >
      <div className="panel-heading">
        <h2 id={titleId}>{title}</h2>
        <button className="icon" aria-label="Close dialog" disabled={busy} onClick={close}>
          <X />
        </button>
      </div>
      <div className="dialog-body">{children}</div>
    </dialog>
  )
}

export function Confirm({
  title,
  action,
  children,
  confirm,
  close,
}: {
  title: string
  action: string
  children: ReactNode
  confirm: () => void
  close: () => void
}) {
  return (
    <Modal title={title} close={close}>
      <p className="muted">{children}</p>
      <div className="actions justify-end">
        <button className="btn" onClick={close}>
          Cancel
        </button>
        <button className="btn primary" onClick={confirm}>
          {action}
        </button>
      </div>
    </Modal>
  )
}
