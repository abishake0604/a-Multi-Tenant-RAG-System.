import { useCallback } from 'react'
import { ArrowLeft, BotMessageSquare, Files } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { Alert, CopyId, PageHeader, Skeleton, Status } from '../components/UI'
import { useResource } from '../hooks/useResource'
import { useAdmin } from '../hooks/useAuth'
import { dateLabel } from '../utils/format'

export default function CompanyDetails() {
  const { api } = useAdmin()
  const { companyId = '' } = useParams()
  const { data, error, reload } = useResource(
    useCallback((signal: AbortSignal) => api.getCompany(companyId, signal), [api, companyId]),
  )
  return (
    <>
      <Link className="link" to="/companies">
        <ArrowLeft />
        All companies
      </Link>
      {error ? (
        <Alert message={error} retry={reload} />
      ) : !data ? (
        <Skeleton />
      ) : (
        <>
          <PageHeader title={data.company_name} description="Company details">
            <Link className="btn" to={`/chatbot/${data.company_id}`}>
              <BotMessageSquare />
              Test chatbot
            </Link>
            <Link className="btn primary" to={`/documents/${data.company_id}`}>
              <Files />
              View documents
            </Link>
          </PageHeader>
          <dl className="panel details">
            <div>
              <dt>Company ID</dt>
              <dd>
                <CopyId value={data.company_id} />
              </dd>
            </div>
            <div>
              <dt>Status</dt>
              <dd>
                <Status value={data.status} />
              </dd>
            </div>
            <div>
              <dt>Registered</dt>
              <dd>{dateLabel(data.created_at, true)}</dd>
            </div>
          </dl>
        </>
      )}
    </>
  )
}
