function downloadFile(filename, content, contentType) {
  const blob = new Blob([content], { type: contentType })
  const objectUrl = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = objectUrl
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(objectUrl), 1000)
}

function safeFilename(value) {
  return (value || 'repository-audit').replace(/[^a-z0-9._-]+/gi, '-')
}

export function exportAuditJson(analysis) {
  const filename = `${safeFilename(analysis.full_name)}-audit.json`
  downloadFile(filename, JSON.stringify(analysis, null, 2), 'application/json')
}

export function downloadMarkdownReport(analysis) {
  const result = analysis.result_json || {}
  const metadata = result.repo_metadata || {}
  const aiSummary = result.ai_summary
  const executiveSummary =
    typeof aiSummary === 'string' ? aiSummary : aiSummary?.executive_summary
  const fixes = Array.isArray(aiSummary?.prioritized_fixes)
    ? aiSummary.prioritized_fixes
    : []
  const categories = result.category_scores || {}
  const checks = Array.isArray(result.passed_checks) ? result.passed_checks : []
  const findings = Array.isArray(result.actionable_findings)
    ? result.actionable_findings
    : []
  const repoName = analysis.full_name || metadata.full_name || 'GitHub repository'
  const githubUrl = metadata.html_url || analysis.url
  const score = analysis.score ?? result.total_score ?? 0
  const grade = analysis.grade ?? result.grade ?? '—'
  const lines = [
    `# RepoGuard Audit Report — ${repoName}`,
    '',
    `- **Repository:** [${repoName}](${githubUrl})`,
    `- **Score:** ${score}/100`,
    `- **Grade:** ${grade}`,
    `- **Stars:** ${metadata.stars ?? 0}`,
    `- **Forks:** ${metadata.forks ?? 0}`,
    `- **Language:** ${metadata.language || 'Not specified'}`,
    '',
    '## Executive Summary',
    '',
    executiveSummary || 'No executive summary was returned for this audit.',
    '',
    '## Category Scores',
    '',
    '| Category | Score |',
    '| --- | ---: |',
    `| Documentation | ${categories.documentation ?? 0}/40 |`,
    `| Reproducibility | ${categories.reproducibility ?? 0}/30 |`,
    `| Quality & Trust | ${categories.quality_trust ?? 0}/30 |`,
    '',
    '## Prioritized Fixes',
    '',
    ...(fixes.length ? fixes.map((fix) => `- ${fix}`) : ['- No prioritized fixes.']),
    '',
    '## Passed Checks',
    '',
    ...(checks.length ? checks.map((check) => `- ${check}`) : ['- No checks passed.']),
    '',
    '## Actionable Findings',
    '',
    ...(findings.length
      ? findings.map(
          (finding) =>
            `- **${finding.severity} · ${finding.category}: ${finding.title}** — ${finding.recommendation}`,
        )
      : ['- No actionable findings.']),
    '',
  ]

  downloadFile(
    `${safeFilename(repoName)}-audit.md`,
    lines.join('\n'),
    'text/markdown;charset=utf-8',
  )
}
