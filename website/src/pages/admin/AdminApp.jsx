import { useCallback, useEffect, useState } from 'react'
import { dict } from '../../i18n/dict'
import { adminApi } from './adminApi'
import ProjectEditor from './ProjectEditor'
import { LogosPanel, TestimonialsPanel } from './SiteContent'

const TYPES = dict.en.contact.eventTypes
const FIELD = 'w-full rounded-lg border border-white/15 bg-navy-800 px-3 py-2 text-sm text-white focus:border-gold focus:outline-none'

function Shell({ admin, onSignOut, onPassword, children }) {
  return (
    <div className="min-h-screen bg-navy-900 text-white">
      <header className="border-b border-white/10">
        <div className="mx-auto flex max-w-content items-center justify-between gap-4 px-6 py-4">
          <div>
            <p className="font-serif text-xl">Oscenia <span className="text-gold">· Website admin</span></p>
          </div>
          {admin && (
            <div className="flex items-center gap-4 text-sm text-white/70">
              <span className="hidden sm:inline">{admin.email}</span>
              <button type="button" className="underline" onClick={onPassword}>Change password</button>
              <button type="button" className="btn-pill px-4 py-1.5 text-xs" onClick={onSignOut}>Sign out</button>
            </div>
          )}
        </div>
      </header>
      <main className="mx-auto max-w-content px-6 py-10">{children}</main>
    </div>
  )
}

function Login({ onDone }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      onDone(await adminApi.login(email, password))
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-navy-900 px-6 text-white">
      <form onSubmit={submit} className="w-full max-w-sm space-y-4 rounded-2xl border border-white/10 bg-navy-800 p-8">
        <p className="eyebrow">Website admin</p>
        <h1 className="font-serif text-3xl">Sign in</h1>
        <input className={FIELD} type="email" autoComplete="username" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        <input className={FIELD} type="password" autoComplete="current-password" placeholder="Password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        {error && <p role="alert" className="text-sm text-rose-300">{error}</p>}
        <button type="submit" className="btn-gold w-full justify-center py-2.5 text-sm" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button>
      </form>
    </div>
  )
}

function PasswordForm({ onClose }) {
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [msg, setMsg] = useState({ text: '', ok: false })
  async function submit(e) {
    e.preventDefault()
    try {
      await adminApi.changePassword(current, next)
      setMsg({ text: 'Password changed. Other sessions have been signed out.', ok: true })
      setCurrent('')
      setNext('')
    } catch (err) {
      setMsg({ text: err.message, ok: false })
    }
  }
  return (
    <form onSubmit={submit} className="mb-8 max-w-md space-y-3 rounded-2xl border border-white/10 bg-navy-800 p-5">
      <p className="text-sm font-medium">Change password</p>
      <input className={FIELD} type="password" autoComplete="current-password" placeholder="Current password" value={current} onChange={(e) => setCurrent(e.target.value)} required />
      <input className={FIELD} type="password" autoComplete="new-password" placeholder="New password (at least 12 characters)" minLength={12} value={next} onChange={(e) => setNext(e.target.value)} required />
      {msg.text && <p role="alert" className={`text-sm ${msg.ok ? 'text-emerald-300' : 'text-rose-300'}`}>{msg.text}</p>}
      <div className="flex gap-3">
        <button type="submit" className="btn-gold px-5 py-2 text-sm">Change</button>
        <button type="button" className="text-sm underline" onClick={onClose}>Close</button>
      </div>
    </form>
  )
}

function ProjectList({ onEdit, onNew }) {
  const [projects, setProjects] = useState(null)
  const [error, setError] = useState('')
  const [dragFrom, setDragFrom] = useState(null)

  const load = useCallback(async () => {
    try {
      setProjects(await adminApi.list())
    } catch (e) {
      setError(e.message)
    }
  }, [])
  useEffect(() => {
    load()
  }, [load])

  async function run(fn) {
    setError('')
    try {
      await fn()
    } catch (e) {
      setError(e.message)
      load()
    }
  }

  const reorder = (from, to) => {
    if (from === to || to < 0 || to >= projects.length) return
    const next = [...projects]
    next.splice(to, 0, next.splice(from, 1)[0])
    setProjects(next)
    run(async () => setProjects(await adminApi.reorder(next.map((p) => p.id))))
  }

  const toggle = (p) =>
    run(async () => {
      const saved = await adminApi.setPublished(p.id, !p.published)
      setProjects((all) => all.map((x) => (x.id === saved.id ? saved : x)))
    })

  const remove = (p) => {
    if (!window.confirm(`Delete “${p.client}”? Its page is removed from the website. (To keep it for later, hide it instead.)`)) return
    run(async () => {
      await adminApi.remove(p.id)
      setProjects((all) => all.filter((x) => x.id !== p.id))
    })
  }

  return (
    <>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-serif text-3xl">Services page projects</h1>
          <p className="mt-1 text-sm text-white/60">Drag to reorder, or use the arrows. Hidden projects stay here but are not on the website.</p>
        </div>
        <button type="button" className="btn-gold px-6 py-2.5 text-sm" onClick={onNew}>+ New project</button>
      </div>
      {error && <p role="alert" className="mb-4 rounded-lg bg-rose-500/15 px-3 py-2 text-sm text-rose-200">{error}</p>}
      {projects === null ? (
        <p className="text-white/60">Loading…</p>
      ) : (
        <ul className="space-y-2">
          {projects.map((p, i) => (
            <li
              key={p.id}
              draggable
              onDragStart={() => setDragFrom(i)}
              onDragOver={(e) => e.preventDefault()}
              onDrop={() => {
                if (dragFrom !== null) reorder(dragFrom, i)
                setDragFrom(null)
              }}
              className={`flex items-center gap-4 rounded-xl border border-white/10 bg-navy-800 p-3 ${p.published ? '' : 'opacity-60'}`}
            >
              <span className="hidden cursor-grab select-none text-white/30 sm:block" aria-hidden="true">⋮⋮</span>
              <img src={p.tile_url} alt="" className="aspect-[783/498] w-24 rounded object-cover sm:w-32" />
              <div className="min-w-0 flex-1">
                <p className="truncate font-medium">{p.client}</p>
                <p className="truncate text-xs text-white/60">{TYPES[p.event_type]} · /services/{p.slug}</p>
                <p className="mt-1 text-xs">
                  <span className={p.published ? 'text-emerald-300' : 'text-white/50'}>{p.published ? 'Published' : 'Hidden'}</span>
                </p>
              </div>
              <div className="flex flex-wrap items-center justify-end gap-x-3 gap-y-1 text-xs">
                <button type="button" aria-label="Move up" disabled={i === 0} onClick={() => reorder(i, i - 1)} className="px-1 text-base disabled:opacity-25">↑</button>
                <button type="button" aria-label="Move down" disabled={i === projects.length - 1} onClick={() => reorder(i, i + 1)} className="px-1 text-base disabled:opacity-25">↓</button>
                <button type="button" className="underline" onClick={() => onEdit(p)}>Edit</button>
                <button type="button" className="underline" onClick={() => toggle(p)}>{p.published ? 'Hide' : 'Show'}</button>
                <button type="button" className="text-rose-300 underline" onClick={() => remove(p)}>Delete</button>
              </div>
            </li>
          ))}
          {projects.length === 0 && <li className="text-white/60">No projects yet. Create the first one.</li>}
        </ul>
      )}
    </>
  )
}

export default function AdminApp() {
  const [admin, setAdmin] = useState(undefined) // undefined: checking · null: signed out
  const [view, setView] = useState({ name: 'list' })
  const [showPassword, setShowPassword] = useState(false)
  const [tab, setTab] = useState('projects')

  useEffect(() => {
    document.title = 'Website admin — Oscenia'
    let meta = document.querySelector('meta[name="robots"]')
    if (!meta) {
      meta = document.createElement('meta')
      meta.name = 'robots'
      document.head.appendChild(meta)
    }
    meta.content = 'noindex, nofollow'
    adminApi.me().then(setAdmin, () => setAdmin(null))
  }, [])

  if (admin === undefined) return <div className="min-h-screen bg-navy-900" />
  if (admin === null) return <Login onDone={(a) => { setAdmin(a); setView({ name: 'list' }) }} />

  const signOut = async () => {
    await adminApi.logout().catch(() => {})
    setAdmin(null)
  }

  return (
    <Shell admin={admin} onSignOut={signOut} onPassword={() => setShowPassword((v) => !v)}>
      {showPassword && <PasswordForm onClose={() => setShowPassword(false)} />}
      {view.name === 'list' && (
        <nav className="mb-8 flex gap-2 border-b border-white/10 pb-3 text-sm" aria-label="Website sections">
          {[
            ['projects', 'Services projects'],
            ['logos', 'Client logos'],
            ['testimonials', 'Testimonials'],
          ].map(([id, label]) => (
            <button
              key={id}
              type="button"
              onClick={() => setTab(id)}
              aria-current={tab === id ? 'page' : undefined}
              className={`rounded-full px-4 py-1.5 transition-colors ${tab === id ? 'bg-gold text-navy-950' : 'text-white/70 hover:text-white'}`}
            >
              {label}
            </button>
          ))}
        </nav>
      )}
      {view.name === 'list' && tab === 'logos' ? (
        <LogosPanel />
      ) : view.name === 'list' && tab === 'testimonials' ? (
        <TestimonialsPanel />
      ) : view.name === 'list' ? (
        <ProjectList onNew={() => setView({ name: 'edit', project: null })} onEdit={(p) => setView({ name: 'edit', project: p })} />
      ) : (
        <>
          <h1 className="mb-8 font-serif text-3xl">{view.project ? `Edit ${view.project.client}` : 'New project'}</h1>
          <ProjectEditor project={view.project} onSaved={() => setView({ name: 'list' })} onCancel={() => setView({ name: 'list' })} />
        </>
      )}
    </Shell>
  )
}
