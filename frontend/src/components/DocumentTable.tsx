import { ChevronRight, FileText } from 'lucide-react'
import { Link } from 'react-router-dom'
import type { CompanyDocument } from '../types/api'
import { dateLabel } from '../utils/format'
import { Status } from './UI'

export function DocumentTable({
  documents,
  names,
}: {
  documents: CompanyDocument[]
  names?: Map<string, string>
}) {
  return (
    <table className="responsive">
      <thead>
        <tr>
          <th>Document</th>
          {names && <th>Company</th>}
          <th>Status</th>
          <th>Active version</th>
          <th>Updated</th>
          <th>
            <span className="sr-only">Details</span>
          </th>
        </tr>
      </thead>
      <tbody>
        {documents.map((doc) => {
          const path = `/documents/${doc.company_id}/${doc.document_id}`
          const name = doc.original_name ?? doc.document_id
          return (
            <tr key={doc.document_id}>
              <td>
                <Link to={path} className="entity">
                  <span className="tile blue">
                    <FileText />
                  </span>
                  <span>{name}</span>
                </Link>
              </td>
              {names && (
                <td data-label="Company">
                  <Link className="hover:text-blue-300" to={`/companies/${doc.company_id}`}>
                    {names.get(doc.company_id)}
                  </Link>
                </td>
              )}
              <td data-label="Status">
                <Status value={doc.status} />
              </td>
              <td data-label="Active version">
                {doc.active_version ? `v${doc.active_version}` : 'None'}
              </td>
              <td data-label="Updated">{dateLabel(doc.updated_at, true)}</td>
              <td>
                <Link className="icon" to={path} aria-label={`View ${name}`}>
                  <ChevronRight />
                </Link>
              </td>
            </tr>
          )
        })}
      </tbody>
    </table>
  )
}
