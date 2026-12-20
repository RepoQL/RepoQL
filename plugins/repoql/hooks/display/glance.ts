import type { Account, Uplink, View } from '../../types'
import { parse } from './stream'

export const SEA = '#2dd4bf'
export const MUTED = '#89a6a0'
export const WARN = '#f4dc7c'
export const LOST = '#e5534b'

/** A failed probe is not a logout. Keep identity, account IDs and tokens out of the UI state. */
export function hostAccount(stdout: string, pid: number): Account {
  const data = parse(stdout)
  const host = data?.host as { pid?: number } | undefined
  const account = data?.account as { reported?: boolean; available?: boolean; authenticated?: boolean; method?: string } | undefined
  if (host?.pid !== pid || !account?.reported || !account.available) return 'unknown'
  if (account.authenticated === false) return 'out'
  if (account.authenticated !== true) return 'unknown'
  return account.method === 'apiKey' ? 'key' : account.method === 'ciOidc' ? 'oidc' : account.method === 'instanceCredential' ? 'instance' : 'in'
}

/** Without a host, only an explicit identity check can distinguish a login from a missing one. */
export function localAccount(stdout: string): Account {
  const data = parse(stdout)
  if (data?.authenticated === true) {
    const method = String(data.accessMethod ?? '')
    return /api.?key/i.test(method) ? 'key' : /oidc/i.test(method) ? 'oidc' : 'in'
  }
  const material = data?.material as {sessionPresent?: boolean; oidcEnvironmentAvailable?: boolean; apiKeyMasked?: string | null} | undefined
  return data?.authenticated === false && material?.sessionPresent === false && material.oidcEnvironmentAvailable === false && !material.apiKeyMasked
    ? 'out' : 'unknown'
}

export const accountText = (a: Account) => ({
  checking: 'Checking login', in: 'Signed in', key: 'API key', oidc: 'OIDC', instance: 'Instance', out: 'Signed out', unknown: 'Login unknown',
})[a]

export function links(list: readonly Uplink[] | null, account: Account) {
  if (account === 'out') return 'Uplinks off'
  if (list === null) return 'Uplinks ?'
  if (list.length === 0) return 'No uplinks'
  // An unanswered probe is still in flight. Don't flash a false outage on refresh.
  const warning = list.some(item => item.state === 'offline') ? '⚠ ' : ''
  if (list.some(item => item.state === 'checking')) return warning + 'Uplinks…'
  const online = list.filter(item => item.state === 'online').length
  return warning + online + '/' + list.length + (list.length === 1 ? ' uplink' : ' uplinks')
}

export function stateOf(view: View, active: string | null) {
  if (view.connection === 'lost') return { text: 'Disconnected', color: LOST }
  if (view.connection === 'waiting') return { text: 'No host', color: MUTED }
  if (view.connection === 'unknown') return { text: 'Connecting', color: MUTED }
  const op = view.operation
  if (op) {
    const name = op.name === 'indexing this repository' ? 'Indexing'
      : op.name.replace(/^importing (?:github:\/\/)?/, 'Importing ').replace(/[\u0000-\u001f\u007f-\u009f]/g, '')
    const at = op.percent === null ? '' : ' ' + op.percent + '%'
    return { text: name + at, color: SEA }
  }
  if (active) return { text: active, color: SEA }
  if (view.failed) return {text: view.failed + ' failed ' + (view.failed === 1 ? 'file' : 'files'), color: WARN}
  return {text: view.starting ? 'Starting' : 'Ready', color: view.starting ? MUTED : SEA}
}

export function action(tool: string) {
  const name = tool.split('__').pop()?.toLowerCase() ?? ''
  const verbs: Record<string, string> = {
    read: 'Reading', explore: 'Searching', query: 'Querying', explain: 'Explaining',
    discover_vocabulary: 'Looking up terms', import: 'Importing', execute: 'Running script',
    capture_concept: 'Saving concept', capture_vocabulary: 'Saving term', watch: 'Watching',
  }
  return Object.prototype.hasOwnProperty.call(verbs, name) ? verbs[name]! : 'Working'
}

/** Protect the percentage and the action when the name has to give up space. */
export function compact(text: string, room: number) {
  if (text.length <= room) return text
  const suffix = / \d+%$/.exec(text)?.[0] ?? ''
  return text.slice(0, Math.max(3, room - suffix.length - 1)).trimEnd() + '…' + suffix
}
