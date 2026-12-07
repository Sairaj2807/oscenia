// Role permissions (CEO): which screens each role may open. The shipped choice for every role is
// kept on the server; what is saved here replaces it for that role, and "Reset" brings it back.
// Taking a screen away also closes its data on the server, not just the menu entry.
import { useCallback, useEffect, useMemo, useState } from 'react'
import { Save, RotateCcw, Lock } from 'lucide-react'
import { PageHeader, Card, Badge, TableWrap } from '../components/ui'
import { useStore } from '../store/useStore'
import { permissionsApi } from '../lib/permissionsApi'
import { useT } from '../i18n'

const same = (a, b) => a.size === b.size && [...a].every((x) => b.has(x))

export default function Permissions() {
  const t = useT()
  const live = useStore((s) => s.hydrated)
  const pushToast = useStore((s) => s.pushToast)
  const [matrix, setMatrix] = useState(null) // { modules: [{key,label,group}], roles: [...] }
  const [draft, setDraft] = useState({}) // role -> Set of module keys
  const [failed, setFailed] = useState(false)
  const [busy, setBusy] = useState(false)

  const adopt = useCallback((next) => {
    setMatrix(next)
    setDraft(Object.fromEntries(next.roles.map((r) => [r.role, new Set(r.modules)])))
  }, [])

  const load = useCallback(async () => {
    try {
      adopt(await permissionsApi.matrix())
      setFailed(false)
    } catch {
      setFailed(true)
    }
  }, [adopt])
  useEffect(() => { if (live) load() }, [live, load])

  const editable = useMemo(() => (matrix?.roles || []).filter((r) => !r.locked), [matrix])
  const dirty = useMemo(
    () => editable.filter((r) => draft[r.role] && !same(draft[r.role], new Set(r.modules))),
    [editable, draft],
  )
  const empty = dirty.filter((r) => draft[r.role].size === 0)
  const groups = useMemo(() => {
    const out = []
    for (const m of matrix?.modules || []) {
      let g = out.find((x) => x.name === m.group)
      if (!g) out.push((g = { name: m.group, items: [] }))
      g.items.push(m)
    }
    return out
  }, [matrix])

  const toggle = (role, key) => setDraft((d) => {
    const next = new Set(d[role])
    if (next.has(key)) next.delete(key)
    else next.add(key)
    return { ...d, [role]: next }
  })

  const save = async () => {
    setBusy(true)
    let latest = matrix
    try {
      for (const r of dirty) {
        // One role at a time: each save is audited on its own and the reply is the whole matrix.
        latest = await permissionsApi.saveRole(r.role, [...draft[r.role]])
      }
      adopt(latest)
      pushToast({ title: 'Permissions saved', body: dirty.map((r) => r.label).join(', '), kind: 'finance' })
    } catch (err) {
      pushToast({ title: 'Could not save', body: err.message, kind: 'redflag' })
      await load()
    } finally {
      setBusy(false)
    }
  }

  const reset = async (r) => {
    setBusy(true)
    try {
      adopt(await permissionsApi.resetRole(r.role))
      pushToast({ title: 'Back to the standard screens', body: r.label, kind: 'finance' })
    } catch (err) {
      pushToast({ title: 'Could not reset', body: err.message, kind: 'redflag' })
    } finally {
      setBusy(false)
    }
  }

  if (!live) {
    return (
      <div className="animate-fade-up">
        <PageHeader eyebrow="Administration" title="Role permissions" subtitle="Which screens each role may open." />
        <Card className="text-sm text-white/55">{t('Managing permissions needs the server: sign in to see and change the real ones.')}</Card>
      </div>
    )
  }

  const roles = matrix?.roles || []

  return (
    <div className="animate-fade-up">
      <PageHeader
        eyebrow="Administration"
        title="Role permissions"
        subtitle="Choose which screens each role may open. Taking one away also closes its data on the server, not just the menu."
      />
      {failed && <Card className="mb-4 border-rose-500/30 text-sm text-rose-200">{t('The permissions could not be loaded. Try again shortly.')}</Card>}

      <Card className="mb-4 text-xs leading-relaxed text-white/55">
        <ul className="list-disc space-y-1 pl-4">
          <li>{t('The CEO always keeps every screen, and Users and Role permissions stay with the CEO only.')}</li>
          <li>{t('A change applies to the server straight away. People who already have the app open see their menu update when they return to the tab, or on their next sign-in.')}</li>
          <li>{t('This page controls which screens a role can open. Who may approve or pay inside a screen is not changed here.')}</li>
          <li>{t('Every change is recorded in the audit log with who made it.')}</li>
        </ul>
      </Card>

      <TableWrap>
        <thead>
          <tr>
            <th className="th text-left">{t('Screen')}</th>
            {roles.map((r) => (
              <th key={r.role} className="th text-center align-bottom">
                <div className="text-white/85">{t(r.label)}</div>
                {r.locked
                  ? <div className="mt-1 inline-flex items-center gap-1 text-[10px] font-normal text-white/40"><Lock size={10} /> {t('always everything')}</div>
                  : (
                    <div className="mt-1 flex items-center justify-center gap-2 text-[10px] font-normal">
                      {r.customised && <Badge>{t('Customised')}</Badge>}
                      {r.customised && (
                        <button type="button" disabled={busy} onClick={() => reset(r)} className="inline-flex items-center gap-1 text-white/45 hover:text-gold-light" title={t('Back to the standard screens for this role')}>
                          <RotateCcw size={10} /> {t('Reset')}
                        </button>
                      )}
                    </div>
                  )}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {groups.map((g) => (
            <GroupRows key={g.name} group={g} roles={roles} draft={draft} busy={busy} toggle={toggle} t={t} />
          ))}
        </tbody>
      </TableWrap>

      {roles.some((r) => r.customised) && (
        <p className="mt-3 text-[11px] text-white/35">
          {roles.filter((r) => r.customised).map((r) => `${t(r.label)}: ${t('changed')}${r.updatedBy ? ` ${t('by')} ${r.updatedBy}` : ''}${r.updatedAt ? ` · ${String(r.updatedAt).slice(0, 10)}` : ''}`).join('   |   ')}
        </p>
      )}

      <div className="sticky bottom-4 mt-5 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-white/10 bg-navy-900/90 px-4 py-3 backdrop-blur">
        <div className="text-xs text-white/55">
          {empty.length
            ? <span className="text-amber-300">{t('Every role needs at least one screen:')} {empty.map((r) => t(r.label)).join(', ')}.</span>
            : dirty.length
              ? `${dirty.length} ${t(dirty.length === 1 ? 'role has unsaved changes' : 'roles have unsaved changes')}: ${dirty.map((r) => t(r.label)).join(', ')}`
              : t('No unsaved changes.')}
        </div>
        <div className="flex gap-2">
          <button type="button" className="btn-ghost" disabled={!dirty.length || busy} onClick={() => matrix && adopt(matrix)}>{t('Discard')}</button>
          <button type="button" className="btn-gold" disabled={!dirty.length || empty.length > 0 || busy} onClick={save}>
            <Save size={15} /> {t(busy ? 'Saving…' : 'Save changes')}
          </button>
        </div>
      </div>
    </div>
  )
}

function GroupRows({ group, roles, draft, busy, toggle, t }) {
  return (
    <>
      <tr className="bg-white/[0.03]">
        <td colSpan={roles.length + 1} className="td text-[10px] uppercase tracking-wider text-white/40">{t(group.name)}</td>
      </tr>
      {group.items.map((m) => (
        <tr key={m.key} className="border-t border-white/5">
          <td className="td text-white/85">{t(m.label)}</td>
          {roles.map((r) => {
            const on = r.locked ? true : draft[r.role]?.has(m.key) ?? false
            return (
              <td key={r.role} className="td text-center">
                <input
                  type="checkbox"
                  className="h-4 w-4 accent-gold disabled:opacity-40"
                  checked={on}
                  disabled={r.locked || busy}
                  onChange={() => toggle(r.role, m.key)}
                  aria-label={`${t(m.label)} — ${t(r.label)}`}
                />
              </td>
            )
          })}
        </tr>
      ))}
    </>
  )
}
