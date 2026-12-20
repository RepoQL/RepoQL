// A compact caption is possible only when Claude supplied the group's actual
// output. Re-reading a caller graph to draw an old transcript would be both
// slow and misleading. Never inspect the contents of arbitrary source files.
type Call = {
  tool: string
  input: unknown
  output?: unknown
  isErrored: boolean
  isInterrupted: boolean
  isRunning: boolean
}
type Group = { calls: readonly Call[]; isActive: boolean; isExpanded: boolean; isCallsOnly?: boolean }
type Finding = { priority: number; text: string; caution?: boolean }

const readOnly = /^mcp__(?:plugin_repoql(?:-uplink)?_)?(?:repoql(?:-uplink)?|rql)__(read|explore|query|explain|discover_vocabulary)$/i

function content(output: unknown): string | null {
  if (typeof output === 'string') return output.slice(0, 16384)
  const box = output as { content?: unknown; isError?: boolean } | undefined
  if (box?.isError) return null
  const blocks = Array.isArray(output) ? output : box?.content
  if (!Array.isArray(blocks) || blocks.length !== 1 || blocks[0]?.type !== 'text') return null
  return typeof blocks[0].text === 'string' ? blocks[0].text.slice(0, 16384) : null
}

function finding(glob: string, result: string): Finding | null {
  const source = result.replace(/\r\n/g, '\n')
  if (/=>\s*(?:callers|usages)\b/i.test(glob)) {
    const counts = /^\[(\d+) resolved · (\d+) external · (\d+) name-level · /m.exec(source)
    if (!counts) return null
    const subset = /^Showing (\d+) of (\d+) sites\./m.exec(source)
    if (subset) return {priority: 4, text: subset[1] + ' of ' + subset[2] + ' sites shown', caution: true}
    if (Number(counts[3]) || /^Not proven complete:/m.test(source)) {
      return {priority: 4, text: 'Caller coverage uncertain', caution: true}
    }
    if (!Number(counts[1])) return null
    const band = source.split(/^Resolved references\n/m)[1]?.split(/^(?:External references|Name-level references|\[\d+ resolved)/m)[0]
    let symbol = ''
    let first: Finding | null = null
    for (const line of (band ?? '').split('\n')) {
      if (line.startsWith('to ')) symbol = /[&#]symbol=([\w.+-]+)$/.exec(line)?.[1]?.split('.').pop() ?? ''
      const site = /^  (file:\/\/\/|github:\/\/([\w.-]+\/[\w.-]+)\/)([\w./+-]+)#line=(\d+)(?:\s|$)/.exec(line)
      if (!site || !symbol) continue
      const where = site[3]!.split('/').pop() + ':' + site[4] + ' → ' + symbol
      if (site[2]) return {priority: 3, text: site[2] + ' · ' + where}
      first ??= {priority: 2, text: where}
    }
    return first
  }
  if (/=>\s*concepts\b/i.test(glob)) {
    const first = /^concept:\/\/\/rule\/(?:[\w.-]+\/)*([A-Za-z0-9]+)\.md \(/m.exec(source)
    if (first) return {priority: 1, text: 'Rule · ' + first[1]!.replace(/([a-z])([A-Z])/g, '$1 $2')}
  }
  return null
}

export function caption(group: Group): Finding | null {
  if (group.isActive || group.isExpanded || group.isCallsOnly !== true || !group.calls.length || group.calls.length > 32) return null
  let best: Finding | null = null
  for (const call of group.calls) {
    const tool = readOnly.exec(call.tool)?.[1]
    if (!tool || call.isErrored || call.isRunning || call.isInterrupted) return null
    const text = content(call.output)
    if (!text) return null
    if (tool !== 'read') continue
    const uri = (call.input as {uriGlob?: unknown} | null)?.uriGlob
    if (typeof uri !== 'string') return null
    const current = finding(uri.slice(0, 2048), text)
    if (current && (!best || current.priority > best.priority)) best = current
  }
  return best
}
