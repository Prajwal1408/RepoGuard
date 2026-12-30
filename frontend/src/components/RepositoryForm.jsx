function RepositoryForm({ onSubmit, disabled, submitting, auditing }) {
  function handleSubmit(event) {
    event.preventDefault()
    onSubmit(new FormData(event.currentTarget).get('repositoryUrl')?.toString() || '')
  }

  return (
    <form onSubmit={handleSubmit}>
      <label
        htmlFor="repositoryUrl"
        className="mb-2 block text-sm font-semibold text-slate-200"
      >
        GitHub repository URL
      </label>
      <div className="flex flex-col gap-3 sm:flex-row">
        <input
          id="repositoryUrl"
          name="repositoryUrl"
          type="text"
          autoComplete="url"
          placeholder="https://github.com/owner/repo"
          required
          disabled={disabled}
          className="min-w-0 flex-1 rounded-xl border border-slate-700 bg-slate-950/80 px-4 py-3.5 text-sm text-white outline-none transition placeholder:text-slate-600 focus:border-blue-400 focus:ring-4 focus:ring-blue-500/10 disabled:cursor-not-allowed disabled:opacity-60"
        />
        <button
          type="submit"
          disabled={disabled}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-blue-500 px-5 py-3.5 text-sm font-bold text-white shadow-lg shadow-blue-950/40 transition hover:bg-blue-400 focus:outline-none focus:ring-4 focus:ring-blue-400/30 disabled:cursor-not-allowed disabled:bg-slate-700 disabled:text-slate-400 disabled:shadow-none"
        >
          {(submitting || auditing) && (
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-current border-r-transparent" />
          )}
          {submitting ? 'Submitting…' : auditing ? 'Audit in progress…' : 'Audit Repository'}
        </button>
      </div>
      <p className="mt-2 text-xs text-slate-500">
        Public GitHub repositories only · No code is changed
      </p>
    </form>
  )
}

export default RepositoryForm
