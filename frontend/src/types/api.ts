export interface User {
  user_id: string
  full_name: string
  role: string
}

export interface LoginResponse extends User {
  message: string
  access_token: string
  token_type: string
}

export interface Company {
  company_id: string
  company_name: string
  status: string
  created_at: string
}

export interface CompanyList {
  total_companies: number
  companies: Company[]
}

// The API includes version fields only when it finds a version for the document.
export interface CompanyDocument {
  company_id: string
  document_id: string
  active_version: number | null
  status: string
  created_at: string
  updated_at: string
  version?: number
  original_name?: string
  stored_name?: string
  file_type?: string
  character_count?: number
  chunk_count?: number
  embedding_count?: number
  failed_stage?: string
  uploaded_at?: string
  processed_at?: string
  indexed_at?: string
  failed_at?: string
  recovered_at?: string
}

export interface DocumentList {
  company_id: string
  total_documents: number
  documents: CompanyDocument[]
}

interface IndexResult {
  company_id: string
  document_id: string
  status: 'indexed'
  embedding_count: number
}

export interface UploadResult extends IndexResult {
  embedding_dimensions: number
  total_company_vectors: number
}

export interface UpdateResult extends IndexResult {
  previous_version: number
  active_version: number
  chunk_count: number
  cleanup_status: string
}

export interface Source {
  chunk_id: string
  text: string
  metadata: { company_id: string; document_id: string; version: number }
  distance: number
}

export interface ChatResponse {
  company_id: string
  question: string
  answer: string
  sources: Source[]
}
