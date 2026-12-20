export type Host = { pid: number; startedAtUnixMs: number }
export type Operation = { name: string; percent: number | null }
/** One source an uplink holds: its root URI as the uplink names it, and how many files it has. */
export type Source = { uri: string; files: number }
/** An uplink the account can reach, and what it said when last asked: `checking` until it answers. */
export type Uplink =
  | { name: string; state: 'checking' }
  | { name: string; state: 'online'; sources: readonly Source[] }
  | { name: string; state: 'offline'; reason: string }

/** Keep only the credential mode. No account identifiers or links live in the view. */
export type Account = 'checking' | 'in' | 'key' | 'oidc' | 'instance' | 'out' | 'unknown'
export type View = {
  account: Account
  failed: number
  starting: boolean
  /** `unknown` until the monitor says anything. */
  connection: 'unknown' | 'waiting' | 'connected' | 'lost'
  /** The last host seen, kept across a lost connection so a restart can be told from a reconnect. */
  host: Host | null
  /** The named work the display shows, in a new user's words; null while settled or while the host does its own housekeeping. */
  operation: Operation | null
  /** When named work was first seen in the current unsettled stretch. */
  busySinceMs: number | null
  /** The host's release, from its greeting. */
  version: string | null
  /** How many files the host last said are indexed. It says so only while it works, so a host that was settled on arrival has not said. */
  files: number | null
  /** The uplinks the signed-in account can reach, asked of `rql uplinks` once per host and again when the pane is opened; null until it answers. */
  uplinks: readonly Uplink[] | null
  /** The RepoQL tool whose call has been in flight long enough to explain. */
  slowTool: string | null
}

declare module 'claude-code' {
  interface PluginState {
    'repoql': {
      view: View
    }
  }
}
