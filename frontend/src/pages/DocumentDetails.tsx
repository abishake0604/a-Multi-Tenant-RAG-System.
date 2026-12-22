import { useCallback, useState } from 'react'
import { ArrowLeft, RefreshCw, RotateCcw, Upload } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { ProcessingDialog } from '../components/ProcessingDialog'
import { Alert, CopyId, PageHeader, Skeleton, Status } from '../components/UI'
import { useAdmin } from '../hooks/useAuth'
import { useResource } from '../hooks/useResource'
import { dateLabel } from '../utils/format'
import type { CompanyDocument } from '../types/api'

function Metadata({ doc }: { doc: CompanyDocument }) {
  const fields = [
    ['File type', doc.file_type?.replace('.', '').toUpperCase()],
    ['Reported version', doc.version ? `v${doc.version}` : undefined],
    ['Failed stage', doc.failed_stage],
    ['Characters', doc.character_count?.toLocaleString()],
    ['Chunks', doc.chunk_count?.toLocaleString()],
    ['Embeddings', doc.embedding_count?.toLocaleString()],
    ['Created', dateLabel(doc.created_at, true)],
    ['Updated', dateLabel(doc.updated_at, true)],
    ['Uploaded', doc.uploaded_at && dateLabel(doc.uploaded_at, true)],
    ['Processed', doc.processed_at && dateLabel(doc.processed_at, true)],
    ['Indexed', doc.indexed_at && dateLabel(doc.indexed_at, true)],
    ['Failed', doc.failed_at && dateLabel(doc.failed_at, true)],
    ['Recovered', doc.recovered_at && dateLabel(doc.recovered_at, true)],
  ]
  return (
    <dl className="panel details">
      <div>
        <dt>Document ID</dt>
        <dd>
          <CopyId value={doc.document_id} />
        </dd>
      </div>
      <div>
        <dt>Processing status</dt>
        <dd>
          <Status value={doc.status} />
        </dd>
      </div>
      <div>
        <dt>Active version</dt>
        <dd>{doc.active_version ? `v${doc.active_version}` : 'None'}</dd>
      </div>
      {fields.map(
        ([label, value]) =>
          value && (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          ),
      )}
    </dl>
  )
}

function Detail({ id, documentId }: { id: string; documentId: string }) {
  const { api } = useAdmin()
  const [mode, setMode] = useState<'update' | 'retry' | 'version'>()
  const { data, error, reload } = useResource(
    useCallback(
      async (signal: AbortSignal) => {
        const [company, doc] = await Promise.all([
          api.getCompany(id, signal),
          api.getDocument(id, documentId, signal),
        ])
        return { company, doc }
      },
      [api, id, documentId],
    ),
  )

  if (error) return <Alert message={error} retry={reload} />
  if (!data) return <Skeleton />
  const { company, doc } = data
  const indexed = doc.status === 'indexed' && !!doc.active_version
  const failedVersion =
    doc.status === 'failed' && !!doc.active_version && (doc.version ?? 0) > doc.active_version

  return (
    <>
      <PageHeader title={doc.original_name ?? doc.document_id} description={company.company_name}>
        <button className="btn" aria-label="Refresh document" onClick={reload}>
          <RefreshCw />
        </button>
        {doc.status === 'failed' && !failedVersion && (
          <button className="btn primary" onClick={() => setMode('retry')}>
            <RotateCcw />
            Retry document
          </button>
        )}
        {(indexed || failedVersion) && (
          <button className="btn" onClick={() => setMode('version')}>
            <RotateCcw />
            Retry failed version
          </button>
        )}
        {indexed && (
          <button className="btn primary" onClick={() => setMode('update')}>
            <Upload />
            Upload new version
          </button>
        )}
      </PageHeader>
      <Metadata doc={doc} />
      {mode && (
        <ProcessingDialog
          mode={mode}
          companyName={company.company_name}
          companyId={id}
          document={doc}
          close={() => setMode(undefined)}
          reload={reload}
        />
      )}
    </>
  )
}

export default function DocumentDetails() {
  const { companyId = '', documentId = '' } = useParams()
  return (
    <>
      <Link className="link" to={`/documents/${encodeURIComponent(companyId)}`}>
        <ArrowLeft />
        Company documents
      </Link>
      <Detail key={companyId + documentId} id={companyId} documentId={documentId} />
    </>
  )
}
