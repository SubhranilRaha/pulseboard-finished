import type { Check, Monitor, Version } from './types'

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, options)
  if (!response.ok) {
    throw new Error(`The API answered with status ${response.status}`)
  }
  // 204 No Content has no body to parse.
  return response.status === 204 ? (undefined as T) : response.json()
}

export const getVersion = () => request<Version>('/version')

export const getMonitors = () => request<Monitor[]>('/monitors')

export const createMonitor = (name: string, url: string) =>
  request<Monitor>('/monitors', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, url }),
  })

export const deleteMonitor = (id: number) => request<void>(`/monitors/${id}`, { method: 'DELETE' })

export const checkMonitor = (id: number) =>
  request<Check>(`/monitors/${id}/check`, { method: 'POST' })
