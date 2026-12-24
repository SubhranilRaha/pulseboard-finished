import type { Version } from '../types'

export function Footer({ version }: { version: Version | null }) {
  return (
    <footer className="footer">
      {version
        ? `PulseBoard ${version.version} · commit ${version.git_sha} · ${version.environment}`
        : 'PulseBoard'}
    </footer>
  )
}
