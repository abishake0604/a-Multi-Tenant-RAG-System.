import { useEffect, useState } from 'react'
import { errorMessage } from '../utils/format'

type Loader<T> = (signal: AbortSignal) => Promise<T>
type Result<T> = { data: T; error?: never } | { data?: never; error: string }

// Pass a stable service method or a useCallback bound to the current route IDs.
export function useResource<T>(load: Loader<T>) {
  const [revision, setRevision] = useState(0)
  const [result, setResult] = useState<Result<T> & { load: Loader<T>; revision: number }>()

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    load(signal)
      .then((data) => {
        if (!signal.aborted) setResult({ load, revision, data })
      })
      .catch((error: unknown) => {
        if (!signal.aborted) setResult({ load, revision, error: errorMessage(error) })
      })
    return () => controller.abort()
  }, [load, revision])

  const current = result?.load === load && result.revision === revision ? result : undefined
  return {
    data: current?.data,
    error: current?.error,
    loading: !current,
    reload: () => setRevision((n) => n + 1),
  }
}
