function ErrorBanner({ message }) {
  return (
    <div
      className="mt-5 flex items-start gap-3 rounded-xl border border-rose-500/25 bg-rose-500/10 px-4 py-3 text-sm text-rose-200"
      role="alert"
    >
      <svg
        className="mt-0.5 h-5 w-5 shrink-0 text-rose-300"
        viewBox="0 0 24 24"
        fill="none"
        aria-hidden="true"
      >
        <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="1.7" />
        <path
          d="M12 8v4m0 4h.01"
          stroke="currentColor"
          strokeWidth="1.7"
          strokeLinecap="round"
        />
      </svg>
      <p>{message}</p>
    </div>
  )
}

export default ErrorBanner
