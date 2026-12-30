function RecentAudits({
  audits,
  loading,
  error,
  search,
  onSearchChange,
  onSelect,
  onRetry,
  selectedId,
  loadingAuditId,
}) {
  const filteredAudits = audits.filter((audit) =>
    (audit.full_name || '').toLowerCase().includes(search.trim().toLowerCase()),
  )

  return (
    <aside className="rounded-2xl border border-slate-800 bg-slate-900/80 p-4 shadow-xl shadow-black/10 sm:p-5 lg:sticky lg:top-6">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-slate-500">
            Workspace
          </p>
          <h2 className="mt-1 text-lg font-bold text-white">Recent Audits</h2>
        </div>
        <span className="rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-xs font-bold tabular-nums text-slate-300">
          {audits.length}
        </span>
      </div>

      <label className="sr-only" htmlFor="audit-search">
        Search repositories
      </label>
      <div className="relative mt-4">
        <svg
          className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500"
          viewBox="0 0 20 20"
          fill="none"
          aria-hidden="true"
        >
          <circle cx="8.5" cy="8.5" r="5.5" stroke="currentColor" strokeWidth="1.5" />
          <path
            d="m13 13 4 4"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
          />
        </svg>
        <input
          id="audit-search"
          type="search"
          value={search}
          onChange={(event) => onSearchChange(event.target.value)}
          placeholder="Filter by repository..."
          className="w-full rounded-lg border border-slate-800 bg-slate-950 py-2.5 pl-9 pr-3 text-xs text-slate-200 outline-none transition placeholder:text-slate-600 focus:border-blue-400 focus:ring-2 focus:ring-blue-500/10"
        />
      </div>

      {error ? (
        <div className="mt-4 rounded-lg border border-rose-500/20 bg-rose-500/[0.06] p-3">
          <p className="text-xs leading-5 text-rose-200">{error}</p>
          <button
            type="button"
            onClick={onRetry}
            className="mt-2 text-xs font-bold text-rose-300 underline decoration-rose-300/40 underline-offset-2 hover:text-rose-100"
          >
            Try again
          </button>
        </div>
      ) : loading ? (
        <div className="mt-4 space-y-2" role="status" aria-label="Loading recent audits">
          {[0, 1, 2].map((item) => (
            <div
              key={item}
              className="h-[76px] animate-pulse rounded-lg border border-slate-800 bg-slate-950/60"
            />
          ))}
        </div>
      ) : filteredAudits.length > 0 ? (
        <ul className="mt-4 max-h-[34rem] space-y-2 overflow-y-auto pr-1">
          {filteredAudits.map((audit) => (
            <li key={audit.id}>
              <button
                type="button"
                onClick={() => onSelect(audit.id)}
                disabled={loadingAuditId === audit.id}
                aria-pressed={selectedId === audit.id}
                className={`w-full rounded-lg border p-3 text-left transition ${
                  selectedId === audit.id
                    ? 'border-blue-400/40 bg-blue-400/[0.08]'
                    : 'border-slate-800 bg-slate-950/40 hover:border-slate-700 hover:bg-slate-950/80'
                } disabled:cursor-wait disabled:opacity-70`}
              >
                <div className="flex items-start justify-between gap-2">
                  <span className="min-w-0 truncate text-xs font-bold text-slate-200">
                    {audit.full_name}
                  </span>
                  <StatusTag status={audit.status} />
                </div>
                <div className="mt-2 flex items-center justify-between gap-2 text-[10px] text-slate-500">
                  <span>{formatDate(audit.created_at)}</span>
                  <span className="font-semibold tabular-nums text-slate-400">
                    {audit.score === null || audit.score === undefined
                      ? 'Score pending'
                      : `${audit.score}/100 · ${audit.grade || '—'}`}
                  </span>
                </div>
                {loadingAuditId === audit.id && (
                  <span className="mt-1 block text-[10px] text-blue-300">
                    Loading audit…
                  </span>
                )}
              </button>
            </li>
          ))}
        </ul>
      ) : audits.length === 0 ? (
        <div className="mt-4 rounded-lg border border-dashed border-slate-800 bg-slate-950/30 px-4 py-8 text-center">
          <span className="mx-auto flex h-9 w-9 items-center justify-center rounded-full bg-slate-800 text-slate-500">
            <svg
              className="h-4 w-4"
              viewBox="0 0 20 20"
              fill="none"
              aria-hidden="true"
            >
              <path
                d="M5 4h10M5 8h10M5 12h6m-8 5h14V2H3v15Z"
                stroke="currentColor"
                strokeWidth="1.4"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </span>
          <p className="mt-3 text-xs font-semibold text-slate-300">No audits yet</p>
          <p className="mt-1 text-[11px] leading-5 text-slate-500">
            Submit a public GitHub repository to get started.
          </p>
        </div>
      ) : (
        <p className="mt-4 rounded-lg border border-slate-800 bg-slate-950/40 p-4 text-xs text-slate-500">
          No repositories match “{search}”.
        </p>
      )}
    </aside>
  )
}

function StatusTag({ status }) {
  const styles = {
    pending: 'bg-amber-400/10 text-amber-200',
    running: 'bg-blue-400/10 text-blue-200',
    completed: 'bg-emerald-400/10 text-emerald-200',
    failed: 'bg-rose-400/10 text-rose-200',
  }
  const labels = {
    pending: 'Pending',
    running: 'Running',
    completed: 'Done',
    failed: 'Failed',
  }
  return (
    <span
      className={`shrink-0 rounded-full px-2 py-1 text-[9px] font-bold uppercase tracking-wide ${
        styles[status] || 'bg-slate-800 text-slate-400'
      }`}
    >
      {labels[status] || status}
    </span>
  )
}

function formatDate(value) {
  if (!value) return 'Date unavailable'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return 'Date unavailable'
  return new Intl.DateTimeFormat(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  }).format(date)
}

export default RecentAudits
