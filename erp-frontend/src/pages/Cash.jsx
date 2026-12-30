import { useMemo, useState } from 'react'
import { Wallet, Banknote, ArrowDownRight, ArrowUpRight, Landmark, Download, FilterX, TrendingUp } from 'lucide-react'
import { useStore } from '../store/useStore'
import { PageHeader, Card, TableWrap, money, money2, SectionTitle, Select, TextInput } from '../components/ui'
import { cashByAccount, cashBalance } from '../lib/ledger'
import { useReport, useCrossCheck } from '../store/useReport'
import { adaptCashPosition } from '../store/reportAdapters'
import { CASH_ACCOUNTS, account, accountLabel } from '../lib/accounts'
import { appToday, formatDate } from '../lib/format'
import { useT } from '../i18n'

const ICONS = { '1101': Landmark, '1102': Banknote, '1103': Wallet }

// ---- period presets -------------------------------------------------------------------------
const pad = (n) => String(n).padStart(2, '0')
const ymd = (y, m, d) => `${y}-${pad(m)}-${pad(d)}`
const lastDay = (y, m) => new Date(Date.UTC(y, m, 0)).getUTCDate()

function presetRange(key, today) {
  const [y, m] = today.split('-').map(Number)
  if (key === 'month') return [ymd(y, m, 1), ymd(y, m, lastDay(y, m))]
  if (key === 'last-month') {
    const py = m === 1 ? y - 1 : y
    const pm = m === 1 ? 12 : m - 1
    return [ymd(py, pm, 1), ymd(py, pm, lastDay(py, pm))]
  }
  if (key === 'quarter') {
    const qs = Math.floor((m - 1) / 3) * 3 + 1
    return [ymd(y, qs, 1), ymd(y, qs + 2, lastDay(y, qs + 2))]
  }
  if (key === 'year') return [ymd(y, 1, 1), ymd(y, 12, 31)]
  return ['', '']
}

const PRESETS = [
  ['all', 'All time'],
  ['month', 'This month'],
  ['last-month', 'Last month'],
  ['quarter', 'This quarter'],
  ['year', 'This year'],
  ['custom', 'Custom'],
]

const monthLabel = (key) => {
  const [y, m] = key.split('-').map(Number)
  return new Date(Date.UTC(y, m - 1, 1)).toLocaleDateString('en-GB', { month: 'short', year: 'numeric', timeZone: 'UTC' })
}

function downloadCsv(name, rows) {
  const esc = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`
  const blob = new Blob(['\ufeff' + rows.map((r) => r.map(esc).join(',')).join('\r\n')], { type: 'text/csv;charset=utf-8' })
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = name
  a.click()
  URL.revokeObjectURL(a.href)
}

function Bar({ value, max, tone }) {
  const pct = max ? Math.max(2, Math.min(100, (value / max) * 100)) : 0
  return (
    <div className="h-2 rounded-full bg-white/[0.06] overflow-hidden">
      <div className={`h-full rounded-full ${tone}`} style={{ width: value ? `${pct}%` : 0 }} />
    </div>
  )
}

function Tile({ label, value, tone = 'text-white', icon: Icon, hint }) {
  return (
    <Card>
      <div className="flex items-center gap-1.5 text-[11px] uppercase tracking-wider text-white/45">
        {Icon && <Icon size={13} className={tone} />} {label}
      </div>
      <div className={`mt-1.5 font-display text-xl tabular-nums ${tone}`}>{value}</div>
      {hint && <div className="mt-0.5 text-[11px] text-white/35">{hint}</div>}
    </Card>
  )
}

// Cash flow — the consolidated cash and bank position, shown as a cash-flow report. Everything is derived
// from the ledger, so confirming a down payment or topping up petty cash moves this screen without
// anything being re-keyed. The filters narrow the report, and the table can be exported.
export default function Cash() {
  const journal = useStore((s) => s.journal)
  const live = useStore((s) => s.hydrated)
  const t = useT()

  // Signed in, the balances and the total come from the server's cash position (the same answer for
  // every screen and every user); the browser still computes them for the demo, and as a cross-check.
  const report = useReport('/reports/cash-position', {}, adaptCashPosition, { enabled: live })
  const clientAccounts = useMemo(() => cashByAccount(journal), [journal])
  const clientTotal = useMemo(() => cashBalance(journal), [journal])
  const fromServer = live && report.data
  const accounts = fromServer ? report.data.accounts : clientAccounts
  const total = fromServer ? report.data.total : clientTotal
  const asAt = fromServer ? report.data.asOf : appToday()
  useCrossCheck('cash: total', fromServer ? report.data.total : null, clientTotal)

  // ---- filters ----
  const today = appToday()
  const [preset, setPreset] = useState('all')
  const [from, setFrom] = useState('')
  const [to, setTo] = useState('')
  const [acct, setAcct] = useState('all')
  const [dir, setDir] = useState('all')
  const [project, setProject] = useState('all')
  const [q, setQ] = useState('')

  const pickPreset = (key) => {
    setPreset(key)
    if (key !== 'custom') {
      const [f, tt] = presetRange(key, today)
      setFrom(f)
      setTo(tt)
    }
  }
  const rowFiltered = dir !== 'all' || project !== 'all' || q.trim() !== ''
  const anyFilter = rowFiltered || acct !== 'all' || preset !== 'all'
  const reset = () => { setPreset('all'); setFrom(''); setTo(''); setAcct('all'); setDir('all'); setProject('all'); setQ('') }

  // ---- every entry that moves the chosen cash accounts, oldest first, with its running balance ----
  const picked = acct === 'all' ? CASH_ACCOUNTS : [acct]
  const chrono = useMemo(() => {
    const rows = []
    for (const e of journal) {
      let net = 0
      const counter = {}
      for (const l of e.lines || []) {
        const d = (Number(l.debit) || 0) - (Number(l.credit) || 0)
        if (picked.includes(l.account)) net += d
        else counter[l.account] = (counter[l.account] || 0) + d
      }
      if (net === 0) continue
      rows.push({ entry: e, net, counter })
    }
    rows.sort((a, b) => (a.entry.date < b.entry.date ? -1 : a.entry.date > b.entry.date ? 1 : String(a.entry.id).localeCompare(String(b.entry.id))))
    let running = 0
    return rows.map((r) => { running += r.net; return { ...r, balance: running } })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [journal, acct, CASH_ACCOUNTS.join(',')])

  const projects = useMemo(() => [...new Set(chrono.map((r) => r.entry.project).filter(Boolean))].sort(), [chrono])

  const inPeriod = (d) => (!from || d >= from) && (!to || d <= to)
  const needle = q.trim().toLowerCase()
  const rows = useMemo(() => chrono.filter((r) => {
    if (!inPeriod(r.entry.date)) return false
    if (dir === 'in' && r.net <= 0) return false
    if (dir === 'out' && r.net >= 0) return false
    if (project !== 'all' && (r.entry.project || '') !== (project === 'none' ? '' : project)) return false
    if (needle && !`${r.entry.id} ${r.entry.memo || ''} ${r.entry.project || ''}`.toLowerCase().includes(needle)) return false
    return true
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }), [chrono, from, to, dir, project, needle])

  const cashIn = rows.filter((r) => r.net > 0).reduce((a, r) => a + r.net, 0)
  const cashOut = rows.filter((r) => r.net < 0).reduce((a, r) => a - r.net, 0)
  const opening = from ? ([...chrono].reverse().find((r) => r.entry.date < from)?.balance ?? 0) : 0
  const closing = opening + cashIn - cashOut

  // ---- by month ----
  const months = useMemo(() => {
    const map = new Map()
    for (const r of rows) {
      const k = r.entry.date.slice(0, 7)
      const m = map.get(k) || { key: k, in: 0, out: 0, closing: 0 }
      if (r.net > 0) m.in += r.net
      else m.out -= r.net
      m.closing = r.balance
      map.set(k, m)
    }
    return [...map.values()].sort((a, b) => (a.key < b.key ? -1 : 1))
  }, [rows])
  const monthMax = Math.max(0, ...months.flatMap((m) => [m.in, m.out]))

  // ---- where it came from / where it went (the other side of each entry) ----
  const { sources, uses } = useMemo(() => {
    const src = {}
    const use = {}
    for (const r of rows) {
      const into = r.net > 0
      for (const [code, d] of Object.entries(r.counter)) {
        const amt = into ? -d : d // cash in: the other side was credited; cash out: debited
        if (amt <= 0) continue
        const bucket = into ? src : use
        bucket[code] = (bucket[code] || 0) + amt
      }
    }
    const list = (o) => Object.entries(o).map(([code, amt]) => ({ code, amt })).sort((a, b) => b.amt - a.amt)
    return { sources: list(src), uses: list(use) }
  }, [rows])

  const exportCsv = () => {
    const head = ['Entry', 'Date', 'Memo', 'Project', 'In', 'Out', 'Balance']
    downloadCsv(`cash-flow-${from || 'start'}-${to || today}.csv`, [
      head,
      ...[...rows].reverse().map((r) => [r.entry.id, r.entry.date, r.entry.memo, r.entry.project || '', r.net > 0 ? r.net : '', r.net < 0 ? -r.net : '', r.balance]),
    ])
  }

  const box = 'w-full'
  const lab = 'mb-1 block text-[11px] uppercase tracking-wider text-white/40'

  return (
    <div className="animate-fade-up">
      <PageHeader
        eyebrow="Treasury"
        title="Cash Flow"
        subtitle="Cash and bank position as a cash-flow report: what came in, what went out and what is left, for any period. Derived live from the general ledger; every movement traces back to the journal entry that caused it."
        actions={<button className="btn-ghost text-sm" onClick={exportCsv} disabled={!rows.length}><Download size={15} /> {t('Export CSV')}</button>}
      />

      <Card className="mb-4 border-gold/30 bg-gradient-to-br from-gold/[0.07] to-transparent">
        <div className="eyebrow mb-1">{t('Total Cash & Bank')}</div>
        <div className="font-display text-3xl text-gold-light tabular-nums">{money2(total)}</div>
        <div className="text-[11px] text-white/40 mt-1">{t('as at')} {formatDate(asAt)}</div>
      </Card>

      <div className="grid sm:grid-cols-3 gap-4 mb-5">
        {accounts.map((a) => {
          const Icon = ICONS[a.code] || Wallet
          const share = total ? (a.balance / total) * 100 : 0
          return (
            <Card key={a.code}>
              <div className="flex items-center gap-2 mb-2">
                <span className="grid h-9 w-9 place-items-center rounded-lg bg-gold/10 text-gold-light shrink-0"><Icon size={17} /></span>
                <div className="min-w-0">
                  <div className="text-sm text-white truncate">{a.name}</div>
                  <div className="font-mono text-[10px] text-gold/60">{a.code}</div>
                </div>
              </div>
              <div className="font-display text-xl text-white tabular-nums">{money2(a.balance)}</div>
              <div className="mt-2 h-1.5 rounded-full bg-white/10 overflow-hidden">
                <div className="h-full rounded-full bg-gold" style={{ width: `${Math.max(0, Math.min(100, share))}%` }} />
              </div>
              <div className="mt-1 text-[11px] text-white/35">{share.toFixed(1)}% {t('of total cash')}</div>
            </Card>
          )
        })}
      </div>

      {/* ---- filters ---- */}
      <Card className="mb-5">
        <div className="flex flex-wrap items-center gap-2 mb-3">
          {PRESETS.map(([k, label]) => (
            <button key={k} onClick={() => pickPreset(k)}
              className={`rounded-full px-3 py-1 text-xs transition-colors ${preset === k ? 'bg-gold/20 text-gold-light border border-gold/40' : 'border border-white/15 text-white/60 hover:text-white'}`}>
              {t(label)}
            </button>
          ))}
          {anyFilter && (
            <button onClick={reset} className="ml-auto inline-flex items-center gap-1 text-xs text-white/50 hover:text-white"><FilterX size={13} /> {t('Clear filters')}</button>
          )}
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <label className="block"><span className={lab}>{t('From')}</span>
            <TextInput type="date" className={box} value={from} max={to || undefined} onChange={(e) => { setFrom(e.target.value); setPreset('custom') }} /></label>
          <label className="block"><span className={lab}>{t('To')}</span>
            <TextInput type="date" className={box} value={to} min={from || undefined} onChange={(e) => { setTo(e.target.value); setPreset('custom') }} /></label>
          <label className="block"><span className={lab}>{t('Account')}</span>
            <Select className={box} value={acct} onChange={(e) => setAcct(e.target.value)}>
              <option value="all">{t('All cash accounts')}</option>
              {CASH_ACCOUNTS.map((c) => <option key={c} value={c}>{accountLabel(c)}</option>)}
            </Select></label>
          <label className="block"><span className={lab}>{t('Direction')}</span>
            <Select className={box} value={dir} onChange={(e) => setDir(e.target.value)}>
              <option value="all">{t('In and out')}</option>
              <option value="in">{t('Cash in only')}</option>
              <option value="out">{t('Cash out only')}</option>
            </Select></label>
          <label className="block"><span className={lab}>{t('Project')}</span>
            <Select className={box} value={project} onChange={(e) => setProject(e.target.value)}>
              <option value="all">{t('All projects')}</option>
              <option value="none">{t('No project')}</option>
              {projects.map((p) => <option key={p} value={p}>{p}</option>)}
            </Select></label>
          <label className="block"><span className={lab}>{t('Search')}</span>
            <TextInput className={box} value={q} onChange={(e) => setQ(e.target.value)} placeholder={t('Entry or memo')} /></label>
        </div>
      </Card>

      {/* ---- the cash-flow statement for the chosen period ---- */}
      <SectionTitle icon={TrendingUp}>{t('Cash flow')}{from || to ? ` · ${from ? formatDate(from) : t('start')} – ${to ? formatDate(to) : formatDate(today)}` : ''}</SectionTitle>
      <div className={`grid gap-4 mb-5 ${rowFiltered ? 'sm:grid-cols-3' : 'sm:grid-cols-2 lg:grid-cols-5'}`}>
        {!rowFiltered && <Tile label={t('Opening balance')} value={money2(opening)} hint={from ? `${t('before')} ${formatDate(from)}` : t('start of records')} />}
        <Tile label={t('Cash in')} value={money2(cashIn)} tone="text-emerald-300" icon={ArrowDownRight} hint={`${rows.filter((r) => r.net > 0).length} ${t('movements')}`} />
        <Tile label={t('Cash out')} value={money2(cashOut)} tone="text-rose-300" icon={ArrowUpRight} hint={`${rows.filter((r) => r.net < 0).length} ${t('movements')}`} />
        <Tile label={t('Net cash flow')} value={`${cashIn - cashOut < 0 ? '−' : ''}${money2(Math.abs(cashIn - cashOut))}`} tone={cashIn - cashOut < 0 ? 'text-rose-300' : 'text-emerald-300'} />
        {!rowFiltered && <Tile label={t('Closing balance')} value={money2(closing)} tone="text-gold-light" hint={to ? `${t('as at')} ${formatDate(to)}` : undefined} />}
      </div>
      {rowFiltered && <div className="-mt-2 mb-5 text-[11px] text-white/40">{t('Opening and closing balances are hidden while the direction, project or search filter is on, because they would not add up.')}</div>}

      {/* ---- by month ---- */}
      <TableWrap>
        <thead>
          <tr>
            <th className="th">{t('Month')}</th>
            <th className="th text-right">{t('Cash in')}</th>
            <th className="th text-right">{t('Cash out')}</th>
            <th className="th text-right">{t('Net')}</th>
            <th className="th w-[28%]">{' '}</th>
            {!rowFiltered && <th className="th text-right">{t('Closing balance')}</th>}
          </tr>
        </thead>
        <tbody>
          {months.map((m) => (
            <tr key={m.key}>
              <td className="td font-medium text-white">{monthLabel(m.key)}</td>
              <td className="td text-right tabular-nums text-emerald-300">{money2(m.in)}</td>
              <td className="td text-right tabular-nums text-rose-300">{money2(m.out)}</td>
              <td className={`td text-right tabular-nums ${m.in - m.out < 0 ? 'text-rose-300' : 'text-white/80'}`}>{m.in - m.out < 0 ? '−' : ''}{money2(Math.abs(m.in - m.out))}</td>
              <td className="td"><div className="space-y-1"><Bar value={m.in} max={monthMax} tone="bg-emerald-400/70" /><Bar value={m.out} max={monthMax} tone="bg-rose-400/70" /></div></td>
              {!rowFiltered && <td className="td text-right tabular-nums text-white/80">{money2(m.closing)}</td>}
            </tr>
          ))}
          {!months.length && <tr><td className="td text-white/30" colSpan={rowFiltered ? 5 : 6}>{t('No cash movements match these filters.')}</td></tr>}
        </tbody>
      </TableWrap>

      {/* ---- where cash came from / went ---- */}
      <div className="grid gap-4 lg:grid-cols-2 mt-5">
        {[[t('Where the cash came from'), sources, 'bg-emerald-400/70', 'text-emerald-300', cashIn], [t('Where the cash went'), uses, 'bg-rose-400/70', 'text-rose-300', cashOut]].map(([title, list, tone, text, sum]) => (
          <Card key={title}>
            <div className="eyebrow mb-3">{title}</div>
            <div className="space-y-2.5">
              {list.slice(0, 8).map((s) => (
                <div key={s.code}>
                  <div className="flex items-baseline justify-between gap-3 text-sm">
                    <span className="truncate text-white/80" title={accountLabel(s.code)}>{account(s.code).name} <span className="font-mono text-[10px] text-gold/60">{s.code}</span></span>
                    <span className={`tabular-nums ${text}`}>{money2(s.amt)}</span>
                  </div>
                  <Bar value={s.amt} max={list[0].amt} tone={tone} />
                  <div className="text-[10px] text-white/30">{sum ? ((s.amt / sum) * 100).toFixed(1) : '0.0'}%</div>
                </div>
              ))}
              {!list.length && <div className="text-xs text-white/30">{t('Nothing in this view.')}</div>}
            </div>
          </Card>
        ))}
      </div>

      {/* ---- the movements ---- */}
      <SectionTitle icon={Wallet}>{t('Cash Movements')} · {rows.length}</SectionTitle>
      <TableWrap>
        <thead>
          <tr>
            <th className="th">{t('Entry')}</th>
            <th className="th">{t('Date')}</th>
            <th className="th">{t('Memo')}</th>
            <th className="th">{t('Project ID')}</th>
            <th className="th text-right">{t('In')}</th>
            <th className="th text-right">{t('Out')}</th>
            <th className="th text-right">{t('Balance')}</th>
          </tr>
        </thead>
        <tbody>
          {[...rows].reverse().map(({ entry, net, balance }) => (
            <tr key={entry.id}>
              <td className="td font-medium text-white">{entry.id}</td>
              <td className="td text-white/50">{entry.date}</td>
              <td className="td text-white/70">{entry.memo}</td>
              <td className="td font-mono text-xs text-gold/80">{entry.project || '—'}</td>
              <td className="td text-right tabular-nums whitespace-nowrap text-emerald-300">{net > 0 ? money2(net) : '—'}</td>
              <td className="td text-right tabular-nums whitespace-nowrap text-rose-300">{net < 0 ? money2(-net) : '—'}</td>
              <td className="td text-right tabular-nums whitespace-nowrap text-white/80">{money2(balance)}</td>
            </tr>
          ))}
          {!rows.length && (
            <tr><td className="td text-white/30" colSpan={7}>{anyFilter ? t('No cash movements match these filters.') : t('No cash movements posted yet.')}</td></tr>
          )}
        </tbody>
      </TableWrap>
    </div>
  )
}
