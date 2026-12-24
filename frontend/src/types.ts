export interface Check {
  id: number
  checked_at: string
  is_up: boolean
  status_code: number | null
  response_time_ms: number | null
}

export interface Monitor {
  id: number
  name: string
  url: string
  created_at: string
  status: 'UP' | 'DOWN' | 'PENDING'
  last_response_time_ms: number | null
  uptime_24h: number | null
  recent_checks: Check[] // oldest first
}

export interface Version {
  version: string
  git_sha: string
  environment: string
}
