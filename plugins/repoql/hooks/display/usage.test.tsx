import { expect, test } from 'claude-code/testing'
import { UsageMeter, breakdown, credits, readUsage, usageLabel, usageLines } from './usage'
import { usageCard } from './pane'

const checkedAt = '2026-12-18T10:00:00.000Z'
const start = Date.parse(checkedAt)
const bucket = {balance: 425.25, capacity: 500, starting: 0, refillPerDay: 166.667}
const today = {day:'2026-12-18',total: 21.25,bySku:{high:5.25,embed:16}}
const personal = {checkedAt,plan:'individual',bucket,today}
const enterprise = {checkedAt,plan:'enterprise',today}
const result = (report:unknown) => ({stdout:JSON.stringify(report),exitCode:0,isStdoutTruncated:false})

test('pools show the percentage on the button and the balance in the pane, Enterprise shows UTC spend', () => {
  for (const plan of ['individual','pro']) {
    const value = readUsage(JSON.stringify({...personal,plan}))!
    expect(usageLabel(value)).toBe('Credits · 85% left')
    expect(usageLabel(value,true)).toBe('85% left')
    expect(usageLines(value,false).headline).toBe('425.25 credits left')
    expect(usageLines(value,false).caption).toBe('21.25 credits used today · UTC')
    expect(usageCard(value,false).alt.includes('Embeddings 16')).toBe(true)
  }
  const spent = readUsage(JSON.stringify(enterprise))!
  expect(usageLabel(spent)).toBe('21.25 credits today')
  expect(usageLabel(spent,true)).toBe('21.25 cr today')
  expect(usageLines(spent,false).headline).toBe('21.25 credits spent today')
  expect(breakdown(spent).map(r=>r.value)).toEqual([16,5.25])
  const empty = readUsage(JSON.stringify({...enterprise,today:{...today,total:0,bySku:{}}}))!
  expect(usageLabel(empty)).toBe('0 credits today')
  expect(usageCard(empty,false).alt.includes('No usage reported yet')).toBe(true)
  expect(credits(0.001)).toBe('<0.01')
  expect(credits(1234.5)).toBe('1,234.5')
})

test('incomplete, unpriced and wrong-day figures are never shown as zero', () => {
  for (const item of [null,{}, {...personal,plan:'free'}, {...personal,bucket:null}, {...personal, bucket:{...bucket,balance:'0'}},
    {...enterprise,today:null}, {...enterprise,today:{...today,day:'2026-12-17'}},
    {...enterprise,today:{...today,total:30}}, {...enterprise,today:{...today,bySku:{untrusted:21.25}}}]) {
    expect(readUsage(JSON.stringify(item))).toBe(null)
  }
  const value=readUsage(JSON.stringify({...personal,today:null}))!
  expect(usageLines(value,false).caption).toBe('Daily breakdown unavailable')
})

test('the button respects bucket capacity and distinguishes a tiny balance from an empty one', () => {
  const pool = (balance: number, starting = 0) =>
    readUsage(JSON.stringify({...personal, bucket:{...bucket, balance, starting}}))!
  expect(usageLabel(pool(-5),true)).toBe('0% left')
  expect(usageLabel(pool(0),true)).toBe('0% left')
  expect(usageLabel(pool(0.25),true)).toBe('<1% left')
  expect(usageLabel(pool(128),true)).toBe('26% left')
  expect(usageLabel(pool(500),true)).toBe('100% left')
  const bonus = pool(700, 200)
  expect(usageLabel(bonus,true)).toBe('100% left')
  expect(usageLines(bonus,false).headline).toBe('700 credits left')
  expect(usageLines(bonus,false).detail.includes('200 bonus left')).toBe(true)
  expect(readUsage(JSON.stringify({...personal,bucket:{...bucket,capacity:0}}))).toBe(null)
})

test('cache polls on activity, fetches pool details once, drops yesterday and rejects a late reply after logout', async () => {
  const meter = new UsageMeter()
  meter.identify('first')
  const args:string[][]=[]
  const run=async (command:string[]) => {
    args.push(command)
    return result({...personal,today:command.includes('--breakdown')?today:null})
  }
  const redraw=()=>{}
  await meter.refresh(start,false,run,redraw)
  await meter.refresh(start+60000,false,run,redraw)
  expect(meter.current(start)?.today).toBe(null)
  await meter.refresh(start+60001,true,run,redraw)
  await meter.refresh(start+60002,true,run,redraw)
  expect(args).toEqual([['rql','account','usage','--json'],['rql','account','usage','--json','--breakdown']])
  expect(meter.current(start)?.today?.total).toBe(21.25)
  expect(meter.current(start+86400000)).toBe(null)
  meter.identify('second')
  expect(meter.current(start+1000000)).toBe(null)
  await meter.refresh(start+1000000,false,async () => {meter.clear();return result(enterprise)},redraw)
  expect(meter.current(start+1000000)).toBe(null)
  await meter.refresh(start+1000001,false,async () => ({...result(enterprise),exitCode:1}),redraw)
  expect(meter.current(start+1000001)).toBe(null)
})

test('a failed details fetch keeps the last good snapshot', async () => {
  const meter = new UsageMeter()
  meter.identify('first')
  const redraw=()=>{}
  await meter.refresh(start,false,async () => result({...personal,today:null}),redraw)
  const failures = [
    async () => ({...result(personal),exitCode:1}),
    async () => ({...result(personal),isStdoutTruncated:true}),
    async () => { throw new Error('timed out') },
  ]
  for (const [index, fail] of failures.entries()) {
    const now = start+(index+1)*60001
    await meter.refresh(now,true,fail,redraw)
    expect(meter.busy).toBe(false)
    expect(usageLabel(meter.current(now)!)).toBe('Credits · 85% left')
    expect(usageLines(meter.current(now)!,meter.busy).caption).toBe('Daily breakdown unavailable')
  }
})

test('a routine poll keeps the breakdown for the same account and UTC day, and opening the pane refreshes it', async () => {
  const meter = new UsageMeter()
  meter.identify('first')
  const redraw=()=>{}
  const later = start+15*60_000
  const at = (ms:number, extra:object) => async () => result({...personal,checkedAt:new Date(ms).toISOString(),...extra})
  await meter.refresh(start,true,at(start,{}),redraw)
  await meter.refresh(later,false,at(later,{today:null,bucket:{...bucket,balance:400}}),redraw)
  expect(meter.current(later)?.bucket?.balance).toBe(400)
  expect(meter.current(later)?.checkedAt).toBe(new Date(later).toISOString())
  expect(meter.current(later)?.today?.total).toBe(21.25)

  const fresh = {...today,total:30,bySku:{high:14,embed:16}}
  await meter.refresh(later+1,true,at(later+1,{today:fresh}),redraw)
  expect(meter.current(later+1)?.today?.total).toBe(30)

  const tomorrow = start+86400000
  await meter.refresh(tomorrow,false,at(tomorrow,{today:null}),redraw)
  expect(meter.current(tomorrow)?.today).toBe(null)

  await meter.refresh(tomorrow+1,true,at(tomorrow+1,{today:{...today,day:'2026-12-19'}}),redraw)
  expect(meter.current(tomorrow+1)?.today?.total).toBe(21.25)
  meter.identify('second')
  await meter.refresh(tomorrow+2,false,at(tomorrow+2,{today:null}),redraw)
  expect(meter.current(tomorrow+2)?.today).toBe(null)
})

for (const surface of ['terminal','desktop','vscode'] as const) {
  test(surface+' · account usage opens a breakdown and leaves the uplink and Dashboard actions in place', {timeoutMs:45000}, async ($,on)=>{
    on('clock.now', () => ({value:start}))
    const now = checkedAt
    const reply = (value: unknown) => ({value:{...result(value),stderr:'',isStderrTruncated:false}})
    const calls:string[]=[]
    const opened:string[]=[]
    let finish = () => {}
    const done = new Promise<void>(resolve=>{finish=resolve})
    on('process.spawn',async function*(){
      yield {stream:'stdout',text:'{"type":"host.signal","signal":"hello","host_pid":1,"host_started_at_unix_ms":0}\n'}
      await done
      return {value:{code:0,signal:null}}
    })
    on('process.run',(_$,e)=>{
      if (e.argv[1]==='host') return reply({host:{pid:1},account:{reported:true,available:true,authenticated:true}})
      if (e.argv[1]==='account') {
        calls.push(e.argv.join(' '))
        const day={...today,day:now.slice(0,10)}
        return reply({...personal,plan:'pro',checkedAt:now,today:e.argv.includes('--breakdown') ? day : null})
      }
      return reply(null)
    })
    on('ui.open',(_$,e)=>{opened.push(e.id);return {value:{isPlaced:true}}})
    on('session.attach',(_$,e)=>({clientId:e.clientId}))
    const attached = $.session.attach({surface,clientId:surface+':default'})
    const mount = (bodyColumns:number) => $.ui.mount({plugin:'repoql',surface,component:'AbovePrompt',
      props:{hasSurvey:false,isWorking:false,isCollapsed:false,maxRows:5,bodyColumns,scroll:{offset:0,bodyRows:5},view:{}}})
    try {
      const warm=await mount(104)
      await warm.unmount()
      const row=await mount(104)
      expect((await row.findAll({type:'Button'})).map(n=>n.text)).toEqual(['Credits · 85% left','Uplinks ?','Dashboard'])
      await row.press({key:'usage'})
      expect(opened).toEqual(['repoql-usage'])
      await row.unmount()
      const narrow=await mount(42)
      expect((await narrow.find({key:'usage'}))?.text).toBe('85% left')
      await narrow.unmount()
      const pane = await $.ui.mount({plugin:'repoql',surface,component:'Pane',requestId:'repoql-usage',
        props:{title:'RepoQL usage',isFocused:true,placement:'inline',bodyColumns:55,scroll:{offset:0,bodyRows:15},view:{}}})
      const contents=(await pane.findAll({})).map(n=>n.props.alt??n.text).join(' ')
      expect(contents.includes('Embeddings')).toBe(true)
      expect(contents.includes('425.25 credits left')).toBe(true)
      expect(contents.includes('21.25 credits used today')).toBe(true)
      expect(calls).toEqual(['rql account usage --json','rql account usage --json --breakdown'])
      await pane.unmount()
    } finally {
      finish()
      await attached
      const stopped = await mount(104)
      expect(await stopped.find({key:'usage'})).toBeUndefined()
      await stopped.unmount()
    }
  })
}
