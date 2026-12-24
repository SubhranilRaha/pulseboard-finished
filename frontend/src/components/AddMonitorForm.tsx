import { useState } from 'react'
import type { SubmitEvent } from 'react'
import { checkMonitor, createMonitor } from '../api'

export function AddMonitorForm({ onAdded }: { onAdded: () => Promise<void> }) {
  const [name, setName] = useState('')
  const [url, setUrl] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  async function handleSubmit(event: SubmitEvent) {
    event.preventDefault()
    setSaving(true)
    setError('')
    try {
      const monitor = await createMonitor(name, url)
      setName('')
      setUrl('')
      await onAdded()
      // Check it now, so that nobody has to wait for the next scheduled round.
      await checkMonitor(monitor.id)
      await onAdded()
    } catch (error) {
      setError(`Could not add or check the monitor. ${(error as Error).message}.`)
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="add-form" onSubmit={handleSubmit}>
      <label>
        Name
        <input
          value={name}
          onChange={(event) => setName(event.target.value)}
          placeholder="My website"
          maxLength={100}
          required
        />
      </label>
      <label>
        URL
        <input
          type="url"
          value={url}
          onChange={(event) => setUrl(event.target.value)}
          placeholder="https://example.com"
          pattern="[Hh][Tt][Tt][Pp][Ss]?://.+"
          title="Start with http:// or https://"
          required
        />
      </label>
      <button className="button-primary" disabled={saving}>
        {saving ? 'Adding…' : 'Add monitor'}
      </button>
      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
    </form>
  )
}
