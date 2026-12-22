import type { AdminApi } from './admin'
import type { Company, CompanyDocument } from '../types/api'
import { timestamp } from '../utils/format'

export interface DocumentSummary {
  total: number
  indexed: number
  failed: number
  recent: CompanyDocument[]
}

// The API lists documents per company. Bound concurrency and keep just the latest rows.
// If any list fails, reject the entire summary so partial counts never appear as totals.
export async function loadDocumentSummary(
  api: Pick<AdminApi, 'listDocuments'>,
  companies: Company[],
  signal: AbortSignal,
) {
  const summary: DocumentSummary = { total: 0, indexed: 0, failed: 0, recent: [] }
  for (let i = 0; i < companies.length; i += 4) {
    signal.throwIfAborted()
    const batch = await Promise.all(
      companies.slice(i, i + 4).map((c) => api.listDocuments(c.company_id, signal)),
    )
    for (const list of batch) {
      if (list.total_documents !== list.documents.length) throw new Error('Incomplete document list')
      summary.total += list.total_documents
      for (const doc of list.documents) {
        if (doc.status === 'indexed') summary.indexed++
        if (doc.status === 'failed') summary.failed++
        summary.recent.push(doc)
      }
    }
    summary.recent.sort((a, b) => timestamp(b.updated_at) - timestamp(a.updated_at))
    summary.recent = summary.recent.slice(0, 5)
  }
  return summary
}
