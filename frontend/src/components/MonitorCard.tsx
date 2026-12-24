import { useState } from 'react'
import { checkMonitor, deleteMonitor } from '../api'
import type { Check, Monitor } from '../types'

const BAR_COUNT = 20

function describeCheck(check: Check): string {
  const time = new Date(check.checked_at).toLocaleString()
  const status = check.is_up ? 'UP' : 'DOWN'
  const code = check.status_code ? `HTTP ${check.status_code}` : 'no response'
  const duration = check.response_time_ms === null ? '' : ` · ${check.response_time_ms} ms`
  return `${time} · ${status} · ${code}${duration}`
}

function CheckBars({ checks }: { checks: Check[] }) {
  const upCount = checks.filter((check) => check.is_up).length
  const emptyCount = BAR_COUNT - checks.length
  return (
    <div
      className="bars"
      role="img"
      aria-label={`Last ${checks.length} checks: ${upCount} up, ${checks.length - upCount} down`}
    >
      {Array.from({ length: emptyCount }, (_, index) => (
        <span key={`empty-${index}`} className="bar" />
      ))}
      {checks.map((check) => (
        <span
          key={check.id}
          className={check.is_up ? 'bar bar-up' : 'bar bar-down'}
          title={describeCheck(check)}
        />
      ))}
    </div>
  )
}

interface Props {
  monitor: Monitor
  onChanged: () => Promise<void>
}

export function MonitorCard({ monitor, onChanged }: Props) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function run(action: () => Promise<unknown>) {
    setBusy(true)
    setError('')
    try {
      await action()
      await onChanged()
    } catch (error) {
      setError(`That did not work. ${(error as Error).message}.`)
    } finally {
      setBusy(false)
    }
  }

  function handleDelete() {
    if (window.confirm(`Delete "${monitor.name}" and its history?`)) {
      run(() => deleteMonitor(monitor.id))
    }
  }

  const { last_response_time_ms: responseTime, uptime_24h: uptime } = monitor

  return (
    <li className="card">
      <div className="card-title">
        <h2>{monitor.name}</h2>
        <a href={monitor.url} target="_blank" rel="noreferrer">
          {monitor.url}
        </a>
      </div>
      <span className={`status status-${monitor.status.toLowerCase()}`}>{monitor.status}</span>

      <dl className="numbers">
        <div>
          <dt>Response</dt>
          <dd>{responseTime === null ? '–' : `${responseTime} ms`}</dd>
        </div>
        <div>
          <dt>Uptime 24 h</dt>
          <dd>{uptime === null ? '–' : `${uptime}%`}</dd>
        </div>
      </dl>

      <CheckBars checks={monitor.recent_checks} />

      <div className="actions">
        <button disabled={busy} onClick={() => run(() => checkMonitor(monitor.id))}>
          {busy ? 'Working…' : 'Check now'}
        </button>
        <button
          className="button-danger"
          disabled={busy}
          onClick={handleDelete}
          aria-label={`Delete ${monitor.name}`}
        >
          Delete
        </button>
      </div>
      {error && (
        <p className="card-error" role="alert">
          {error}
        </p>
      )}
    </li>
  )
}
