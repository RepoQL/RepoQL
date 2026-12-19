import { expect, mock, test } from 'claude-code/testing'

// Synthetic monitor and CLI responses share the same mock host.
const host = { type: 'host.signal', host_pid: 1, host_started_at_unix_ms: 0 }
const HELLO = JSON.stringify({ ...host, signal: 'hello', version: '0.0.0-test' }) + '\n'
const IMPORT = JSON.stringify({
  ...host, signal: 'progress', operation: 'import:github.com/example/demo',
  operation_total: 4, operation_done: 3, registry_total: 1001, registry_complete: 1000,
}) + '\n'

for (const surface of ['terminal','desktop','vscode'] as const) {
  test(surface + ' · one monitor drives the live row and its Dashboard button', {timeoutMs:30000}, async ($, on) => {
    mock.clock(on)
    let exit = () => {}
    const exited = new Promise<void>(resolve => { exit = resolve })
    const commands: string[] = []
    let monitors = 0
    on('process.spawn', async function* (_$, e) {
      monitors++
      expect(e.argv[1]).toBe('monitor')
      yield {stream: 'stdout', text: IMPORT.slice(0,40)}
      yield {stream: 'stdout', text: IMPORT.slice(40)}
      await exited
      return {value:{code:0, signal:null}}
    })
    on('process.run', (_$, e) => { commands.push(e.argv.slice(1).join(' ')); return answer(e.argv) })
    on('session.attach', (_$,e) => ({clientId:e.clientId}))
    expect(monitors).toBe(0)
    const attached = $.session.attach({surface, clientId:surface + ':default'})
    const warm = await $.ui.mount({plugin:'repoql', surface, component:'AbovePrompt',props:band(false)})
    await warm.unmount()
    const ui = await $.ui.mount({plugin:'repoql', surface, component:'AbovePrompt',props:band(false)})
    const labels = (await ui.findAll({type:'Text'})).map(each => each.text).join(' ')
    expect(labels.includes('Importing')).toBe(true)
    const controls = (await ui.findAll({})).filter(n => n.type === 'Text' || n.type === 'Button')
    expect(controls.slice(-3).map(n => n.text)).toEqual(['✓ Signed in', '⚠ 1/2 uplinks', 'Dashboard'])
    await ui.press({key:'dashboard'})
    expect(commands.filter(n=>n.startsWith('dashboard'))).toEqual(['dashboard'])
    expect(commands.filter(n=>n === 'host status --json').length).toBe(1)
    expect(monitors).toBe(1)
    await ui.unmount()
    const narrow = await $.ui.mount({plugin:'repoql', surface, component:'AbovePrompt', props:band(false, 42)})
    const compact = (await narrow.findAll({})).filter(n => n.type === 'Text' || n.type === 'Button')
    expect(compact.slice(-3).map(n => n.text)).toEqual(['Signed in', '⚠ 1/2 uplinks', 'Dash'])
    await narrow.unmount()
    exit()
    await attached
    const closed = await $.ui.mount({plugin:'repoql',surface,component:'AbovePrompt',props:band(false)})
    expect((await closed.findAll({type:'Text'})).map(row=>row.text).join(' ').includes('Disconnected')).toBe(true)
    await closed.unmount()
  })
}

const UPLINKS = 'Accessible uplinks: test-online, test-offline\nPass uplink="name" to a read-only RepoQL tool, or --uplink name to the CLI. Omit it for the local repository.\n'
// Match the `rql query` format with synthetic data, a summary line, a tab-separated header, a row per source.
const SOURCES = '2 rows · [1 tok | 1 ms | ready]\nuri\tfile_count\nfile://\t10\ngithub://example/library\t2\n\n'
const NEVER = 'this instance has never connected; no `rql uplink` has dialled in with its credential yet\n'

/** Answers each command the mod runs as a host with two uplinks would: one holds two sources, one has never connected. */
function answer(argv: readonly string[]) {
  const said = (exitCode: number, stdout: string, stderr = '') => ({ value: { exitCode, stdout, stderr, isStdoutTruncated: false, isStderrTruncated: false } })

  if (argv[1] === 'host') return said(0, JSON.stringify({host:{pid:host.host_pid},account:{reported:true,available:true,authenticated:true}}))

  if (argv[1] === 'uplinks') {
    return said(0, UPLINKS)
  }

  if (argv[1] === 'query') {
    return argv[3] === 'test-online' ? said(0, SOURCES) : said(1, '', NEVER)
  }

  return said(0, '')
}

const band = (hasSurvey: boolean, bodyColumns = 104) =>
  ({ hasSurvey, isWorking: false, maxRows: 6, bodyColumns, scroll: { top: 0, rows: 0 }, view: { top: 0, rows: 0 } }) as never

test('uplink count opens the status pane and the row yields to a survey', { timeoutMs: 45000 }, async ($, on) => {
  mock.clock(on)
  const ran: string[][] = []

  on('process.run', (_$, e) => {
    ran.push([...e.argv])

    return answer(e.argv)
  })
  on('ui.render', { component: 'AbovePrompt' }, ($, e) => {
    const { Text } = $.ui.resolve(e)

    return <Text>nothing from the mod</Text>
  })

  const opened: string[] = []

  on('ui.open', (_$, e) => {
    opened.push(`${e.id}: ${e.title}`)

    return { value: { isPlaced: true } }
  })

  const desktop = await $.ui.mount({ plugin: 'repoql', surface: 'desktop', component: 'AbovePrompt', props: band(false) })
  expect((await desktop.find({ key: 'details' }))?.props.label).toBe('Uplinks ?')
  await desktop.press({ key: 'details' })
  expect(opened).toEqual(['repoql-status: RepoQL'])
  await desktop.unmount()

  expect(ran.filter(argv => argv[1] === 'query').length).toBe(2)
  const survey = await $.ui.mount({ plugin: 'repoql', surface: 'desktop', component: 'AbovePrompt', props: band(true) })
  expect((await survey.find({ type: 'Text' }))?.text).toBe('nothing from the mod')
  await survey.unmount()
})

const pane = { title: 'RepoQL' } as never

test('the status pane says the state, the work under way, what each uplink holds, and opens the dashboard', { timeoutMs: 45000 }, async ($, on) => {
  mock.clock(on)
  let exit = () => {}
  const exited = new Promise<void>(resolve => {
    exit = resolve
  })
  const ran: string[][] = []

  on('process.spawn', async function* () {
    yield { stream: 'stdout', text: HELLO + IMPORT }
    await exited

    return { value: { code: 0, signal: null } }
  })
  on('process.run', (_$, e) => {
    ran.push([...e.argv])

    return answer(e.argv)
  })
  on('session.attach', (_$, e) => ({ clientId: e.clientId }))

  // before any surface attaches the mod has heard nothing, and offers no dashboard
  const early = await $.ui.mount({ plugin: 'repoql', surface: 'desktop', component: 'Pane', requestId: 'repoql-status', props: pane })
  expect((await early.find({ type: 'Svg' }))?.props.alt).toBe('RepoQL: Connecting. Looking for the RepoQL host.')
  expect(await early.find({ key: 'dashboard' })).toBeUndefined()
  await early.unmount()

  const attached = $.session.attach({ surface: 'desktop', clientId: 'desktop:default' })
  const warm = await $.ui.mount({ plugin: 'repoql', surface: 'desktop', component: 'AbovePrompt', props: band(false) })
  await warm.unmount()

  const desktop = await $.ui.mount({ plugin: 'repoql', surface: 'desktop', component: 'Pane', requestId: 'repoql-status', props: pane })
  const alts = (await desktop.findAll({ type: 'Svg' })).map(each => each.props.alt)
  expect(alts).toEqual([
    'RepoQL: Working. 1,000 files ready to search · rql 0.0.0-test',
    'importing github://example/demo 75%',
    'test-online: online · 2 sources. workspace 10 files. github://example/library 2 files',
    'test-offline: never connected',
  ])
  await desktop.press({ key: 'dashboard' })
  expect(ran.map(argv => argv[1]).sort()).toEqual(['account','dashboard','host','query','query','uplinks'])
  await desktop.unmount()

  // the host goes: the pane says how it comes back, and has no dashboard to open
  exit()
  await attached
  const gone = await $.ui.mount({ plugin: 'repoql', surface: 'desktop', component: 'Pane', requestId: 'repoql-status', props: pane })
  expect((await gone.findAll({ type: 'Svg' })).map(each => each.props.alt)).toEqual(['RepoQL: Not running. It starts with your next RepoQL call.'])
  expect(await gone.find({ key: 'dashboard' })).toBeUndefined()
  await gone.unmount()
})

test('past five uplinks the band counts them, and the pane lists those online first and shortens the rest', { timeoutMs: 45000 }, async ($, on) => {
  mock.clock(on)
  let exit = () => {}
  const exited = new Promise<void>(resolve => {
    exit = resolve
  })
  const names = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']

  on('process.spawn', async function* () {
    yield { stream: 'stdout', text: HELLO }
    await exited

    return { value: { code: 0, signal: null } }
  })
  on('process.run', (_$, e) => {
    const said = (exitCode: number, stdout: string, stderr = '') => ({ value: { exitCode, stdout, stderr, isStdoutTruncated: false, isStderrTruncated: false } })

    if (e.argv[1] === 'uplinks') {
      return said(0, `Accessible uplinks: ${names.join(', ')}\n`)
    }

    // the first and the sixth have never connected, so the pane has to reorder
    return e.argv[1] !== 'query' ? said(0, '') : e.argv[3] === 'a' || e.argv[3] === 'f' ? said(1, '', NEVER) : said(0, SOURCES)
  })
  on('session.attach', (_$, e) => ({ clientId: e.clientId }))

  const attached = $.session.attach({ surface: 'desktop', clientId: 'desktop:default' })
  const warm = await $.ui.mount({ plugin: 'repoql', surface: 'desktop', component: 'AbovePrompt', props: band(false) })
  await warm.unmount()

  const row = await $.ui.mount({ plugin: 'repoql', surface: 'desktop', component: 'AbovePrompt', props: band(false) })
  expect((await row.findAll({ type: 'Svg' })).map(each => each.props.alt)).toEqual(['rql'])
  expect((await row.find({ key: 'details' }))?.props.label).toBe('⚠ 6/8 uplinks')
  await row.unmount()

  const open = await $.ui.mount({ plugin: 'repoql', surface: 'desktop', component: 'Pane', requestId: 'repoql-status', props: pane })
  const alts = (await open.findAll({ type: 'Svg' })).map(each => String(each.props.alt))
  expect(alts.slice(1).map(each => each.split(' · ')[0])).toEqual(['b: online', 'c: online', 'd: online', 'e: online', 'g: online', 'h: online', 'Not online: a, never connected; f, never connected'])
  await open.unmount()

  // the host goes: the pane says how it comes back, and lists no uplinks
  exit()
  await attached
  const gone = await $.ui.mount({ plugin: 'repoql', surface: 'desktop', component: 'Pane', requestId: 'repoql-status', props: pane })
  expect((await gone.findAll({ type: 'Svg' })).map(each => each.props.alt)).toEqual(['RepoQL: Not running. It starts with your next RepoQL call.'])
  await gone.unmount()
})
