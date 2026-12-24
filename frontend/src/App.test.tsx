import { fireEvent, render, screen } from '@testing-library/react'
import { beforeEach, expect, test, vi } from 'vitest'
import * as api from './api'
import App from './App'
import type { Monitor } from './types'

vi.mock('./api')

const monitor: Monitor = {
  id: 1,
  name: 'Example',
  url: 'https://example.com/',
  created_at: '2026-01-01T12:00:00Z',
  status: 'DOWN',
  last_response_time_ms: 123,
  uptime_24h: 50,
  recent_checks: [
    { id: 1, checked_at: '2026-01-01T12:00:00Z', is_up: true, status_code: 200, response_time_ms: 99 },
    { id: 2, checked_at: '2026-01-01T12:01:00Z', is_up: false, status_code: 500, response_time_ms: 123 },
  ],
}

beforeEach(() => {
  vi.resetAllMocks()
  vi.mocked(api.getMonitors).mockResolvedValue([])
  vi.mocked(api.getVersion).mockResolvedValue({
    version: '1.2.3',
    git_sha: 'abc1234',
    environment: 'test',
  })
})

test('shows loading, then the empty state and the version', async () => {
  render(<App />)

  expect(screen.getByText('Loading monitors…')).toBeInTheDocument()
  expect(await screen.findByText('No monitors yet')).toBeInTheDocument()
  expect(screen.getByText('PulseBoard 1.2.3 · commit abc1234 · test')).toBeInTheDocument()
})

test('shows an error when the API cannot be reached', async () => {
  vi.mocked(api.getMonitors).mockRejectedValue(new Error('offline'))

  render(<App />)

  expect(await screen.findByRole('alert')).toHaveTextContent('Cannot reach the PulseBoard API')
})

test('shows status, response time, uptime and recent checks', async () => {
  vi.mocked(api.getMonitors).mockResolvedValue([monitor])

  render(<App />)

  expect(await screen.findByText('DOWN')).toBeInTheDocument()
  expect(screen.getByText('123 ms')).toBeInTheDocument()
  expect(screen.getByText('50%')).toBeInTheDocument()
  expect(screen.getByRole('img', { name: 'Last 2 checks: 1 up, 1 down' })).toBeInTheDocument()
})

test('adds a monitor and checks it straight away', async () => {
  vi.mocked(api.createMonitor).mockResolvedValue(monitor)
  render(<App />)
  await screen.findByText('No monitors yet')
  vi.mocked(api.getMonitors).mockResolvedValue([monitor])

  fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Example' } })
  fireEvent.change(screen.getByLabelText('URL'), { target: { value: 'https://example.com' } })
  fireEvent.click(screen.getByRole('button', { name: 'Add monitor' }))

  expect(await screen.findByRole('heading', { name: 'Example' })).toBeInTheDocument()
  expect(api.createMonitor).toHaveBeenCalledWith('Example', 'https://example.com')
  await vi.waitFor(() => expect(api.checkMonitor).toHaveBeenCalledWith(monitor.id))
})
