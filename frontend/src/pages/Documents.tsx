import { useCallback, useState } from 'react'
import { Files, RefreshCw, Upload } from 'lucide-react'
import { CompanyScope } from '../components/CompanyControls'
import { DocumentTable } from '../components/DocumentTable'
import { ProcessingDialog } from '../components/ProcessingDialog'
import { Alert, Empty, PageHeader, Skeleton } from '../components/UI'
import { useAdmin } from '../hooks/useAuth'
import { useResource } from '../hooks/useResource'
import type { Company } from '../types/api'

function Library({ company }: { company: Company }) {
  const { api } = useAdmin()
  const [upload, setUpload] = useState(false)
  const { company_id: id, company_name: name } = company
  const { data, error, reload, loading } = useResource(
    useCallback((signal: AbortSignal) => api.listDocuments(id, signal), [api, id]),
  )

  return (
    <section className="panel">
      <div className="panel-heading">
        <h2>Documents {data && <span className="count">{data.total_documents}</span>}</h2>
        <div className="actions">
          <button className="icon" aria-label="Refresh documents" disabled={loading} onClick={reload}>
            <RefreshCw />
          </button>
          <button className="btn primary" onClick={() => setUpload(true)}>
            <Upload />
            Upload document
          </button>
        </div>
      </div>
      {error ? (
        <Alert message={error} retry={reload} />
      ) : !data ? (
        <Skeleton />
      ) : data.documents.length ? (
        <DocumentTable documents={data.documents} />
      ) : (
        <Empty title="No documents yet" icon={Files}>
          Upload a document to add it to this company’s knowledge base.
        </Empty>
      )}
      {upload && (
        <ProcessingDialog
          mode="upload"
          companyId={id}
          companyName={name}
          reload={reload}
          close={() => setUpload(false)}
        />
      )}
    </section>
  )
}

export default function Documents() {
  return (
    <>
      <PageHeader
        title="Documents"
        description="Upload knowledge base files and check their processing status."
      />
      <CompanyScope path="/documents">
        {(company) => <Library key={company.company_id} company={company} />}
      </CompanyScope>
    </>
  )
}
