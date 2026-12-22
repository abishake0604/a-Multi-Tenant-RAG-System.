import { useEffect, useRef, useState, type FormEvent } from 'react'
import { BotMessageSquare, BookOpen, LoaderCircle, Send, Trash2 } from 'lucide-react'
import { Link } from 'react-router-dom'
import { CompanyScope } from '../components/CompanyControls'
import { Alert, Confirm, Empty, PageHeader } from '../components/UI'
import { useAdmin } from '../hooks/useAuth'
import type { Company, Source } from '../types/api'
import { errorMessage, initials } from '../utils/format'

type Message = { role: 'user'; text: string } | { role: 'assistant'; text: string; sources: Source[] }

function Sources({ sources, companyId }: { sources: Source[]; companyId: string }) {
  return (
    <details className="sources">
      <summary>
        <BookOpen />
        Retrieved sources ({sources.length})
      </summary>
      {sources.map(({ metadata, text, chunk_id }) => (
        <div key={chunk_id}>
          <Link className="link" to={`/documents/${companyId}/${metadata.document_id}`}>
            {metadata.document_id} · v{metadata.version}
          </Link>
          <p>{text}</p>
        </div>
      ))}
    </details>
  )
}

function Conversation({ company }: { company: Company }) {
  const { api, user } = useAdmin()
  const [messages, setMessages] = useState<Message[]>([])
  const [draft, setDraft] = useState('')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const [confirm, setConfirm] = useState(false)
  const request = useRef<AbortController | null>(null)
  const log = useRef<HTMLDivElement>(null)
  const input = useRef<HTMLTextAreaElement>(null)

  useEffect(() => () => request.current?.abort(), [])
  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight
  }, [messages, pending, error])

  function clear() {
    request.current?.abort()
    request.current = null
    setMessages([])
    setDraft('')
    setError('')
    setPending(false)
    setConfirm(false)
  }

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const question = draft.trim()
    if (!question || request.current) return
    const controller = new AbortController()
    request.current = controller
    setMessages((previous) => [...previous, { role: 'user', text: question }])
    setDraft('')
    setError('')
    setPending(true)
    input.current?.focus()
    try {
      const response = await api.chat(company.company_id, question, controller.signal)
      if (!controller.signal.aborted) {
        setMessages((previous) => [
          ...previous,
          { role: 'assistant', text: response.answer, sources: response.sources },
        ])
      }
    } catch (err) {
      if (!controller.signal.aborted) {
        setError(errorMessage(err))
        setDraft(question)
      }
    } finally {
      if (!controller.signal.aborted) {
        request.current = null
        setPending(false)
      }
    }
  }

  return (
    <section className="panel chat">
      <div className="panel-heading">
        <h2>{company.company_name}</h2>
        <button className="btn" disabled={!messages.length && !draft} onClick={() => setConfirm(true)}>
          <Trash2 />
          Clear conversation
        </button>
      </div>
      <div className="messages" ref={log} role="log" aria-label="Test conversation">
        {!messages.length && (
          <Empty title="Ask a customer question" icon={BotMessageSquare}>
            Test answers from this company’s indexed documents.
          </Empty>
        )}
        {messages.map((message, index) => (
          <div className={`message ${message.role}`} key={index}>
            <span className="avatar" aria-hidden="true">
              {message.role === 'user' ? initials(user.full_name) : <BotMessageSquare />}
            </span>
            <div className="bubble">
              <span className="sr-only">{message.role === 'user' ? 'You' : 'Chatbot'}</span>
              <p>{message.text}</p>
              {message.role === 'assistant' && message.sources.length > 0 && (
                <Sources sources={message.sources} companyId={company.company_id} />
              )}
            </div>
          </div>
        ))}
        {pending && (
          <p className="flex items-center gap-2 muted" role="status">
            <LoaderCircle className="animate-spin" /> Generating answer…
          </p>
        )}
        {error && <Alert message={error} />}
      </div>
      <form className="composer" onSubmit={send}>
        <label className="sr-only" htmlFor="question">
          Customer question
        </label>
        <textarea
          id="question"
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          maxLength={2000}
          placeholder="Type a customer question…"
          required
          rows={2}
          readOnly={pending}
          aria-describedby="hint"
          onKeyDown={(event) => {
            if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
              event.preventDefault()
              event.currentTarget.form?.requestSubmit()
            }
          }}
        />
        <button disabled={pending || !draft.trim()} aria-label="Send question" className="btn primary">
          <Send />
        </button>
        <small id="hint" className="muted">
          Enter to send · Shift + Enter for a new line
        </small>
        <small className="muted text-right">{draft.length}/2000</small>
      </form>
      {confirm && (
        <Confirm
          title="Clear conversation?"
          action="Clear"
          close={() => setConfirm(false)}
          confirm={clear}
        >
          This clears the messages and draft in this tab.
        </Confirm>
      )}
    </section>
  )
}

export default function Chatbot() {
  return (
    <>
      <PageHeader
        title="Chatbot Testing"
        description="Each question is answered independently. Messages are kept only on this page."
      />
      <CompanyScope path="/chatbot">
        {(company) => <Conversation key={company.company_id} company={company} />}
      </CompanyScope>
    </>
  )
}
