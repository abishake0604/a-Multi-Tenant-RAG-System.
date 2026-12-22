# Super Admin dashboard

## Start locally

Run these commands from the project root with the existing frontend dependencies installed.

```bash
cd frontend
npm run dev -- --port 5173 --strictPort
```

Open [the login page](http://localhost:5173/login). FastAPI needs to be running separately.
It accepts the localhost and 127.0.0.1 frontend origins on port 5173. The client defaults to
`http://127.0.0.1:8000`. To change it, copy `.env.example` to `.env.local`, set
`VITE_API_BASE_URL` to your API base URL and restart Vite. Vite exposes these variables to the
browser. Keep all secrets on the backend.

## How the pieces fit

- **Routing.** `src/main.tsx` mounts React Router and the auth provider. In `src/App.tsx`, the
  public login route sits outside the protected group. `ProtectedRoute` renders an `Outlet`
  for a signed-in Super Admin. The nested layout uses another outlet for the selected page,
  so navigating between pages preserves sidebar state. Login success redirects to `/dashboard`.
- **Session lifetime.** `AuthProvider` keeps the user and a session-specific API service in React
  state. The Axios client carries the Bearer header for that login. A timer reads the JWT expiry
  in seconds and checks again when the tab becomes visible. FastAPI verifies token signatures,
  account status and access. A protected 401 or 403 clears that session. Logout and reload
  discard the client. No refresh token or server-side logout endpoint is used.
- **Types.** `src/types/api.ts` describes the different list, detail and processing responses.
  For example, `active_version` can be null, and `failed_stage` can be absent. TypeScript
  catches incorrect property use during development. The service also checks company IDs at
  runtime for returned documents, companies and chat sources.
- **Reading data.** `useResource<T>` is a generic hook. Its input function determines the type
  of the result, so a company loader produces company data and a document loader produces
  document data. `useCallback` keeps loaders stable while route parameters stay the same.
  Each effect cancels its previous read when the selection changes. A revision counter lets
  a retry force a fresh read. A result belongs to one loader and revision.
- **Company isolation.** The company selector navigates to a URL containing the chosen ID.
  Documents and chat use that ID as a React key. Changing it remounts the child, discarding
  the previous draft, upload selection and messages. Clearing the conversation also cancels
  any pending answer. Chat sends only the current question. Source text is rendered as plain text.
- **Overview.** Registrations use the backend's newest-first company list. Document totals
  require one list per company, in batches of four. A failed or incomplete response makes the
  document summary unavailable. The chart groups current statuses. Recent activity shows
  the five latest document records by `updated_at`. This is a snapshot, without an event log.
- **Writes.** Uploads send a single multipart field named `file`. Transfer progress ends
  before extraction and indexing finish. The UI waits for the final processing response
  for up to 15 minutes. Closing an error refreshes the list or detail because processing
  can fail after a file is saved. Check the status before resubmitting after a timeout.

## API map

In this table, `D` stands for `/companies/{company_id}/documents`.

| Action | Request |
| --- | --- |
| Sign in | POST `/auth/login` with email and password |
| Register or list companies | POST `/companies` with company_name or GET `/companies` |
| Company details | GET `/companies/{company_id}` |
| List or upload | GET or POST `D` |
| Details or update | GET or PUT `D/{document_id}` |
| Retry a failed document | POST `D/{document_id}/retry` |
| Retry a known failed update | POST `D/{document_id}/versions/{version}/retry` |
| Ask one question | POST `/companies/{company_id}/chat` with question |

The document APIs expose a single version. When a newer upload fails, the previous indexed
version can remain active. The current responses cannot identify every failed update.
Use **Retry failed version** only with a known failed version number above the active version.
The backend checks eligibility. History and automatic discovery of failed updates require
a version listing with numbers and statuses.

A platform summary endpoint would reduce overview requests as company count grows.
WhatsApp, usage, subscriptions and settings need corresponding backend features. Company
editing, status changes and deletion controls are omitted. The four future sections show
**Coming Soon**.

## Verification

Run these checks inside `frontend`.

```bash
npx tsc -b --force
npm run lint
npm run build
node tests/frontend.test.mjs
```

The offline tests load the source through Vite without a listening server. They use React
server rendering for signed-out markup and an isolated Axios adapter to inspect outgoing
requests. Test fixtures stay in the test file. No requests reach FastAPI.

For a live, read-only smoke check, use a Super Admin account on a running backend. Open a
protected path before login, verify the redirect, sign in and compare the overview with
company and document lists. Check the layout at phone and desktop widths, keyboard focus,
Escape in dialogs, company switching, logout and reload. Upload, update and retry actions
can change stored data. Reserve those tests for a separate disposable environment.
