import { useState, useEffect } from 'react'

function App() {
  const [backendStatus, setBackendStatus] = useState('Checking...')
  const [env, setEnv] = useState('')
  const [repositoryUrl, setRepositoryUrl] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  useEffect(() => {
    fetch('http://localhost:8000/api/v1/health')
      .then((res) => {
        if (!res.ok) throw new Error('Network response was not ok')
        return res.json()
      })
      .then((data) => {
        if (data.status === 'ok') {
          setBackendStatus('Connected')
          setEnv(data.env)
        } else {
          setBackendStatus('Offline')
        }
      })
      .catch(() => {
        setBackendStatus('Offline')
      })
  }, [])

  async function handleSubmit(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setResult(null)

    try {
      const response = await fetch('http://localhost:8000/api/v1/repos', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url: repositoryUrl }),
      })
      const data = await response.json().catch(() => null)

      if (!response.ok) {
        throw new Error(
          typeof data?.detail === 'string'
            ? data.detail
            : `Repository check failed (${response.status})`,
        )
      }

      setResult(data)
    } catch (requestError) {
      setError(requestError.message || 'Unable to check this repository')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center p-6 bg-slate-900 text-white">
      <div className="max-w-xl w-full bg-slate-800 border border-slate-700 rounded-xl p-8 shadow-2xl text-center">
        <h1 className="text-4xl font-extrabold tracking-tight mb-2 text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-indigo-500">
          RepoGuard
        </h1>
        <p className="text-slate-400 text-sm mb-6">Check GitHub repository metadata</p>

        <div className="inline-flex items-center gap-3 px-4 py-2 rounded-full bg-slate-900 border border-slate-700 text-sm">
          <span className="text-slate-300 font-medium">Backend:</span>
          <span className="inline-flex items-center gap-1.5 font-semibold">
            <span
              className={`h-2.5 w-2.5 rounded-full ${
                backendStatus === 'Connected'
                  ? 'bg-emerald-400 animate-pulse'
                  : backendStatus === 'Checking...'
                  ? 'bg-amber-400'
                  : 'bg-rose-500'
              }`}
            />
            {backendStatus === 'Connected' ? `Connected (${env})` : backendStatus}
          </span>
        </div>

        <form className="mt-8 text-left" onSubmit={handleSubmit}>
          <label
            className="block text-sm font-medium text-slate-200 mb-2"
            htmlFor="repository-url"
          >
            GitHub repository URL
          </label>
          <input
            className="w-full rounded-lg border border-slate-600 bg-slate-900 px-4 py-3 text-white placeholder:text-slate-500 focus:border-blue-400 focus:outline-none focus:ring-2 focus:ring-blue-400/30"
            id="repository-url"
            type="text"
            placeholder="https://github.com/owner/repo"
            value={repositoryUrl}
            onChange={(event) => setRepositoryUrl(event.target.value)}
            required
          />
          <button
            className="mt-4 w-full rounded-lg bg-blue-600 px-4 py-3 font-semibold text-white transition hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-60"
            type="submit"
            disabled={loading}
          >
            {loading ? 'Checking...' : 'Check Repository'}
          </button>
        </form>

        {loading && (
          <p className="mt-4 text-sm text-slate-400" role="status">
            Fetching repository details...
          </p>
        )}

        {error && (
          <div
            className="mt-5 rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-left text-sm text-rose-200"
            role="alert"
          >
            {error}
          </div>
        )}

        {result && (
          <section className="mt-6 rounded-lg border border-slate-700 bg-slate-900 p-5 text-left">
            <h2 className="text-lg font-semibold text-white">{result.full_name}</h2>
            <dl className="mt-4 grid grid-cols-1 gap-3 text-sm sm:grid-cols-3">
              <div>
                <dt className="text-slate-400">Language</dt>
                <dd className="mt-1 font-medium text-slate-100">
                  {result.language || 'Not specified'}
                </dd>
              </div>
              <div>
                <dt className="text-slate-400">Default branch</dt>
                <dd className="mt-1 font-medium text-slate-100">{result.default_branch}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Stars</dt>
                <dd className="mt-1 font-medium text-slate-100">
                  {result.stargazers_count}
                </dd>
              </div>
            </dl>
          </section>
        )}
      </div>
    </div>
  )
}

export default App
