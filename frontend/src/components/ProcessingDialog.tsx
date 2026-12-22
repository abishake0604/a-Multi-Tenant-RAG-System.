import { useState, type FormEvent } from 'react'
import { FileUp, LoaderCircle } from 'lucide-react'
import { Alert, Modal } from './UI'
import { useAdmin } from '../hooks/useAuth'
import { useToast } from '../hooks/useToast'
import { errorMessage } from '../utils/format'
import type { CompanyDocument } from '../types/api'

import { extensions, fileError } from '../utils/uploads'

const titles = {
  upload: 'Upload document',
  update: 'Upload new version',
  retry: 'Retry document',
  version: 'Retry failed version',
}

type Props = {
  companyId: string
  companyName: string
  close: () => void
  reload: () => void
} & (
  | { mode: 'upload'; document?: never }
  | { mode: 'update' | 'retry' | 'version'; document: CompanyDocument }
)

export function ProcessingDialog({ companyId, companyName, close, reload, mode, document: doc }: Props) {
  const { api } = useAdmin()
  const notify = useToast()
  const [file, setFile] = useState<File>()
  const [validation, setValidation] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [progress, setProgress] = useState<number>()
  const [dragging, setDragging] = useState(false)
  const minimum = Math.max(2, (doc?.active_version ?? 0) + 1)
  const knownVersion =
    doc?.status === 'failed' && doc.version && doc.version >= minimum ? doc.version : undefined
  const [version, setVersion] = useState(knownVersion?.toString() ?? '')
  const uploading = mode === 'upload' || mode === 'update'
  const validVersion = Number.isSafeInteger(Number(version)) && Number(version) >= minimum

  function select(files: FileList | null) {
    const selected = files?.[0]
    if (!selected) return
    const problem = files.length === 1 ? fileError(selected) : 'Choose one file at a time.'
    setValidation(problem)
    setFile(problem ? undefined : selected)
  }

  function processFile() {
    if (mode === 'retry' || mode === 'version') {
      return api.retry(companyId, doc.document_id, mode === 'version' ? Number(version) : undefined)
    }
    if (!file) return
    return api.upload(companyId, doc?.document_id, file, (event) => {
      if (event.total) setProgress(Math.floor((100 * event.loaded) / event.total))
    })
  }

  function finish() {
    close()
    // A failed extraction can still create a document on the server.
    reload()
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy || error || (mode === 'version' && !validVersion)) return
    setBusy(true)
    try {
      const result = await processFile()
      if (!result || result.status !== 'indexed') {
        setError('Indexing was not confirmed. Refresh to check the current status.')
        return
      }
      if ('active_version' in result) {
        const pending = result.cleanup_status !== 'completed'
        notify(
          `Version ${result.active_version} indexed.${pending ? ' Previous version cleanup is pending.' : ''}`,
          pending,
        )
      } else notify('Document indexed successfully.')
      finish()
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <Modal title={titles[mode]} busy={busy} close={error ? finish : close}>
      <form className="stack" onSubmit={submit}>
        <p className="muted">
          {companyName}
          {doc && <> · {doc.original_name ?? doc.document_id}</>}
        </p>
        {mode === 'retry' && <p>Run processing again for this failed document?</p>}
        {mode === 'version' && (
          <div>
            <label htmlFor="version">Failed version number</label>
            <input
              type="number"
              id="version"
              required
              min={minimum}
              step={1}
              value={version}
              disabled={busy || !!error}
              onChange={(event) => setVersion(event.target.value)}
              aria-describedby="version-help"
            />
            <p id="version-help" className="muted text-sm mt-2">
              Enter a known failed version newer than the active one. Version history is unavailable.
            </p>
          </div>
        )}
        {(mode === 'update' || mode === 'version') && (
          <p>Successful indexing will replace the active version.</p>
        )}
        {uploading && (
          <div>
            <label
              className={dragging ? 'dropzone dragging' : 'dropzone'}
              onDragOver={(event) => {
                event.preventDefault()
                setDragging(true)
              }}
              onDragLeave={() => setDragging(false)}
              onDrop={(event) => {
                event.preventDefault()
                setDragging(false)
                if (!busy && !error) select(event.dataTransfer.files)
              }}
            >
              <input
                type="file"
                className="sr-only"
                disabled={busy || !!error}
                accept={extensions.join(',')}
                onChange={(event) => {
                  select(event.target.files)
                  event.target.value = ''
                }}
              />
              <FileUp />
              <span>{file ? file.name : 'Drop a file here or browse'}</span>
              <small>PDF, DOCX, TXT, CSV or XLSX</small>
            </label>
            {validation && <Alert message={validation} />}
          </div>
        )}
        {busy && (
          <div role="status" className="grid gap-2">
            {uploading && <progress aria-label="Upload progress" max={100} value={progress} />}
            {uploading && progress !== 100
              ? `Uploading${progress === undefined ? '…' : ' ' + progress + '%'}`
              : 'Processing and indexing… This can take several minutes.'}
          </div>
        )}
        {error ? (
          <>
            <Alert message={error} />
            <button className="btn" type="button" onClick={finish}>
              Close and refresh
            </button>
          </>
        ) : (
          <div className="actions justify-end">
            <button className="btn" type="button" disabled={busy} onClick={close}>
              Cancel
            </button>
            <button
              className="btn primary"
              disabled={busy || (uploading && !file) || (mode === 'version' && !validVersion)}
            >
              {busy && <LoaderCircle className="animate-spin" />}
              {titles[mode]}
            </button>
          </div>
        )}
      </form>
    </Modal>
  )
}
