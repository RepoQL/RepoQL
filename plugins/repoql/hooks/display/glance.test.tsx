import { expect, test } from 'claude-code/testing'
import { caption } from './folded'
import { accountText, compact, hostAccount, links, localAccount, stateOf } from './glance'
import { INITIAL, sourcesOf, uplinkState } from './stream'

const read = 'mcp__plugin_repoql_repoql__read'
const caller = 'Resolved references\nto file:///Auth.cs#line=23&symbol=Auth.Refresh\n  github://acme/workers/src/BillingWorker.cs#line=54\n\n[1 resolved · 0 external · 0 name-level · 10 unresolved not evaluated]\nComplete: none.'
const call = { tool: read, tool_use_id:'r1', input: {uriGlob:'file:///Auth.cs#symbol=Auth.Refresh => callers'},
  isRunning:false, isErrored:false, isInterrupted:false, output: [{type:'text', text:caller}] }
const group = {calls:[call, {...call, tool_use_id:'r2'}], isActive:false, isExpanded:false, isCallsOnly:true}

test('account state distinguishes logout, unavailable identity, a different host and system credentials', () => {
  const account = (props:object) => JSON.stringify({host:{pid:42},account:{reported:true,available:true,authenticated:true,...props}})
  expect(hostAccount(account({}),42)).toBe('in')
  expect(hostAccount(account({method:'apiKey'}),42)).toBe('key')
  expect(hostAccount(account({authenticated:false}),42)).toBe('out')
  expect(hostAccount(account({available:false}),42)).toBe('unknown')
  expect(hostAccount(account({reported:false}),42)).toBe('unknown')
  expect(hostAccount(account({}),43)).toBe('unknown')
  expect(hostAccount('error',42)).toBe('unknown')
  expect(localAccount('{"authenticated":false,"material":{"sessionPresent":true}}')).toBe('unknown')
  expect(localAccount('{"authenticated":false,"material":{"sessionPresent":false,"oidcEnvironmentAvailable":false}}')).toBe('out')
  expect(accountText('in')).toBe('Signed in')
})

test('the row counts verified answers, keeps failures distinct and preserves progress on narrow screens', () => {
  expect(links(null,'in')).toBe('Uplinks ?')
  expect(links([],'in')).toBe('No uplinks')
  expect(links(null,'out')).toBe('Uplinks off')
  const checking = {name:'a',state:'checking'} as const
  const offline = {name:'b',state:'offline',reason:'never connected'} as const
  expect(links([checking],'in')).toBe('Uplinks…')
  expect(links([checking,offline],'in')).toBe('⚠ Uplinks…')
  expect(links([{name:'a',state:'online',sources:[]},offline],'in')).toBe('⚠ 1/2 uplinks')
  expect(compact('Importing an-extremely-long-name 42%',19).endsWith('… 42%')).toBe(true)
  const online = {...INITIAL, connection:'connected' as const}
  expect(stateOf(online,null).text).toBe('Ready')
  expect(stateOf(online,'Searching').text).toBe('Searching')
  expect(stateOf({...online, failed:2},null).text).toBe('2 failed files')
  expect(stateOf({...online, operation:{name:'indexing this repository',percent:0}},null).text).toBe('Indexing 0%')
  expect(stateOf({...online, connection:'lost'},'Searching').text).toBe('Disconnected')
})

test('only complete, recognizable groups get a caption, and uncertainty wins over a resolved reference', () => {
  expect(caption(group)?.text).toBe('acme/workers · BillingWorker.cs:54 → Refresh')
  for (const change of [{isActive:true},{isExpanded:true},{isCallsOnly:false},{isCallsOnly:undefined}]) {
    expect(caption({...group,...change})).toBe(null)
  }
  for (const change of [{tool:'Bash'}, {tool:'mcp__other__read'}, {isRunning:true},{isErrored:true},{isInterrupted:true},{output:{}},{output:undefined}]) {
    expect(caption({...group,calls:[call,{...call,...change}]})).toBe(null)
  }
  expect(caption({...group,calls:[call,{...call,output:caller.replace('Complete:', 'Not proven complete:')} ]})?.caution).toBe(true)
  expect(caption({...group,calls:[{...call,input:{uriGlob:'file:///a.md'}}]})).toBe(null)
})

for (const surface of ['terminal','desktop','vscode'] as const) {
  test(surface + ' · Show calls restores native tool rows and passes all mixed groups through', {timeoutMs:20000}, async ($,on) => {
    on('ui.render',{component:'ToolGroup'},($,e) => {
      const {Text} = $.ui.resolve(e)
      return <Text>{e.props.isExpanded ? 'open' : 'native'}</Text>
    })
    const mixed = await $.ui.mount({plugin:'repoql',surface,component:'ToolGroup',requestId:'other',props:{...group,calls:[call,{...call,tool:'Read'}]}})
    expect((await mixed.find({type:'Text'}))?.text).toBe('native')
    await mixed.unmount()
    const ui = await $.ui.mount({plugin:'repoql',surface,component:'ToolGroup',requestId:'g',props:group})
    expect((await ui.findAll({type:'Text'})).map(t=>t.text)).toEqual(['RepoQL','acme/workers · BillingWorker.cs:54 → Refresh'])
    await ui.press({key:'show'})
    expect((await ui.find({type:'Text'}))?.text).toBe('open')
    await ui.unmount()
  })
}

test('a reachable uplink can have no populated sources and omit the table header', () => {
  const stdout = 'no rows · [9 tok | 41 ms | ready]\r\nQuery executed successfully; no rows matched.\r\n'
  const empty = sourcesOf(stdout)
  expect(empty).toEqual([])
  expect(sourcesOf('')).toBe(null)
  expect(sourcesOf('no rows · [9 tok | 41 ms | ready]')).toBe(null)
  const link = {name:'empty',state:'online' as const,sources:empty!}
  const populated = {name:'other',state:'online' as const,sources:[{uri:'workspace',files:120}]}
  expect(links([link,populated],'in')).toBe('2/2 uplinks')
  expect(uplinkState(link)).toBe('online · no sources')
})

test('the terminal pane renders a host without active work, including no host', {timeoutMs:30000}, async ($, on) => {
  const pane = {title:'RepoQL',isFocused:true,placement:'inline',bodyColumns:48,scroll:{offset:0,bodyRows:12},view:{}} as const
  const ui = await $.ui.mount({plugin:'repoql',surface:'terminal',component:'Pane',requestId:'repoql-status',props:pane})
  expect((await ui.findAll({type:'Text'})).map(t=>t.text).join(' ')).toBe('RepoQL · Connecting Looking for the RepoQL host. Checking login  ·  Uplinks ?')
  await ui.unmount()
})
