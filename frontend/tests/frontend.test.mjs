// Run with node tests/frontend.test.mjs from frontend/. No HTTP listener, login or live API required.
import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { createElement as h } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { createRoutesFromChildren, matchRoutes, MemoryRouter } from 'react-router-dom'
import { createServer } from 'vite'
import { AxiosError } from 'axios'

const vite = await createServer({
  configFile: false,
  appType: 'custom',
  server: { middlewareMode: true, ws: false, watch: null },
  optimizeDeps: { noDiscovery: true },
})
after(() => vite.close())

const load = (file) => vite.ssrLoadModule('/src/' + file)
const { default: App } = await load('App.tsx')
const { AuthProvider } = await load('context/AuthContext.tsx')
const { default: ProtectedRoute } = await load('routes/ProtectedRoute.tsx')
const { Alert, Skeleton, Empty } = await load('components/UI.tsx')
const { createAdminClient, default: publicClient } = await load('api/client.ts')
const { createAdminApi } = await load('api/admin.ts')
const { loginAdmin } = await load('api/auth.ts')
const { timestamp, errorMessage } = await load('utils/format.ts')
const { accessExpiry } = await load('utils/session.ts')

test('routes match the expected pages and all admin pages share the guard', () => {
  const routes = createRoutesFromChildren(App().props.children)
  const pages = {
    '/dashboard': 'Overview',
    '/companies': 'Companies',
    '/companies/c': 'CompanyDetails',
    '/documents': 'Documents',
    '/documents/c': 'Documents',
    '/documents/c/d': 'DocumentDetails',
    '/chatbot': 'Chatbot',
    '/chatbot/c': 'Chatbot',
    '/whatsapp': 'section',
    '/analytics': 'section',
    '/subscriptions': 'section',
    '/settings': 'section',
  }
  for (const [path, page] of Object.entries(pages)) {
    const matches = matchRoutes(routes, path)
    assert.equal(matches[0].route.element.type, ProtectedRoute)
    const type = matches.at(-1).route.element.type
    assert.equal(type.name ?? type, page)
  }
})

test('unauthenticated rendering exposes only the login page', () => {
  const render = (path) =>
    renderToStaticMarkup(h(MemoryRouter, { initialEntries: [path] }, h(AuthProvider, null, h(App))))
  assert.equal(render('/dashboard'), '')
  assert.equal(render('/documents/c'), '')
  assert.match(render('/login'), /autoComplete="current-password"/i)
})

test('skeleton, empty and error states render accessible controls', () => {
  assert.match(renderToStaticMarkup(h(Skeleton)), /role="status"/)
  assert.match(renderToStaticMarkup(h(Empty, { title: 'No documents' })), /No documents/)
  const alert = renderToStaticMarkup(h(Alert, { message: 'Unavailable', retry: () => {} }))
  assert.match(alert, /role="alert"/)
  assert.match(alert, /Retry/)
})

test('login sends JSON without Authorization', async () => {
  // Adapters capture Axios config after request transforms, without network I/O.
  const before = publicClient.defaults.adapter
  let request
  publicClient.defaults.adapter = async (config) => {
    request = config
    return { config, status: 200, data: null }
  }
  try {
    await loginAdmin({ email: '', password: '' })
    assert.equal(request.url, '/auth/login')
    assert.equal(request.method, 'post')
    assert.equal(request.headers.has('Authorization'), false)
    assert.deepEqual(Object.keys(JSON.parse(request.data)), ['email', 'password'])
  } finally {
    publicClient.defaults.adapter = before
  }
})

test('protected requests use the selected company, correct verbs, file field and Bearer header', async () => {
  const client = createAdminClient('offline-marker', () => assert.fail('Unexpected denial'))
  const api = createAdminApi(client)
  const requests = []
  client.defaults.adapter = async (config) => {
    requests.push(config)
    return {
      config,
      status: 200,
      data: {
        total_companies: 0,
        companies: [],
        company_id: 'c',
        document_id: 'd',
        documents: [],
        sources: [],
      },
    }
  }
  const signal = new AbortController().signal
  const file = new File(['test'], 'check.txt')
  const progress = () => {}
  await api.listCompanies(signal)
  await api.registerCompany(' Name ')
  await api.getCompany('c', signal)
  await api.listDocuments('c', signal)
  await api.getDocument('c', 'd', signal)
  await api.upload('c', undefined, file, progress)
  await api.upload('c', 'd', file, progress)
  await api.retry('c', 'd')
  await api.retry('c', 'd', 3)
  await api.chat('c', 'Question?', signal)
  assert.deepEqual(
    requests.map((r) => r.method + ' ' + r.url),
    [
      'get /companies',
      'post /companies',
      'get /companies/c',
      'get /companies/c/documents',
      'get /companies/c/documents/d',
      'post /companies/c/documents',
      'put /companies/c/documents/d',
      'post /companies/c/documents/d/retry',
      'post /companies/c/documents/d/versions/3/retry',
      'post /companies/c/chat',
    ],
  )
  for (const r of requests) assert.ok(r.headers.get('Authorization') === 'Bearer offline-marker')
  for (const r of requests.slice(5, 7)) {
    assert.ok(r.data instanceof FormData)
    assert.equal(r.data.get('file'), file)
    assert.equal(r.onUploadProgress, progress)
    assert.ok(r.timeout >= 600_000)
  }
  assert.deepEqual(JSON.parse(requests[1].data), { company_name: 'Name' })
  assert.deepEqual(JSON.parse(requests[9].data), { question: 'Question?' })
  assert.equal(requests[9].signal, signal)
  await assert.rejects(api.chat('other', 'Question?', signal), /Unexpected company/)
  await assert.rejects(api.listDocuments('other', signal), /Unexpected company/)
})

test('401 and 403 end the session, other errors stay local', async () => {
  const denied = []
  const client = createAdminClient('offline-marker', (status) => denied.push(status))
  for (const status of [401, 403, 404, 500]) {
    client.defaults.adapter = async (config) => {
      throw new AxiosError('Request failed', 'ERR_BAD_RESPONSE', config, undefined, { status })
    }
    await assert.rejects(client.get('/companies'))
  }
  assert.deepEqual(denied, [401, 403])
  assert.match(errorMessage(new AxiosError('Timeout', 'ECONNABORTED')), /timed out/)
})

test('expiry uses the access payload subject and seconds, company dates are UTC', () => {
  const payload = btoa(JSON.stringify({ type: 'access', sub: 'subject', exp: 1234 }))
  assert.equal(accessExpiry('a.' + payload + '.b', 'subject'), 1234000)
  assert.equal(accessExpiry('a.' + payload + '.b', 'another'), 0)
  assert.equal(accessExpiry('invalid', 'subject'), 0)
  assert.equal(timestamp('2025-01-01T01:00:00'), timestamp('2025-01-01T01:00:00+00:00'))
})

const { loadDocumentSummary } = await load('api/overview.ts')
const { fileError } = await load('utils/uploads.ts')

test('overview counts reported statuses and orders recent documents across companies', async () => {
  const companies = Array.from({ length: 6 }, (_, i) => ({ company_id: String(i) }))
  const api = {
    async listDocuments(id) {
      const status = ['indexed', 'failed', 'pending_processing'][Number(id) % 3]
      return {
        total_documents: 1,
        documents: [{ status, updated_at: `2026-01-0${Number(id) + 1}T00:00:00` }],
      }
    },
  }
  const summary = await loadDocumentSummary(api, companies, new AbortController().signal)
  assert.equal(summary.total, 6)
  assert.equal(summary.indexed, 2)
  assert.equal(summary.failed, 2)
  assert.equal(summary.recent.length, 5)
  assert.match(summary.recent[0].updated_at, /^2026-01-06/)
})

test('overview rejects incomplete counts, network failures and cancelled reads', async () => {
  const companies = [{ company_id: 'c' }]
  const controller = new AbortController()
  const incomplete = { listDocuments: async () => ({ total_documents: 1, documents: [] }) }
  const unavailable = {
    listDocuments: async () => {
      throw new Error('Offline')
    },
  }
  await assert.rejects(loadDocumentSummary(incomplete, companies, controller.signal), /Incomplete/)
  await assert.rejects(loadDocumentSummary(unavailable, companies, controller.signal), /Offline/)
  controller.abort()
  await assert.rejects(loadDocumentSummary(incomplete, companies, controller.signal), {
    name: 'AbortError',
  })
})

test('file validation accepts the supported extensions and rejects empty or unsupported files', () => {
  for (const ext of ['pdf', 'DOCX', 'txt', 'csv', 'xlsx']) {
    assert.equal(fileError(new File(['x'], 'file.' + ext)), '')
  }
  assert.match(fileError(new File([], 'empty.txt')), /empty/)
  assert.match(fileError(new File(['x'], 'file.pdf.exe')), /Unsupported/)
})
