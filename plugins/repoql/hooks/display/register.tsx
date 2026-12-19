import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { Account, Uplink, View } from '../../types'
import { H, RING_W, UPLINK_W, badge, ring, uplinkMark } from './marks'
import { CARD_W, HERO_H, NOW_H, SOURCES_SHOWN, hero, nowCard, quietCard, uplinkCard, usageCard } from './pane'
import { INITIAL, SOURCES_SQL, offline, parse, reason, sourceRows, status, step, sourcesOf, uplinkNames, uplinkState } from './stream'
import { accountText, action, compact, hostAccount, links, localAccount, MUTED, SEA, stateOf, WARN } from './glance'
import { caption } from './folded'
import { UsageMeter, breakdown, credits, usageLabel, usageLines } from './usage'

// A display for the host's own stream: one `rql monitor` child per session.
// Account and uplink checks run outside rendering. No model context is changed.
const REPOQL_TOOL = /^mcp__(.*repoql.*|rql)__/i
const MONITOR = ['rql', 'monitor', '--jsonl', '--progress', '--progress-interval', '5s']
const SLOW_CALL_MS = 10_000
const RETRY_MS = 60_000
const PANE = 'repoql-status'
/** The most uplinks that get an eye and a card each; past this the band counts them and the pane shortens those not online. */
const UPLINKS_SHOWN = 5
const hoverScope = (name: string) => `repoql-uplink:${name}`.slice(0, 64)

const view = atom({ plugin: 'repoql', key: 'view' } as const, INITIAL)

let isMonitoring = false
let retryAtMs = 0
let canDraw = false
let linkedHost: string | null = null
let isDiscovering = false
const slow: string[] = []

const hostKey = (now: View) => (now.host === null ? null : `${now.host.pid}:${now.host.startedAtUnixMs}`)

const active: {name: string}[] = []
let checkId = 0
let lastCheck = 0
const RECHECK_MS = 5 * 60_000
const USAGE_PANE = 'repoql-usage'
const meter = new UsageMeter()

async function refreshUsage($: EngineInterface, details = false) {
  const now = await $.clock.now()
  await meter.refresh(now, details, args => $.process.run(args, {timeoutMs: 18_000}), () => $.ui.invalidate('ui.render'))
}

/** Prefer the host's local report. If it is asleep, check the CLI identity
 * once instead. Neither command starts a host. Never log identity data. */
async function checkAccount($: EngineInterface, now: View) {
  const id = ++checkId
  const pid = now.connection === 'connected' ? now.host?.pid : undefined
  let account: Account = 'unknown'
  let scope = ''
  try {
    lastCheck = await $.clock.now()
    const argv = pid ? ['rql', 'host', 'status', '--json'] : ['rql', 'account', 'whoami', '--json']
    const {stdout} = await $.process.run(argv, {timeoutMs: 12_000})
    account = pid ? hostAccount(stdout, pid) : localAccount(stdout)
    if (account === 'in') {
      const report = parse(stdout)
      const login = (pid ? report?.account : report) as {email?: string; organizationId?: string}
      scope = JSON.stringify([login?.email, login?.organizationId])
    }
  } catch {
    $.ui.log('RepoQL account check unavailable', {to: 'debug'})
  }
  if (id !== checkId) return
  await update($, view, current => id !== checkId || current.connection !== now.connection || hostKey(current) !== hostKey(now)
    ? current : {...current, account, uplinks: account === 'out' ? [] : current.uplinks})
  if (id !== checkId) return
  if (account === 'in') {
    meter.identify(scope)
    void refreshUsage($)
  } else meter.clear()
  if (!pid && id === checkId && account === 'in' && now.uplinks === null) void discover($)
}

/** Asks one uplink what it holds; an uplink that does not answer says why, in a few words. */
async function probe($: EngineInterface, name: string): Promise<Uplink> {
  try {
    const { exitCode, stdout, stderr } = await $.process.run(['rql', 'query', '--uplink', name, SOURCES_SQL], { timeoutMs: 20_000 })
    const sources = exitCode === 0 ? sourcesOf(stdout) : null

    return sources === null ? { name, state: 'offline', reason: offline(`${stdout}\n${stderr}`) } : { name, state: 'online', sources }
  } catch (error) {
    $.ui.log(`rql query --uplink ${name} did not run: ${String(error)}`, { to: 'debug' })

    return { name, state: 'offline', reason: offline('') }
  }
}

/**
 * Asks which uplinks the account can reach, then what each holds. Uplinks
 * belong to the account, not the host: an uplink keeps what it last said
 * until it answers again, and a failed discovery leaves connectivity unknown.
 */
async function discover($: EngineInterface) {
  if (isDiscovering) {
    return
  }

  isDiscovering = true

  try {
    const { exitCode, stdout } = await $.process.run(['rql', 'uplinks'], { timeoutMs: 15_000 })
    const names = exitCode === 0 ? uplinkNames(stdout) : null

    if (names === null) {
      await update($, view, was => ({...was, uplinks: null}))
      return
    }

    await update($, view, (was): View => ({
      ...was,
      uplinks: names.map(name => ({ name, state: 'checking' })),
    }))
    // Keep many uplinks from spawning a process apiece at once.
    const queue = names.slice()
    await Promise.all(
      Array.from({length: Math.min(3, queue.length)}, async () => {
        while (queue.length) {
          const name = queue.shift()!
          const said = await probe($, name)

          await update($, view, (was): View => ({ ...was, uplinks: was.uplinks?.map(each => (each.name === name ? said : each)) ?? null }))
        }
      }),
    )
  } catch (error) {
    await update($, view, was => ({...was, uplinks: null}))
    $.ui.log('RepoQL uplinks unavailable', {to: 'debug'})
  } finally {
    isDiscovering = false
  }
}

async function take($: EngineInterface, text: string) {
  const record = parse(text)

  if (record === null) {
    return
  }

  const was = await read($, view)
  const { view: now, notice } = step(was, record, await $.clock.now())

  if (now !== was) {
    const key = hostKey(now)

    const connected = now.connection === 'connected'
    const changed = was.connection !== now.connection || hostKey(was) !== key
    await update($, view, current => ({
      ...now,
      account: changed ? 'checking' : current.account,
      slowTool: current.slowTool,
      uplinks: changed ? null : current.uplinks,
    }))
    if (changed) {
      meter.clear()
      void checkAccount($, now)
    }
    if (!connected) {
      linkedHost = null
    } else if (key !== null && key !== linkedHost) {
      linkedHost = key
      void discover($)
    }
  }

  if (notice !== null) {
    $.ui.toast(notice)
  }
}

/** Runs the child for as long as it lives. A child that exits is tried again after a minute, or after the next RepoQL call. */
async function monitor($: EngineInterface) {
  if (!canDraw || isMonitoring || (await $.clock.now()) < retryAtMs) {
    return
  }

  isMonitoring = true
  let tail = ''

  try {
    await update($, view, was => ({ ...was, slowTool: slow[0] ?? null }))

    for await (const { stream, text } of $.process.spawn({ argv: MONITOR })) {
      if (stream === 'stdout') {
        const lines = (tail + text).split('\n')
        tail = lines.pop() ?? ''

        for (const each of lines) {
          await take($, each)
        }
      }
    }
  } catch (error) {
    $.ui.log(`rql monitor did not run: ${String(error)}`, { to: 'debug' })
  }

  retryAtMs = (await $.clock.now()) + RETRY_MS
  isMonitoring = false
  meter.clear()
  linkedHost = null
  await update($, view, (was): View => ({ ...was, connection: 'lost', operation: null, busySinceMs: null, account: 'unknown', uplinks: null }))
}

/** Opens the host's live dashboard in the browser; `rql dashboard` knows the port and the secret. */
async function openDashboard($: EngineInterface) {
  const now = await read($, view)
  if (now.connection !== 'connected') {
    $.ui.toast('The dashboard needs a running host. Run rql serve.')
    return
  }
  try {
    const result = await $.process.run(['rql', 'dashboard'], {timeoutMs: 15_000})
    if (result.exitCode === 0) return
  } catch {
    $.ui.log('rql dashboard did not run', {to: 'debug'})
  }
  $.ui.toast('Could not open the dashboard. Try rql dashboard.')
}

/** Opens the status pane, or shows it when it is already open, and asks the uplinks again so the pane is current. */
async function openDetails($: EngineInterface) {
  void checkAccount($, await read($, view))
  void discover($)

  try {
    await $.ui.open({ id: PANE, title: 'RepoQL', focus: true, closeOnEscape: true, columns: 48, rows: 12 })
  } catch (error) {
    $.ui.log(`the RepoQL status pane did not open: ${String(error)}`, { to: 'debug' })
  }
}

async function refreshIfDue($: EngineInterface) {
  const time = await $.clock.now()
  if (time - lastCheck < RECHECK_MS) return
  lastCheck = time
  const current = await read($, view)
  await checkAccount($, current)
  // Recheck automatically only when a connection failed. A click always
  // refreshes the entire source list, including healthy uplinks.
  if (current.connection === 'connected' && current.uplinks === null) void discover($)
}

async function showSlow($: EngineInterface) {
  await update($, view, was => ({ ...was, slowTool: slow[0] ?? null }))
}

export const register: Register = (on, options) => {
  if (options.display === false) {
    return
  }

  // The child starts only once something can draw: a terminal at start, or a
  // surface that attaches later. Under `claude -p` and the SDK nothing runs.
  on('session.start', async ($, e, next) => {
    const started = await next(e)

    // A reload starts the module again with no surface named, though one is still attached.
    if (e.surface !== null || (await $.session.surfaces()).length > 0) {
      canDraw = true
      await $.command.register({name: 'repoql-status', description: 'See RepoQL activity, sign-in, uplinks and dashboard'})
      void monitor($)
    }

    return started
  })

  on('command.run', {command: 'repoql-status'}, async $ => {
    await openDetails($)
    return {}
  })

  on('session.attach', async ($, e, next) => {
    const attached = await next(e)
    canDraw = true
    void monitor($)

    return attached
  })

  on('turn.start', async ($, e, next) => {
    if (!e.agentId && canDraw) void refreshIfDue($)
    return next(e)
  })

  on('tool.call', { tool: REPOQL_TOOL }, async ($, e, next) => {
    if (!canDraw) return next(e)
    const work = {name: action(String(e.tool))}
    const visible = $.clock.after(350, () => {
      active.push(work)
      $.ui.invalidate('ui.render')
    })
    const name = String(e.tool).split('__').pop() ?? 'tool'
    const timer = $.clock.after(SLOW_CALL_MS, () => {
      slow.push(name)
      void showSlow($)
    })

    try {
      return await next(e)
    } finally {
      visible.cancel()
      const index = active.indexOf(work)
      if (index >= 0) {
        active.splice(index, 1)
        $.ui.invalidate('ui.render')
      }
      timer.cancel()
      const at = slow.indexOf(name)

      if (at >= 0) {
        slow.splice(at, 1)
        void showSlow($)
      }

      retryAtMs = 0
      void monitor($)
      void refreshIfDue($)
    }
  }).catch(($, e, next) => next(e))

  on('ui.render', { component: 'Spinner' }, async ($, e, next) => {
    const why = reason(await read($, view))

    return why === null ? next(e) : next({ ...e, props: { ...e.props, suffix: `${e.props.suffix} ${why}` } })
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (e.props.hasSurvey) return next(e)
    const now = await read($, view)
    const { Box, Text, Button, ...rest } = $.ui.resolve(e)
    const Svg = (rest as { Svg?: any }).Svg
    const desktop = e.surface !== 'terminal' && Svg
    const shown = stateOf(now, active[0]?.name ?? now.slowTool)
    const connected = now.connection === 'connected'
    const pct = now.operation?.percent
    const badgeArt = badge(connected, true)
    const list = now.account === 'out' ? [] : now.uplinks
    const count = links(list, now.account)
    const width = e.props.bodyColumns || 80
    const usage = now.account === 'in' ? meter.current(await $.clock.now()) : null
    const eyes = desktop && width >= (usage ? 112 : 90) && list && list.length <= UPLINKS_SHOWN ? list : []
    const login = accountText(now.account)
    const tight = width < (usage ? 75 : 54)
    const credit = usage ? usageLabel(usage, width < 96) : ''
    const creditButton = usage && <Button key="usage" label={credit} onPress={async () => {
      void refreshUsage($, true)
      await $.ui.open({id: USAGE_PANE, title: 'RepoQL usage', focus: true, closeOnEscape: true, columns: 55, rows: 15})
    }} />
    const reserve = credit ? credit.length + 5 : 0
    const activity = compact(shown.text, Math.max(10, Math.min(36, width - (tight ? 9 : 53) - reserve - eyes.length * 3)))
    const pending = now.account === 'checking' || now.account === 'unknown'
    const title = tight || pending ? '' : now.account === 'out' ? '○ ' : '✓ '
    const mark = desktop && pct != null
      ? <Svg source={ring(pct)} alt={'rql ' + pct + '%'} width={RING_W} height={H} />
      : desktop
        ? <Svg source={badgeArt.source} alt={connected ? 'rql' : 'rql offline'} width={badgeArt.width} height={H} isInteractive={connected} />
        : <Text bold color={shown.color}>{connected ? '◉ rql' : '○ rql'}</Text>

    return (
      <Box flexDirection={tight ? 'column' : 'row'} justifyContent="space-between" width="100%">
        <Box alignItems="center" gap={1}>
          {mark}
          <Text color={shown.color} wrap="truncate-end">{desktop && pct != null && pct < 100 ? activity.replace(/ \d+%$/, '') : activity}</Text>
          {tight && creditButton}
        </Box>
        {eyes.map(each => (
          <Box key={'label:' + each.name} display="none" hover={{scope: hoverScope(each.name), display:'flex'}}>
            <Text dimColor wrap="truncate-end">{each.name + ' · ' + uplinkState(each)}</Text>
          </Box>
        ))}
        <Box alignItems="center" gap={1}>
          <Text color={now.account === 'out' ? WARN : pending ? MUTED : SEA}>{title + login}</Text>
          {!tight && creditButton}
          {eyes.map(each => (
            <Box key={'uplink:' + each.name} hover={{scope: hoverScope(each.name)}}>
              <Svg source={uplinkMark(each.state === 'online')} alt={'uplink ' + each.name + ' · ' + uplinkState(each)} width={UPLINK_W} height={H} />
            </Box>
          ))}
          <Button key="details" label={count} onPress={() => openDetails($)} />
          <Button key="dashboard" label={tight ? 'Dash' : 'Dashboard'} onPress={() => openDashboard($)} />
        </Box>
      </Box>
    )
  })

  // Render only a finished RepoQL-only group. The first press unfolds Claude's
  // original rows. Expanded, mixed and interrupted groups stay entirely native.
  let revealed: string | undefined
  on('ui.render', {component: 'ToolGroup'}, async ($, e, next) => {
    const group = e.props
    const first = group.calls[0]?.tool_use_id
    if (!first || group.isExpanded) return next(e)
    const result = caption(group)
    if (!result) return next(e)
    if (first === revealed) return next({...e, props: {...group, isExpanded: true}})
    const {Box, Text, Button} = $.ui.resolve(e)
    const count = group.calls.length
    return <Box gap={1} alignItems="center">
      <Text color={result.caution ? WARN : SEA} bold>RepoQL</Text>
      <Text wrap="truncate-end">{result.text}</Text>
      <Button key="show" label={'Show ' + count + (count === 1 ? ' call' : ' calls')} onPress={() => {
        revealed = first
        $.ui.invalidate('ui.render')
      }} />
    </Box>
  })

  on('ui.render', { component: 'Pane', requestId: USAGE_PANE }, async ($, e) => {
    const { Box, Text, ...rest } = $.ui.resolve(e)
    const Svg = (rest as { Svg?: any }).Svg
    const now = await read($, view)
    const usage = now.account === 'in' ? meter.current(await $.clock.now()) : null
    if (!usage) return <Text dimColor>Usage unavailable</Text>
    if (Svg && e.surface !== 'terminal') {
      const info = usageCard(usage, meter.busy)
      return <Box justifyContent="center" width="100%">
        <Svg source={info.source} alt={info.alt} width={CARD_W} height={info.height} />
      </Box>
    }
    const {header, detail, caption, footer} = usageLines(usage, meter.busy)
    const rows = breakdown(usage)
    return <Box flexDirection="column">
      <Text bold color={SEA}>{header}</Text>
      <Text>{detail}</Text>
      <Text bold>{caption}</Text>
      {rows.map(row => <Box key={row.name} justifyContent="space-between">
        <Text>{row.name}</Text><Text>{credits(row.value)}</Text>
      </Box>)}
      {usage.today && !rows.length && <Text dimColor>No usage reported yet</Text>}
      <Text dimColor>{footer}</Text>
    </Box>
  })

  // The pane and prompt row share one snapshot.
  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const now = await read($, view)
    const { state, fact, release, isAwake } = status(now)
    const said = [fact, release].filter(each => each !== '').join(' · ')
    const work = now.operation
    const doing = work === null ? null : work.percent === null ? work.name : `${work.name} ${work.percent}%`
    const uplinks = now.account === 'out' ? [] : (now.uplinks ?? [])
    const isCrowded = uplinks.length > UPLINKS_SHOWN
    const quiet = isCrowded ? uplinks.filter(each => each.state !== 'online') : []
    const carded = isCrowded ? uplinks.filter(each => each.state === 'online') : uplinks
    const shortened = quiet.length > 0 ? quietCard(quiet) : null
    const { Box, Button, Text, ...rest } = $.ui.resolve(e)
    const Svg = (rest as { Svg?: any }).Svg

    if (e.surface === 'terminal' || !Svg) {
      return <Box flexDirection="column">
        <Text color={SEA} bold>{'RepoQL · ' + (doing ?? state)}</Text>
        {said && <Text dimColor>{said}</Text>}
        <Text>{accountText(now.account) + '  ·  ' + links(now.uplinks, now.account)}</Text>
        {now.account === 'out' && <Text color={WARN}>rql account login</Text>}
        {uplinks.map(each =>
          <Text key={each.name} color={each.state === 'online' ? SEA : WARN}>{each.name + ' · ' + uplinkState(each)}</Text>
        )}
        {isAwake && <Button key="dashboard" label="Dashboard" onPress={() => openDashboard($)} />}
      </Box>
    }

    // One column, centred in the pane. The head changes only with the host's
    // state, so it is a frame and its eye and network move; the work card
    // changes with every percentage, so it is a plain image and does not flash.
    return (
      <Box flexDirection="column" alignItems="center" width="100%">
        <Box flexDirection="column" gap={1}>
          <Svg source={hero(state, fact, release, isAwake)} alt={said === '' ? `RepoQL: ${state}` : `RepoQL: ${state}. ${said}`} width={CARD_W} height={HERO_H} isInteractive={isAwake} />
          {work !== null && <Svg source={nowCard(work.name, work.percent)} alt={doing} width={CARD_W} height={NOW_H} />}
          {carded.map(each => {
            const drawn = uplinkCard(each)
            const rows = each.state === 'online' ? sourceRows(each.sources, SOURCES_SHOWN) : []
            const said = [`${each.name}: ${uplinkState(each)}`, ...rows.map(row => `${row.label} ${row.files} files`)].join('. ')

            return <Svg key={`uplink:${each.name}`} source={drawn.source} alt={said} width={CARD_W} height={drawn.height} />
          })}
          {shortened !== null && (
            <Svg
              key="uplinks:quiet"
              source={shortened.source}
              alt={`Not online: ${quiet.map(each => `${each.name}, ${uplinkState(each)}`).join('; ')}`}
              width={CARD_W}
              height={shortened.height}
            />
          )}
          {isAwake && (
            <Box justifyContent="center" marginTop={1}>
              <Button key="dashboard" label="Open dashboard" onPress={() => openDashboard($)} />
            </Box>
          )}
        </Box>
      </Box>
    )
  })
}
