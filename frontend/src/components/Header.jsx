function Header({ backendStatus }) {
  const connected = backendStatus === 'connected'
  const checking = backendStatus === 'checking'
  const badgeLabel = connected
    ? 'Backend Connected'
    : checking
      ? 'Checking backend'
      : 'Backend Offline'

  return (
    <header className="flex items-center justify-between border-b border-slate-800/80 py-5">
      <a href="/" className="group inline-flex items-center gap-3" aria-label="RepoGuard home">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-500/10 ring-1 ring-blue-400/30">
          <svg
            className="h-6 w-6 text-blue-300"
            viewBox="0 0 24 24"
            fill="none"
            aria-hidden="true"
          >
            <path
              d="M12 3 19 6v5c0 4.7-2.9 8-7 10-4.1-2-7-5.3-7-10V6l7-3Z"
              stroke="currentColor"
              strokeWidth="1.7"
              strokeLinejoin="round"
            />
            <path
              d="m9 12 2 2 4-4"
              stroke="currentColor"
              strokeWidth="1.7"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </span>
        <span>
          <span className="block text-lg font-bold tracking-tight text-white">
            RepoGuard
          </span>
          <span className="block text-[11px] font-medium uppercase tracking-[0.16em] text-slate-500">
            Repository intelligence
          </span>
        </span>
      </a>

      <div
        className={`inline-flex items-center gap-2 rounded-full border px-3 py-2 text-xs font-semibold ${
          connected
            ? 'border-emerald-500/20 bg-emerald-500/10 text-emerald-300'
            : checking
              ? 'border-amber-500/20 bg-amber-500/10 text-amber-300'
              : 'border-rose-500/20 bg-rose-500/10 text-rose-300'
        }`}
        role="status"
        aria-live="polite"
      >
        <span
          className={`h-2 w-2 rounded-full ${
            connected
              ? 'animate-pulse bg-emerald-400'
              : checking
                ? 'animate-pulse bg-amber-400'
                : 'bg-rose-400'
          }`}
        />
        {badgeLabel}
      </div>
    </header>
  )
}

export default Header
