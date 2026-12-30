import { useMemo, useState } from 'react'
import { downloadMarkdownReport, exportAuditJson } from '../utils/reportExport.js'

const CATEGORY_CONFIG = [
  { key: 'documentation', label: 'Documentation', max: 40, color: 'bg-blue-400' },
  {
    key: 'reproducibility',
    label: 'Reproducibility',
    max: 30,
    color: 'bg-violet-400',
  },
  {
    key: 'quality_trust',
    label: 'Quality & Trust',
    max: 30,
    color: 'bg-emerald-400',
  },
]

const SEVERITIES = ['all', 'high', 'medium', 'low']

const SEVERITY_STYLES = {
  high: 'border-rose-400/20 bg-rose-400/10 text-rose-200',
  medium: 'border-amber-400/20 bg-amber-400/10 text-amber-200',
  low: 'border-sky-400/20 bg-sky-400/10 text-sky-200',
}

function AuditReport({
  analysis,
  onReaudit,
  onDelete,
  busy = false,
  deleting = false,
}) {
  const [severityFilter, setSeverityFilter] = useState('all')
  const result = analysis.result_json || {}
  const metadata = result.repo_metadata || {}
  const summary = result.ai_summary
  const executiveSummary =
    typeof summary === 'string' ? summary : summary?.executive_summary
  const prioritizedFixes = Array.isArray(summary?.prioritized_fixes)
    ? summary.prioritized_fixes
    : []
  const findings = Array.isArray(result.actionable_findings)
    ? result.actionable_findings
    : []
  const passedChecks = Array.isArray(result.passed_checks) ? result.passed_checks : []
  const score = analysis.score ?? result.total_score ?? 0
  const grade = analysis.grade ?? result.grade ?? '—'
  const repoName = analysis.full_name || metadata.full_name || 'GitHub repository'
  const fallbackRepoPath = repoName
    .split('/')
    .map((segment) => encodeURIComponent(segment))
    .join('/')
  const githubUrl =
    metadata.html_url ||
    analysis.url ||
    `https://github.com/${fallbackRepoPath}`
  const filteredFindings = useMemo(
    () =>
      severityFilter === 'all'
        ? findings
        : findings.filter(
            (finding) => finding.severity?.toLowerCase() === severityFilter,
          ),
    [findings, severityFilter],
  )

  return (
    <section className="mt-8 overflow-hidden rounded-2xl border border-slate-800 bg-slate-900/90 shadow-2xl shadow-black/20">
      <div className="border-b border-slate-800 bg-slate-900/80 p-5 sm:p-7">
        <div className="flex flex-col justify-between gap-6 sm:flex-row sm:items-start">
          <div className="min-w-0">
            <p className="mb-2 text-xs font-bold uppercase tracking-[0.18em] text-emerald-300">
              Audit report
            </p>
            <h2 className="break-all text-2xl font-bold tracking-tight text-white">
              {repoName}
            </h2>
            <a
              href={githubUrl}
              target="_blank"
              rel="noreferrer"
              className="mt-2 inline-flex items-center gap-1.5 text-sm text-blue-300 transition hover:text-blue-200"
            >
              View on GitHub
              <svg
                className="h-4 w-4"
                viewBox="0 0 20 20"
                fill="none"
                aria-hidden="true"
              >
                <path
                  d="M11 4h5v5m0-5-7 7M14 11v4a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h4"
                  stroke="currentColor"
                  strokeWidth="1.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </a>
            <div className="mt-4 flex flex-wrap gap-2">
              <MetadataBadge label="★" value={`${metadata.stars ?? 0} stars`} />
              <MetadataBadge label="⑂" value={`${metadata.forks ?? 0} forks`} />
              <MetadataBadge label="Language" value={metadata.language || 'Not specified'} />
            </div>
            <div className="mt-5 flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => onReaudit(analysis.url)}
                disabled={busy || deleting}
                className="rounded-lg bg-blue-500 px-3 py-2 text-xs font-bold text-white transition hover:bg-blue-400 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {busy ? 'Starting…' : 'Re-Audit'}
              </button>
              <button
                type="button"
                onClick={() => onDelete(analysis.id)}
                disabled={busy || deleting}
                className="rounded-lg border border-rose-400/20 bg-rose-400/[0.06] px-3 py-2 text-xs font-bold text-rose-200 transition hover:bg-rose-400/15 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {deleting ? 'Deleting…' : 'Delete'}
              </button>
              <button
                type="button"
                onClick={() => exportAuditJson(analysis)}
                disabled={busy || deleting}
                className="rounded-lg border border-slate-700 bg-slate-950/60 px-3 py-2 text-xs font-bold text-slate-300 transition hover:border-slate-600 hover:text-white disabled:cursor-not-allowed disabled:opacity-50"
              >
                Export JSON
              </button>
              <button
                type="button"
                onClick={() => downloadMarkdownReport(analysis)}
                disabled={busy || deleting}
                className="rounded-lg border border-slate-700 bg-slate-950/60 px-3 py-2 text-xs font-bold text-slate-300 transition hover:border-slate-600 hover:text-white disabled:cursor-not-allowed disabled:opacity-50"
              >
                Download Markdown Report
              </button>
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-3 self-start rounded-2xl border border-slate-700 bg-slate-950/70 px-4 py-3">
            <div>
              <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-slate-500">
                Overall score
              </p>
              <p className="mt-0.5 text-3xl font-extrabold tabular-nums text-white">
                {score}
                <span className="ml-1 text-sm font-semibold text-slate-500">/100</span>
              </p>
            </div>
            <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-blue-400/10 text-2xl font-black text-blue-200 ring-1 ring-blue-300/20">
              {grade}
            </span>
          </div>
        </div>
      </div>

      <div className="grid gap-6 p-5 sm:p-7">
        <section className="rounded-xl border border-blue-400/15 bg-blue-400/[0.06] p-5">
          <div className="flex items-center gap-2">
            <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-blue-400/10 text-blue-200">
              <svg
                className="h-4 w-4"
                viewBox="0 0 20 20"
                fill="none"
                aria-hidden="true"
              >
                <path
                  d="M10 3v2m0 10v2M3 10h2m10 0h2M5.05 5.05l1.42 1.42m7.06 7.06 1.42 1.42m0-9.9-1.42 1.42m-7.06 7.06-1.42 1.42M13.5 10a3.5 3.5 0 1 1-7 0 3.5 3.5 0 0 1 7 0Z"
                  stroke="currentColor"
                  strokeWidth="1.4"
                  strokeLinecap="round"
                />
              </svg>
            </span>
            <h3 className="text-sm font-bold text-blue-100">Executive summary</h3>
          </div>
          <p className="mt-3 text-sm leading-6 text-slate-300">
            {executiveSummary || 'No executive summary was returned for this audit.'}
          </p>
          {prioritizedFixes.length > 0 && (
            <ol className="mt-4 space-y-2 border-t border-blue-300/10 pt-4">
              {prioritizedFixes.map((fix, index) => (
                <li key={`${index}-${fix}`} className="flex gap-3 text-sm text-slate-300">
                  <span className="font-mono text-xs font-bold text-blue-300">
                    0{index + 1}
                  </span>
                  <span>{fix}</span>
                </li>
              ))}
            </ol>
          )}
        </section>

        <section>
          <SectionHeading
            eyebrow="Score breakdown"
            title="Category scores"
            description="See how the repository performs across the three audit dimensions."
          />
          <div className="mt-4 grid gap-3 sm:grid-cols-3">
            {CATEGORY_CONFIG.map((category) => {
              const value = Number(result.category_scores?.[category.key]) || 0
              const clampedValue = Math.min(Math.max(value, 0), category.max)
              const percentage = (clampedValue / category.max) * 100
              return (
                <div
                  key={category.key}
                  className="rounded-xl border border-slate-800 bg-slate-950/50 p-4"
                >
                  <div className="flex items-center justify-between gap-2">
                    <h4 className="text-xs font-semibold text-slate-300">
                      {category.label}
                    </h4>
                    <span className="text-xs font-bold tabular-nums text-slate-200">
                      {clampedValue}
                      <span className="font-medium text-slate-500">/{category.max}</span>
                    </span>
                  </div>
                  <div
                    className="mt-3 h-2 overflow-hidden rounded-full bg-slate-800"
                    role="progressbar"
                    aria-label={`${category.label} score`}
                    aria-valuemin={0}
                    aria-valuemax={category.max}
                    aria-valuenow={clampedValue}
                  >
                    <div
                      className={`h-full rounded-full transition-all duration-700 ${category.color}`}
                      style={{ width: `${percentage}%` }}
                    />
                  </div>
                </div>
              )
            })}
          </div>
        </section>

        <div className="grid gap-7 lg:grid-cols-[0.85fr_1.15fr]">
          <section>
            <SectionHeading
              eyebrow="Good signals"
              title={`Passed checks (${passedChecks.length})`}
              description="Practices already helping contributors."
            />
            {passedChecks.length > 0 ? (
              <ul className="mt-4 space-y-2">
                {passedChecks.map((check) => (
                  <li
                    key={check}
                    className="flex gap-2.5 rounded-lg border border-emerald-400/10 bg-emerald-400/[0.04] px-3 py-2.5 text-sm text-slate-300"
                  >
                    <svg
                      className="mt-0.5 h-4 w-4 shrink-0 text-emerald-300"
                      viewBox="0 0 20 20"
                      fill="none"
                      aria-hidden="true"
                    >
                      <path
                        d="m4 10 4 4 8-8"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      />
                    </svg>
                    {check}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="mt-4 rounded-lg border border-slate-800 bg-slate-950/50 p-4 text-sm text-slate-500">
                No checks passed yet.
              </p>
            )}
          </section>

          <section>
            <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
              <SectionHeading
                eyebrow="Next steps"
                title={`Actionable findings (${findings.length})`}
                description="Prioritized improvements for this repository."
              />
              <div
                className="flex flex-wrap gap-1.5"
                aria-label="Filter findings by severity"
              >
                {SEVERITIES.map((severity) => {
                  const count =
                    severity === 'all'
                      ? findings.length
                      : findings.filter(
                          (finding) =>
                            finding.severity?.toLowerCase() === severity,
                        ).length
                  return (
                    <button
                      key={severity}
                      type="button"
                      onClick={() => setSeverityFilter(severity)}
                      aria-pressed={severityFilter === severity}
                      className={`rounded-lg px-2.5 py-1.5 text-[11px] font-bold capitalize transition ${
                        severityFilter === severity
                          ? 'bg-slate-700 text-white'
                          : 'bg-slate-950 text-slate-500 hover:text-slate-300'
                      }`}
                    >
                      {severity}
                      <span className="ml-1 text-slate-400">{count}</span>
                    </button>
                  )
                })}
              </div>
            </div>

            {filteredFindings.length > 0 ? (
              <ul className="mt-4 space-y-3">
                {filteredFindings.map((finding, index) => {
                  const severity = finding.severity?.toLowerCase() || 'low'
                  return (
                    <li
                      key={`${finding.title}-${index}`}
                      className="rounded-xl border border-slate-800 bg-slate-950/50 p-4"
                    >
                      <div className="flex flex-wrap items-center gap-2">
                        <span
                          className={`rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide ${
                            SEVERITY_STYLES[severity] || SEVERITY_STYLES.low
                          }`}
                        >
                          {severity}
                        </span>
                        <span className="text-[11px] font-medium capitalize text-slate-500">
                          {finding.category?.replaceAll('_', ' ')}
                        </span>
                      </div>
                      <h4 className="mt-2 text-sm font-bold text-slate-200">
                        {finding.title}
                      </h4>
                      <p className="mt-1 text-sm leading-5 text-slate-400">
                        {finding.recommendation}
                      </p>
                    </li>
                  )
                })}
              </ul>
            ) : (
              <p className="mt-4 rounded-lg border border-slate-800 bg-slate-950/50 p-4 text-sm text-slate-500">
                {findings.length
                  ? `No ${severityFilter} severity findings.`
                  : 'No actionable findings — this repository is in good shape.'}
              </p>
            )}
          </section>
        </div>
      </div>
    </section>
  )
}

function MetadataBadge({ label, value }) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-700 bg-slate-950/70 px-3 py-1.5 text-xs text-slate-300">
      <span className="text-slate-500">{label}</span>
      <span className="font-semibold text-slate-200">{value}</span>
    </span>
  )
}

function SectionHeading({ eyebrow, title, description }) {
  return (
    <div>
      <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-slate-500">
        {eyebrow}
      </p>
      <h3 className="mt-1 text-base font-bold text-white">{title}</h3>
      <p className="mt-1 text-xs leading-5 text-slate-500">{description}</p>
    </div>
  )
}

export default AuditReport
