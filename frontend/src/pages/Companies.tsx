import { useState } from 'react'
import { ArrowUpRight, Building2, Search } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useAdmin } from '../hooks/useAuth'
import { useResource } from '../hooks/useResource'
import { dateLabel } from '../utils/format'
import { CompanyLink, RegisterCompany } from '../components/CompanyControls'
import { Alert, CopyId, Empty, PageHeader, Skeleton, Status } from '../components/UI'

export default function Companies() {
  const { api } = useAdmin()
  const { data, error, reload } = useResource(api.listCompanies)
  const [query, setQuery] = useState('')
  const [status, setStatus] = useState('')
  const companies = data?.companies ?? []
  const search = query.toLowerCase().trim()
  const filtered = companies.filter(
    (item) =>
      (!status || item.status === status) &&
      (item.company_name.toLowerCase().includes(search) ||
        item.company_id.toLowerCase().includes(search)),
  )

  return (
    <>
      <PageHeader title="Companies" description="Manage your customer support workspaces.">
        <RegisterCompany />
      </PageHeader>
      <section className="panel">
        <div className="toolbar">
          <div className="field-icon">
            <Search />
            <input
              type="search"
              aria-label="Search companies by name or ID"
              placeholder="Search by name or ID"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
          </div>
          <select
            aria-label="Filter by status"
            value={status}
            onChange={(event) => setStatus(event.target.value)}
          >
            <option value="">All statuses</option>
            {[...new Set(companies.map((item) => item.status))].map((value) => (
              <option value={value} key={value}>
                {value[0].toUpperCase() + value.slice(1)}
              </option>
            ))}
          </select>
        </div>
        {error ? (
          <Alert message={error} retry={reload} />
        ) : !data ? (
          <Skeleton />
        ) : !companies.length ? (
          <Empty title="No companies yet" icon={Building2}>
            Register your first company to get started.
          </Empty>
        ) : !filtered.length ? (
          <Empty title="No matching companies">Try a different name, ID or status.</Empty>
        ) : (
          <table className="responsive">
            <thead>
              <tr>
                <th>Company</th>
                <th>Company ID</th>
                <th>Status</th>
                <th>Registered</th>
                <th>
                  <span className="sr-only">Details</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((item) => (
                <tr key={item.company_id}>
                  <td>
                    <CompanyLink company={item} />
                  </td>
                  <td data-label="ID">
                    <CopyId value={item.company_id} />
                  </td>
                  <td data-label="Status">
                    <Status value={item.status} />
                  </td>
                  <td data-label="Registered">{dateLabel(item.created_at)}</td>
                  <td>
                    <Link
                      className="icon"
                      aria-label={`View ${item.company_name}`}
                      to={`/companies/${item.company_id}`}
                    >
                      <ArrowUpRight />
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </>
  )
}
