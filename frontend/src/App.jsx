import { useCallback, useEffect, useState } from 'react'
import AuditReport from './components/AuditReport.jsx'
import ErrorBanner from './components/ErrorBanner.jsx'
import Header from './components/Header.jsx'
import ProgressBadge from './components/ProgressBadge.jsx'
import RecentAudits from './components/RecentAudits.jsx'
import RepositoryForm from './components/RepositoryForm.jsx'

const API_URL = 'http://localhost:8000/api/v1'
const POLL_INTERVAL = 1500

function responseError(payload, response) {
  const detail = payload?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).filter(Boolean).join(', ')
  }
  return `Request failed (${response.status})`
}

function validateRepositoryUrl(rawUrl) {
  let parsed
  try {
    parsed = new URL(rawUrl.trim())
  } catch {
    return 'Enter a valid GitHub repository URL.'
  }

  if (parsed.protocol !== 'https:') {
    return 'Repository URLs must use https.'
  }
  if (parsed.hostname.toLowerCase() !== 'github.com') {
    return 'Enter a repository URL hosted on github.com.'
  }
  if (parsed.username || parsed.password || parsed.search || parsed.hash) {
    return 'Credentials, query strings, and fragments are not allowed.'
  }
  if (parsed.pathname.includes('%') || parsed.pathname.includes('\\')) {
    return 'The repository path contains invalid characters.'
  }

  const path = parsed.pathname.replace(/\/+$/, '')
  const segments = path.slice(1).split('/')
  if (
    segments.length !== 2 ||
    segments.some((segment) => !segment || segment === '.' || segment === '..')
  ) {
    return 'Use a GitHub repository URL in the form https://github.com/owner/repo.'
  }
  if (!segments[1].replace(/\.git$/, '')) {
    return 'The repository name cannot be empty.'
  }

  return ''
}

async function readJson(response) {
  return response.json().catch(() => null)
}

function App() {
  const [backendStatus, setBackendStatus] = useState('checking')
  const [analysis, setAnalysis] = useState(null)
  const [submitting, setSubmitting] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [audits, setAudits] = useState([])
  const [auditsLoading, setAuditsLoading] = useState(true)
  const [auditsError, setAuditsError] = useState('')
  const [auditSearch, setAuditSearch] = useState('')
  const [loadingAuditId, setLoadingAuditId] = useState(null)
  const [error, setError] = useState('')

  const loadAudits = useCallback(async ({ silent = false } = {}) => {
    if (!silent) setAuditsLoading(true)
    setAuditsError('')
    try {
      const response = await fetch(`${API_URL}/analyses`)
      const data = await readJson(response)
      if (!response.ok) throw new Error(responseError(data, response))
      if (!Array.isArray(data)) throw new Error('The backend returned an invalid audit list.')
      setAudits(data)
    } catch (requestError) {
      setAuditsError(requestError.message || 'Unable to load recent audits.')
    } finally {
      if (!silent) setAuditsLoading(false)
    }
  }, [])

  useEffect(() => {
    loadAudits()
  }, [loadAudits])

  useEffect(() => {
    let disposed = false
    let timer

    async function checkBackend() {
      const controller = new AbortController()
      const timeout = setTimeout(() => controller.abort(), 5000)
      try {
        const response = await fetch(`${API_URL}/health`, {
          signal: controller.signal,
        })
        const data = await readJson(response)
        if (!response.ok || data?.status !== 'ok') {
          throw new Error('Backend is offline')
        }
        if (!disposed) setBackendStatus('connected')
      } catch {
        if (!disposed) setBackendStatus('offline')
      } finally {
        clearTimeout(timeout)
        if (!disposed) timer = setTimeout(checkBackend, 15000)
      }
    }

    checkBackend()
    return () => {
      disposed = true
      clearTimeout(timer)
    }
  }, [])

  useEffect(() => {
    if (!analysis?.id || !['pending', 'running'].includes(analysis.status)) return undefined

    let disposed = false
    let timer

    async function pollAnalysis() {
      try {
        const response = await fetch(`${API_URL}/analyses/${analysis.id}`)
        const data = await readJson(response)
        if (disposed) return

        if (!response.ok) {
          const message = responseError(data, response)
          setError(message)
          if (response.status === 404 || response.status < 500) {
            setAnalysis((current) =>
              current?.id === analysis.id
                ? { ...current, status: 'failed', result_json: { error: message } }
                : current,
            )
            loadAudits({ silent: true })
            return
          }
          timer = setTimeout(pollAnalysis, POLL_INTERVAL)
          return
        }

        setAnalysis(data)
        if (data.status === 'failed') {
          setError(data.result_json?.error || 'The audit failed.')
          loadAudits({ silent: true })
        } else if (data.status !== 'completed') {
          timer = setTimeout(pollAnalysis, POLL_INTERVAL)
        } else {
          setError('')
          loadAudits({ silent: true })
        }
      } catch (pollError) {
        if (disposed) return
        setError(pollError.message || 'Unable to retrieve audit status.')
        timer = setTimeout(pollAnalysis, POLL_INTERVAL)
      }
    }

    timer = setTimeout(pollAnalysis, POLL_INTERVAL)
    return () => {
      disposed = true
      clearTimeout(timer)
    }
  }, [analysis?.id, analysis?.status, loadAudits])

  async function handleSubmit(repositoryUrl) {
    const validationMessage = validateRepositoryUrl(repositoryUrl)
    if (validationMessage) {
      setError(validationMessage)
      return
    }

    setError('')
    setAnalysis(null)
    setSubmitting(true)
    try {
      const response = await fetch(`${API_URL}/analyses`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url: repositoryUrl.trim() }),
      })
      const data = await readJson(response)
      if (!response.ok) throw new Error(responseError(data, response))
      if (response.status !== 202 || !data?.id) {
        throw new Error('The backend returned an unexpected audit response.')
      }
      setAnalysis(data)
      loadAudits({ silent: true })
    } catch (requestError) {
      setError(requestError.message || 'Unable to submit this repository for audit.')
    } finally {
      setSubmitting(false)
    }
  }

  async function handleSelectAudit(analysisId) {
    setLoadingAuditId(analysisId)
    setError('')
    try {
      const response = await fetch(`${API_URL}/analyses/${analysisId}`)
      const data = await readJson(response)
      if (!response.ok) throw new Error(responseError(data, response))
      setAnalysis(data)
      setError(
        data.status === 'failed'
          ? data.result_json?.error || 'The audit failed.'
          : '',
      )
    } catch (requestError) {
      setError(requestError.message || 'Unable to load this audit.')
      loadAudits({ silent: true })
    } finally {
      setLoadingAuditId(null)
    }
  }

  async function handleDelete(analysisId) {
    setDeleting(true)
    setError('')
    try {
      const response = await fetch(`${API_URL}/analyses/${analysisId}`, {
        method: 'DELETE',
      })
      if (!response.ok) {
        const data = await readJson(response)
        throw new Error(responseError(data, response))
      }
      setAnalysis((current) => (current?.id === analysisId ? null : current))
      await loadAudits({ silent: true })
    } catch (requestError) {
      setError(requestError.message || 'Unable to delete this audit.')
    } finally {
      setDeleting(false)
    }
  }

  const isAuditing = analysis && ['pending', 'running'].includes(analysis.status)

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <div className="pointer-events-none fixed inset-0 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-blue-950/40 via-slate-950 to-slate-950" />
      <div className="relative mx-auto max-w-6xl px-5 pb-16 sm:px-8">
        <Header backendStatus={backendStatus} />

        <main className="grid items-start gap-6 pt-8 lg:grid-cols-[290px_minmax(0,1fr)] lg:gap-8 lg:pt-10">
          <RecentAudits
            audits={audits}
            loading={auditsLoading}
            error={auditsError}
            search={auditSearch}
            onSearchChange={setAuditSearch}
            onSelect={handleSelectAudit}
            onRetry={loadAudits}
            selectedId={analysis?.id}
            loadingAuditId={loadingAuditId}
          />

          <div className="min-w-0">
            <section className="mb-7">
              <p className="mb-3 text-xs font-bold uppercase tracking-[0.24em] text-blue-300">
                Repository onboarding audit
              </p>
              <h1 className="text-3xl font-bold tracking-tight text-white sm:text-4xl">
                Know what your repo needs
              </h1>
              <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-400">
                Get a clear, actionable report on documentation, reproducibility,
                and the trust signals that help new contributors get started.
              </p>
            </section>

            <section className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5 shadow-2xl shadow-black/20 backdrop-blur sm:p-7">
              <RepositoryForm
                onSubmit={handleSubmit}
                disabled={submitting || deleting || Boolean(isAuditing)}
                submitting={submitting}
                auditing={Boolean(isAuditing)}
              />
              {error && <ErrorBanner message={error} />}
              {analysis && (
                <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-slate-800 pt-5">
                  <p className="text-sm text-slate-400">
                    Audit <span className="font-mono text-slate-300">#{analysis.id}</span>
                    {analysis.full_name ? ` · ${analysis.full_name}` : ''}
                  </p>
                  <ProgressBadge status={analysis.status} />
                </div>
              )}
            </section>

            {analysis?.status === 'completed' && (
              <AuditReport
                analysis={analysis}
                onReaudit={handleSubmit}
                onDelete={handleDelete}
                busy={submitting}
                deleting={deleting}
              />
            )}
          </div>
        </main>
      </div>
    </div>
  )
}

export default App
