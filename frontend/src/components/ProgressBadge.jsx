const STATUS_STYLES = {
  pending: {
    label: 'Pending',
    classes: 'border-amber-400/20 bg-amber-400/10 text-amber-200',
    dot: 'bg-amber-300 animate-pulse',
  },
  running: {
    label: 'Analyzing repo...',
    classes: 'border-blue-400/20 bg-blue-400/10 text-blue-200',
    dot: 'border-2 border-blue-300 border-r-transparent animate-spin',
  },
  completed: {
    label: 'Completed',
    classes: 'border-emerald-400/20 bg-emerald-400/10 text-emerald-200',
    dot: 'bg-emerald-300',
  },
  failed: {
    label: 'Failed',
    classes: 'border-rose-400/20 bg-rose-400/10 text-rose-200',
    dot: 'bg-rose-300',
  },
}

function ProgressBadge({ status }) {
  const config = STATUS_STYLES[status] || STATUS_STYLES.pending

  return (
    <span
      className={`inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-bold ${config.classes}`}
      role="status"
      aria-live="polite"
    >
      <span className={`h-2.5 w-2.5 rounded-full ${config.dot}`} />
      {config.label}
    </span>
  )
}

export default ProgressBadge
