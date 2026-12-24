import { useCallback, useEffect, useState } from 'react'
import { getMonitors, getVersion } from './api'
import { AddMonitorForm } from './components/AddMonitorForm'
import { Footer } from './components/Footer'
import { MonitorCard } from './components/MonitorCard'
import type { Monitor, Version } from './types'

const REFRESH_MS = 10_000

export default function App() {
  const [monitors, setMonitors] = useState<Monitor[] | null>(null) // null = still loading
  const [version, setVersion] = useState<Version | null>(null)
  const [failed, setFailed] = useState(false)

  const refresh = useCallback(async () => {
    try {
      const [newMonitors, newVersion] = await Promise.all([getMonitors(), getVersion()])
      setMonitors(newMonitors)
      setVersion(newVersion)
      setFailed(false)
    } catch {
      setFailed(true)
    }
  }, [])

  useEffect(() => {
    const firstLoad = setTimeout(refresh, 0)
    const timer = setInterval(refresh, REFRESH_MS)
    return () => {
      clearTimeout(firstLoad)
      clearInterval(timer)
    }
  }, [refresh])

  const downCount = monitors?.filter((monitor) => monitor.status === 'DOWN').length ?? 0

  return (
    <div className="page">
      <header className="header">
        <h1>
          <img src="/favicon.svg" alt="" width="32" height="32" /> PulseBoard
        </h1>
        {monitors && monitors.length > 0 && (
          <p className={downCount > 0 ? 'summary summary-down' : 'summary'}>
            {downCount > 0 ? `${downCount} of ${monitors.length} down` : 'No monitors down'}
          </p>
        )}
      </header>

      <main>
        <AddMonitorForm onAdded={refresh} />

        {failed && (
          <p className="message message-error" role="alert">
            Cannot reach the PulseBoard API. Trying again every 10 seconds.
          </p>
        )}

        {!monitors && !failed && <p className="message">Loading monitors…</p>}

        {monitors?.length === 0 && (
          <div className="message">
            <h2>No monitors yet</h2>
            <p>Add your first website above to start checking it.</p>
          </div>
        )}

        {monitors && monitors.length > 0 && (
          <ul className="monitors">
            {monitors.map((monitor) => (
              <MonitorCard key={monitor.id} monitor={monitor} onChanged={refresh} />
            ))}
          </ul>
        )}
      </main>

      <Footer version={version} />
    </div>
  )
}
