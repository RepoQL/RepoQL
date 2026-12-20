import { parse } from './stream'

type Pool = { balance: number; capacity: number; starting: number; refillPerDay: number }
type Today = { day: string; total: number; bySku: Record<string, number> }
export type Usage = { plan: 'individual' | 'pro' | 'enterprise'; checkedAt: string; bucket: Pool | null; today: Today | null }

const names: Record<string, string> = {
  embed: 'Embeddings', hydrate: 'Cached vectors', rerank: 'Reranking', decide: 'Decisions',
  high: 'High inference', 'ask-balanced': 'Balanced inference', 'ask-low': 'Low inference',
}
const interval = 15 * 60_000
const utcDay = (ms: number) => new Date(ms).toISOString().slice(0, 10)
const amount = (n: unknown): n is number => typeof n === 'number' && Number.isFinite(n) && n >= 0

/** Only the documented credit fields go into the display. Unavailable and zero are different. */
export function readUsage(stdout: string): Usage | null {
  const data = parse(stdout)
  const plan = data?.plan
  const checkedAt = data?.checkedAt
  if ((plan !== 'enterprise' && plan !== 'individual' && plan !== 'pro') ||
      typeof checkedAt !== 'string' || !Number.isFinite(Date.parse(checkedAt))) return null

  let bucket: Pool | null = null
  if (plan !== 'enterprise') {
    const pool = data?.bucket as Pool | null
    if (!pool || !Number.isFinite(pool.balance) || !amount(pool.capacity) || !pool.capacity ||
        !amount(pool.starting) || !amount(pool.refillPerDay) || pool.balance > pool.capacity + pool.starting + 0.000001) return null
    const { balance, capacity, starting, refillPerDay } = pool
    bucket = { balance, capacity, starting, refillPerDay }
  }

  const use = data?.today as Today | null
  let today: Today | null = null
  if (use && use.day === utcDay(Date.parse(checkedAt)) && amount(use.total) &&
      use.bySku && typeof use.bySku === 'object' && !Array.isArray(use.bySku)) {
    const rows = Object.entries(use.bySku)
    if (rows.every(([key, value]) => Object.prototype.hasOwnProperty.call(names, key) && amount(value))
        && Math.abs(rows.reduce((sum, [, value]) => sum + value, 0) - use.total) < 0.000001) {
      today = { day: use.day, total: use.total, bySku: use.bySku }
    }
  }
  if (!bucket && !today) return null
  return { plan, bucket, today, checkedAt: new Date(checkedAt).toISOString() }
}

export function credits(value: number): string {
  if (value > 0 && value < 0.01) return '<0.01'
  return String(Number(value.toFixed(2))).replace(/\B(?=(\d{3})+(?!\d))/g, ',')
}

// Match the portal gauge. A starting grant can put the spendable balance above capacity.
export function bucketFraction(pool: Pool) {
  return Math.min(1, Math.max(0, pool.balance / pool.capacity))
}

function creditAmount(value: number, short = false) {
  return credits(value) + (short ? ' cr' : value === 1 ? ' credit' : ' credits')
}

export function usageLabel(usage: Usage, short = false) {
  if (!usage.bucket) return creditAmount(usage.today!.total, short) + ' today'
  const percent = bucketFraction(usage.bucket) * 100
  const remaining = percent > 0 && percent < 1 ? '<1' : Math.round(percent)
  return (short ? '' : 'Credits · ') + remaining + '% left'
}

export function breakdown(usage: Usage) {
  return Object.entries(usage.today?.bySku ?? {})
    .filter(([, value]) => value > 0)
    .sort((a,b) => b[1] - a[1])
    .map(([sku, value]) => ({ name: names[sku]!, value }))
}

export function usageLines(usage: Usage, busy: boolean) {
  const plan = usage.plan[0]!.toUpperCase() + usage.plan.slice(1)
  const pool = usage.bucket
  const headline = pool
    ? creditAmount(Math.max(0, pool.balance)) + ' left'
    : creditAmount(usage.today!.total) + ' spent today'
  const header = plan + ' · ' + headline
  const detail = pool
    ? 'Capacity ' + credits(pool.capacity) + ' · Refills ' + credits(pool.refillPerDay) + ' per day' +
      (pool.starting ? ' · ' + credits(pool.starting) + ' bonus left' : '')
    : 'Your usage across workspaces'
  const today = usage.today
  const caption = today
    ? (pool ? credits(today.total) + ' credits used today' : 'By service') + ' · UTC'
    : busy ? 'Checking usage…' : 'Daily breakdown unavailable'
  const footer = 'Checked ' + usage.checkedAt.slice(11, 16) + ' UTC · Daily totals update hourly'
  return {plan, headline, header, detail, caption, footer}
}

/** Session memory only. Refresh on activity. Don't start a timer or a process from render. */
export class UsageMeter {
  private snapshot: Usage | null = null
  private until = 0
  private detailAfter = 0
  private generation = 0
  private scope = ''

  // Compare sign-ins only in this process. No identity or usage goes into a shared atom or transcript.
  identify(scope: string) {
    if (this.scope !== scope) this.clear()
    this.scope = scope
  }
  busy = false

  clear() {
    this.snapshot = null
    this.scope = ''
    this.until = this.detailAfter = 0
    this.generation++
    this.busy = false
  }

  current(now: number) {
    const value = this.snapshot
    if (!value || utcDay(now) !== value.checkedAt.slice(0, 10)) return null
    return value
  }

  async refresh(now: number, details: boolean,
      run: (args: string[]) => Promise<{exitCode: number; stdout: string; isStdoutTruncated: boolean}>,
      invalidate: () => void) {
    const generation = this.generation
    if (this.busy) return
    const current = this.current(now)
    // Opening the pane asks for the breakdown again, at most once a minute, so a kept breakdown cannot go stale.
    const needDetails = details && !!current?.bucket && now >= this.detailAfter
    if (now < this.until && !needDetails) return
    this.busy = true
    // A new UTC day must never borrow yesterday's spend, even for a single frame.
    this.until = Math.min(now + interval, (Math.floor(now / 86400000) + 1) * 86400000)
    if (details) this.detailAfter = now + 60_000
    if (details) invalidate()
    let next: Usage | null = null
    try {
      const args = ['rql', 'account', 'usage', '--json']
      if (details) args.push('--breakdown')
      const result = await run(args)
      if (result.exitCode === 0 && !result.isStdoutTruncated) next = readUsage(result.stdout)
    } catch {
      // Older CLIs have no usage command. Do not surface diagnostics or account material.
    } finally {
      // A changed account or a logout moved the generation on, so what is kept here is this account's own.
      if (generation === this.generation) {
        const last = this.snapshot
        // A failed details fetch keeps the last good figures. A failed poll clears them.
        if (next || !details) this.snapshot = next
        // A poll carries no breakdown. Keep the one already read for the same UTC day.
        if (next?.bucket && !next.today && last?.today?.day === next.checkedAt.slice(0, 10)) next.today = last.today
        this.busy = false
        invalidate()
      }
    }
  }
}
