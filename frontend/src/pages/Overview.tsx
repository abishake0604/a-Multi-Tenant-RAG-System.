import { useCallback } from 'react'
import { ArrowRight, BotMessageSquare, Building2, CircleCheckBig, Files, RefreshCw } from 'lucide-react'
import { Link } from 'react-router-dom'
import { CompanyLink, RegisterCompany } from '../components/CompanyControls'
import { DocumentTable } from '../components/DocumentTable'
import { Alert, Empty, PageHeader, Skeleton, Status } from '../components/UI'
import { useAdmin } from '../hooks/useAuth'
import { useResource } from '../hooks/useResource'
import type { Company } from '../types/api'
import { loadDocumentSummary, type DocumentSummary } from '../api/overview'
import { dateLabel } from '../utils/format'

function DocumentChart({ summary }: { summary: DocumentSummary }) {
  const { total, indexed, failed } = summary
  const end = total ? (100 * indexed) / total : 0
  const other = total ? (100 * (total - failed)) / total : 0
  const background = total
    ? `conic-gradient(var(--success) 0 ${end}%, var(--pending) ${end}% ${other}%, var(--failure) ${other}% 100%)`
    : undefined

  return (
    <div className="distribution">
      <div className="donut" style={{ background }}>
        <div>
          <strong>{total.toLocaleString()}</strong>
          <span>Documents</span>
        </div>
      </div>
      <dl>
        <div>
          <dt>Indexed</dt>
          <dd>{indexed.toLocaleString()}</dd>
        </div>
        <div>
          <dt>Other stages</dt>
          <dd>{(total - indexed - failed).toLocaleString()}</dd>
        </div>
        <div>
          <dt>Failed</dt>
          <dd>{failed.toLocaleString()}</dd>
        </div>
      </dl>
    </div>
  )
}

function Snapshot({ companies }: { companies: Company[] }) {
  const { api } = useAdmin()
  const { data, error, reload, loading } = useResource(
    useCallback((signal: AbortSignal) => loadDocumentSummary(api, companies, signal), [api, companies]),
  )
  const active = companies.filter((c) => c.status === 'active').length
  const names = new Map(companies.map((c) => [c.company_id, c.company_name]))
  const metrics = [
    { icon: Building2, label: 'Total companies', count: companies.length, tone: 'blue' },
    { icon: CircleCheckBig, label: 'Active companies', count: active, tone: 'green' },
    { icon: Files, label: 'Total documents', count: data?.total, tone: 'violet' },
  ]
  return (
    <>
      <div className="metrics">
        {metrics.map(({ icon: Icon, label, count, tone }) => (
          <div key={label} className="panel metric">
            <span className={`tile ${tone}`}>
              <Icon />
            </span>
            <div>
              <p>{label}</p>
              {count !== undefined ? (
                <strong>{count.toLocaleString()}</strong>
              ) : loading ? (
                <div className="skeleton h-8 w-16 mt-1" />
              ) : (
                <p>Unavailable</p>
              )}
            </div>
          </div>
        ))}
      </div>
      {error && <Alert message={`Document totals and activity unavailable. ${error}`} retry={reload} />}
      <div className="overview-grid">
        <section className="panel">
          <div className="panel-heading">
            <h2>Recent registrations</h2>
            <Link to="/companies" className="link">
              View all <ArrowRight />
            </Link>
          </div>
          {!companies.length ? (
            <Empty title="No companies yet">Register a company to get started.</Empty>
          ) : (
            <table className="compact">
              <thead>
                <tr>
                  <th>Company</th>
                  <th>Status</th>
                  <th>Registered</th>
                </tr>
              </thead>
              <tbody>
                {companies.slice(0, 5).map((company) => (
                  <tr key={company.company_id}>
                    <td>
                      <CompanyLink company={company} />
                    </td>
                    <td>
                      <Status value={company.status} />
                    </td>
                    <td>{dateLabel(company.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
        <section className="panel flex flex-col">
          <div className="panel-heading">
            <h2>Document status</h2>
          </div>
          {data ? (
            <DocumentChart summary={data} />
          ) : loading ? (
            <Skeleton />
          ) : (
            <Empty title="Status unavailable" />
          )}
        </section>
      </div>
      <section className="panel">
        <div className="panel-heading">
          <h2>Recent document activity</h2>
          <Link className="link" to="/documents">
            Documents <ArrowRight />
          </Link>
        </div>
        {data ? (
          data.recent.length ? (
            <DocumentTable documents={data.recent} names={names} />
          ) : (
            <Empty title="No document activity yet">Uploaded documents will appear here.</Empty>
          )
        ) : loading ? (
          <Skeleton />
        ) : (
          <Empty title="Activity unavailable" />
        )}
      </section>
    </>
  )
}

export default function Overview() {
  const { api } = useAdmin()
  const { data, error, reload, loading } = useResource(api.listCompanies)
  return (
    <>
      <PageHeader title="Overview" description="Companies and document indexing across your platform.">
        <button
          className="btn"
          title="Refresh overview"
          aria-label="Refresh overview"
          disabled={loading}
          onClick={reload}
        >
          <RefreshCw className={loading ? 'animate-spin' : ''} />
        </button>
        <Link className="btn" to="/chatbot">
          <BotMessageSquare />
          Test chatbot
        </Link>
        <RegisterCompany />
      </PageHeader>
      {error ? (
        <Alert message={error} retry={reload} />
      ) : data ? (
        <Snapshot companies={data.companies} />
      ) : (
        <Skeleton rows={5} />
      )}
    </>
  )
}
