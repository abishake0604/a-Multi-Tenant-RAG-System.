import type { AxiosInstance, AxiosProgressEvent } from 'axios'
import type {
  ChatResponse,
  Company,
  CompanyDocument,
  CompanyList,
  DocumentList,
  UpdateResult,
  UploadResult,
} from '../types/api'

const processingTimeout = 15 * 60_000
const companyPath = (id: string) => `/companies/${encodeURIComponent(id)}`
const documentsPath = (id: string) => `${companyPath(id)}/documents`
const documentPath = (id: string, doc: string) => `${documentsPath(id)}/${encodeURIComponent(doc)}`

export function createAdminApi(client: AxiosInstance) {
  async function listDocuments(id: string, signal: AbortSignal) {
    const { data } = await client.get<DocumentList>(documentsPath(id), { signal })
    if (data.company_id !== id || data.documents.some((doc) => doc.company_id !== id)) {
      throw new Error('Unexpected company')
    }
    return data
  }

  return {
    async listCompanies(signal: AbortSignal) {
      const { data } = await client.get<CompanyList>('/companies', { signal })
      if (data.total_companies !== data.companies.length) throw new Error('Incomplete company list')
      return data
    },
    async getCompany(id: string, signal: AbortSignal) {
      const { data } = await client.get<Company>(companyPath(id), { signal })
      if (data.company_id !== id) throw new Error('Unexpected company')
      return data
    },
    async registerCompany(name: string) {
      return (await client.post<Company>('/companies', { company_name: name.trim() })).data
    },
    listDocuments,
    async getDocument(id: string, doc: string, signal: AbortSignal) {
      const { data } = await client.get<CompanyDocument>(documentPath(id, doc), { signal })
      if (data.company_id !== id || data.document_id !== doc) throw new Error('Unexpected document')
      return data
    },
    async upload(
      id: string,
      doc: string | undefined,
      file: File,
      onUploadProgress: (event: AxiosProgressEvent) => void,
    ) {
      const form = new FormData()
      form.append('file', file)
      // The browser adds the multipart boundary when sending FormData.
      const options = { timeout: processingTimeout, onUploadProgress }
      if (doc) return (await client.put<UpdateResult>(documentPath(id, doc), form, options)).data
      return (await client.post<UploadResult>(documentsPath(id), form, options)).data
    },
    async retry(id: string, doc: string, version?: number) {
      const path = documentPath(id, doc)
      const options = { timeout: processingTimeout }
      if (version !== undefined) {
        return (await client.post<UpdateResult>(`${path}/versions/${version}/retry`, undefined, options))
          .data
      }
      return (await client.post<UploadResult>(`${path}/retry`, undefined, options)).data
    },
    async chat(id: string, question: string, signal: AbortSignal) {
      const { data } = await client.post<ChatResponse>(
        `${companyPath(id)}/chat`,
        { question },
        {
          signal,
          timeout: 180_000,
        },
      )
      if (data.company_id !== id || data.sources.some((source) => source.metadata.company_id !== id)) {
        throw new Error('Unexpected company')
      }
      return data
    },
  }
}

export type AdminApi = ReturnType<typeof createAdminApi>
