import { useState, type FormEvent, type ReactNode } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { Building2, Plus } from 'lucide-react'
import { Alert, Empty, Modal, Skeleton, Status } from './UI'
import { useAdmin } from '../hooks/useAuth'
import { useToast } from '../hooks/useToast'
import { useResource } from '../hooks/useResource'
import { errorMessage, initials } from '../utils/format'
import type { Company } from '../types/api'

export function CompanyLink({ company }: { company: Company }) {
  return (
    <Link className="entity" to={`/companies/${company.company_id}`}>
      <span className="avatar">{initials(company.company_name)}</span>
      <span>{company.company_name}</span>
    </Link>
  )
}

export function RegisterCompany() {
  const [open, setOpen] = useState(false)
  const [name, setName] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const { api } = useAdmin()
  const navigate = useNavigate()
  const notify = useToast()

  async function register(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy || !name.trim()) return
    setBusy(true)
    setError('')
    try {
      const company = await api.registerCompany(name)
      notify('Company registered')
      navigate(`/companies/${company.company_id}`)
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  const close = () => {
    setOpen(false)
    setName('')
    setError('')
  }
  return (
    <>
      <button className="btn primary" onClick={() => setOpen(true)}>
        <Plus />
        Register company
      </button>
      {open && (
        <Modal title="Register company" close={close} busy={busy}>
          <form className="stack" onSubmit={register}>
            <div>
              <label htmlFor="name">Company name</label>
              <input
                id="name"
                placeholder="Enter company name"
                required
                maxLength={100}
                disabled={busy}
                value={name}
                onChange={(event) => setName(event.target.value)}
              />
            </div>
            {error && <Alert message={error} />}
            <div className="actions justify-end">
              <button className="btn" type="button" disabled={busy} onClick={close}>
                Cancel
              </button>
              <button className="btn primary" disabled={busy || !name.trim()}>
                {busy ? 'Registering…' : 'Register company'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  )
}

export function CompanyScope({
  path,
  children,
}: {
  path: '/documents' | '/chatbot'
  children: (company: Company) => ReactNode
}) {
  const { api } = useAdmin()
  const { companyId } = useParams()
  const navigate = useNavigate()
  const { data, error, reload } = useResource(api.listCompanies)
  if (error) return <Alert message={error} retry={reload} />
  if (!data) return <Skeleton />
  if (!data.companies.length)
    return (
      <div className="panel">
        <Empty title="No companies yet" icon={Building2}>
          <RegisterCompany />
        </Empty>
      </div>
    )

  const company = data.companies.find((item) => item.company_id === companyId)
  return (
    <>
      <div className="panel selector">
        <label htmlFor="company">Company</label>
        <select
          id="company"
          value={company?.company_id ?? ''}
          onChange={(event) => navigate(`${path}/${event.target.value}`)}
        >
          <option disabled value="">
            Select a company
          </option>
          {data.companies.map((item) => (
            <option key={item.company_id} value={item.company_id}>
              {item.company_name} · {item.company_id.slice(-8)}
            </option>
          ))}
        </select>
        {company && (
          <>
            <Status value={company.status} />
            <Link className="link ml-auto" to={`/companies/${company.company_id}`}>
              Company details
            </Link>
          </>
        )}
      </div>
      {company ? (
        children(company)
      ) : (
        <div className="panel">
          <Empty title={companyId ? 'Company unavailable' : 'Select a company'} icon={Building2}>
            Choose a company above to continue.
          </Empty>
        </div>
      )}
    </>
  )
}
