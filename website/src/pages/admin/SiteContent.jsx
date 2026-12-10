import { useCallback, useEffect, useRef, useState } from 'react'
import { adminApi } from './adminApi'

const FIELD = 'w-full rounded-lg border border-white/15 bg-navy-800 px-3 py-2 text-sm text-white placeholder:text-white/30 focus:border-gold focus:outline-none'

// A list the admin can reorder, hide and delete. Shared by the logos and the testimonials: both
// load a list, show one row each, and change one row at a time.
function useList(load, reorderApi) {
  const [rows, setRows] = useState(null)
  const [error, setError] = useState('')
  const refresh = useCallback(async () => {
    try {
      setRows(await load())
    } catch (e) {
      setError(e.message)
    }
  }, [load])
  useEffect(() => {
    refresh()
  }, [refresh])
  const run = async (fn) => {
    setError('')
    try {
      await fn()
    } catch (e) {
      setError(e.message)
      refresh()
    }
  }
  const move = (i, d) => {
    const j = i + d
    if (j < 0 || j >= rows.length) return
    const next = [...rows]
    next.splice(j, 0, next.splice(i, 1)[0])
    setRows(next)
    run(async () => setRows(await reorderApi(next.map((r) => r.id))))
  }
  return { rows, setRows, error, setError, refresh, run, move }
}

const Errors = ({ error }) =>
  error ? <p role="alert" className="mb-4 rounded-lg bg-rose-500/15 px-3 py-2 text-sm text-rose-200">{error}</p> : null

// ---------------------------------------------------------------------------------------------
// Client and sponsor logos (the strip across the Home page)
// ---------------------------------------------------------------------------------------------

function LogoForm({ initial, onSave, onCancel }) {
  const [name, setName] = useState(initial?.name ?? '')
  const [logo, setLogo] = useState(initial ? { key: initial.logo_key, url: initial.logo_url } : null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const input = useRef(null)

  async function pick(file) {
    if (!file) return
    setBusy(true)
    setError('')
    try {
      const stored = await adminApi.upload('logo', file)
      setLogo({ key: stored.key, url: URL.createObjectURL(file) })
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
      if (input.current) input.current.value = ''
    }
  }

  async function submit(e) {
    e.preventDefault()
    if (!name.trim()) return setError('Enter the company name.')
    if (!logo) return setError('Upload the logo (PNG).')
    setBusy(true)
    try {
      await onSave({ name: name.trim(), logo_key: logo.key, published: initial?.published ?? true })
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="mb-6 flex flex-wrap items-end gap-4 rounded-2xl border border-white/10 bg-navy-800 p-4">
      <label className="block min-w-[14rem] flex-1">
        <span className="mb-1 block text-sm font-medium text-white/90">Company name</span>
        <input className={FIELD} value={name} maxLength={80} onChange={(e) => setName(e.target.value)} />
      </label>
      <div>
        <span className="mb-1 block text-sm font-medium text-white/90">Logo (PNG, transparent background)</span>
        <div className="flex items-center gap-3">
          <div className="flex h-14 w-32 items-center justify-center rounded-lg bg-paper p-2">
            {logo ? <img src={logo.url} alt="" className="max-h-full max-w-full object-contain" /> : <span className="text-xs text-black/40">No logo</span>}
          </div>
          <button type="button" className="btn-pill px-4 py-1.5 text-xs" disabled={busy} onClick={() => input.current?.click()}>
            {logo ? 'Replace' : 'Upload'}
          </button>
          <input ref={input} type="file" className="hidden" accept="image/png,image/webp" onChange={(e) => pick(e.target.files?.[0])} />
        </div>
      </div>
      <div className="flex items-center gap-3">
        <button type="submit" className="btn-gold px-6 py-2 text-sm" disabled={busy}>{initial ? 'Save' : 'Add logo'}</button>
        <button type="button" className="text-sm underline" onClick={onCancel}>Cancel</button>
      </div>
      {error && <p role="alert" className="w-full text-sm text-rose-300">{error}</p>}
    </form>
  )
}

export function LogosPanel() {
  const { rows, setRows, error, refresh, run, move } = useList(adminApi.logos, adminApi.reorderLogos)
  const [editing, setEditing] = useState(null) // null · 'new' · a row's id

  return (
    <>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-serif text-3xl">Client &amp; sponsor logos</h1>
          <p className="mt-1 text-sm text-white/60">The strip of logos across the Home page. PNG with a transparent background works best.</p>
        </div>
        <button type="button" className="btn-gold px-6 py-2.5 text-sm" onClick={() => setEditing('new')}>+ Add logo</button>
      </div>
      <Errors error={error} />
      {editing === 'new' && (
        <LogoForm
          onCancel={() => setEditing(null)}
          onSave={async (body) => {
            await adminApi.createLogo(body)
            setEditing(null)
            refresh()
          }}
        />
      )}
      {rows === null ? (
        <p className="text-white/60">Loading…</p>
      ) : (
        <ul className="space-y-2">
          {rows.map((r, i) =>
            editing === r.id ? (
              <li key={r.id}>
                <LogoForm
                  initial={r}
                  onCancel={() => setEditing(null)}
                  onSave={async (body) => {
                    const saved = await adminApi.updateLogo(r.id, body)
                    setRows((all) => all.map((x) => (x.id === saved.id ? saved : x)))
                    setEditing(null)
                  }}
                />
              </li>
            ) : (
              <li key={r.id} className={`flex items-center gap-4 rounded-xl border border-white/10 bg-navy-800 p-3 ${r.published ? '' : 'opacity-60'}`}>
                <div className="flex h-12 w-28 shrink-0 items-center justify-center rounded bg-paper p-2">
                  <img src={r.logo_url} alt="" className="max-h-full max-w-full object-contain" />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="truncate font-medium">{r.name}</p>
                  <p className={`text-xs ${r.published ? 'text-emerald-300' : 'text-white/50'}`}>{r.published ? 'Shown' : 'Hidden'}</p>
                </div>
                <div className="flex flex-wrap items-center justify-end gap-x-3 gap-y-1 text-xs">
                  <button type="button" aria-label="Move earlier" disabled={i === 0} onClick={() => move(i, -1)} className="px-1 text-base disabled:opacity-25">↑</button>
                  <button type="button" aria-label="Move later" disabled={i === rows.length - 1} onClick={() => move(i, 1)} className="px-1 text-base disabled:opacity-25">↓</button>
                  <button type="button" className="underline" onClick={() => setEditing(r.id)}>Edit</button>
                  <button
                    type="button"
                    className="underline"
                    onClick={() =>
                      run(async () => {
                        const saved = await adminApi.updateLogo(r.id, { name: r.name, logo_key: r.logo_key, published: !r.published })
                        setRows((all) => all.map((x) => (x.id === saved.id ? saved : x)))
                      })
                    }
                  >
                    {r.published ? 'Hide' : 'Show'}
                  </button>
                  <button
                    type="button"
                    className="text-rose-300 underline"
                    onClick={() => {
                      if (!window.confirm(`Delete the “${r.name}” logo?`)) return
                      run(async () => {
                        await adminApi.removeLogo(r.id)
                        setRows((all) => all.filter((x) => x.id !== r.id))
                      })
                    }}
                  >
                    Delete
                  </button>
                </div>
              </li>
            ),
          )}
          {rows.length === 0 && <li className="text-white/60">No logos yet. The Home page shows empty slots until you add one.</li>}
        </ul>
      )}
    </>
  )
}

// ---------------------------------------------------------------------------------------------
// Testimonials (the carousel on the Home page)
// ---------------------------------------------------------------------------------------------

function TestimonialForm({ initial, onSave, onCancel }) {
  const [quoteEn, setQuoteEn] = useState(initial?.quote_en ?? '')
  const [quoteId, setQuoteId] = useState(initial?.quote_id ?? '')
  const [author, setAuthor] = useState(initial?.author ?? '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(e) {
    e.preventDefault()
    if (!quoteEn.trim()) return setError('Enter the testimonial.')
    if (!author.trim()) return setError('Enter the company name.')
    setBusy(true)
    try {
      await onSave({ quote_en: quoteEn, quote_id: quoteId, author, published: initial?.published ?? true })
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="mb-6 space-y-4 rounded-2xl border border-white/10 bg-navy-800 p-4">
      <label className="block">
        <span className="mb-1 flex justify-between text-sm font-medium text-white/90">Testimonial (English)<span className="text-xs font-normal text-white/40">{quoteEn.length}/600</span></span>
        <textarea className={FIELD} rows={3} maxLength={600} value={quoteEn} onChange={(e) => setQuoteEn(e.target.value)} />
      </label>
      <label className="block">
        <span className="mb-1 flex justify-between text-sm font-medium text-white/90">Testimoni (Bahasa Indonesia, optional)<span className="text-xs font-normal text-white/40">{quoteId.length}/600</span></span>
        <textarea className={FIELD} rows={3} maxLength={600} value={quoteId} onChange={(e) => setQuoteId(e.target.value)} />
        <span className="mt-1 block text-xs text-white/50">If left empty, the Indonesian site shows the English text.</span>
      </label>
      <label className="block">
        <span className="mb-1 block text-sm font-medium text-white/90">Company name</span>
        <input className={FIELD} value={author} maxLength={120} onChange={(e) => setAuthor(e.target.value)} />
      </label>
      {error && <p role="alert" className="text-sm text-rose-300">{error}</p>}
      <div className="flex items-center gap-3">
        <button type="submit" className="btn-gold px-6 py-2 text-sm" disabled={busy}>{initial ? 'Save' : 'Add testimonial'}</button>
        <button type="button" className="text-sm underline" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  )
}

export function TestimonialsPanel() {
  const { rows, setRows, error, refresh, run, move } = useList(adminApi.testimonials, adminApi.reorderTestimonials)
  const [editing, setEditing] = useState(null)

  return (
    <>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-serif text-3xl">Client testimonials</h1>
          <p className="mt-1 text-sm text-white/60">The quotes that rotate on the Home page. If none are shown, the section is hidden.</p>
        </div>
        <button type="button" className="btn-gold px-6 py-2.5 text-sm" onClick={() => setEditing('new')}>+ Add testimonial</button>
      </div>
      <Errors error={error} />
      {editing === 'new' && (
        <TestimonialForm
          onCancel={() => setEditing(null)}
          onSave={async (body) => {
            await adminApi.createTestimonial(body)
            setEditing(null)
            refresh()
          }}
        />
      )}
      {rows === null ? (
        <p className="text-white/60">Loading…</p>
      ) : (
        <ul className="space-y-2">
          {rows.map((r, i) =>
            editing === r.id ? (
              <li key={r.id}>
                <TestimonialForm
                  initial={r}
                  onCancel={() => setEditing(null)}
                  onSave={async (body) => {
                    const saved = await adminApi.updateTestimonial(r.id, body)
                    setRows((all) => all.map((x) => (x.id === saved.id ? saved : x)))
                    setEditing(null)
                  }}
                />
              </li>
            ) : (
              <li key={r.id} className={`flex items-start gap-4 rounded-xl border border-white/10 bg-navy-800 p-3 ${r.published ? '' : 'opacity-60'}`}>
                <div className="min-w-0 flex-1">
                  <p className="line-clamp-3 text-sm text-white/90">“{r.quote_en}”</p>
                  <p className="mt-1 text-xs text-white/60">— {r.author} · <span className={r.published ? 'text-emerald-300' : 'text-white/50'}>{r.published ? 'Shown' : 'Hidden'}</span></p>
                </div>
                <div className="flex flex-wrap items-center justify-end gap-x-3 gap-y-1 text-xs">
                  <button type="button" aria-label="Move earlier" disabled={i === 0} onClick={() => move(i, -1)} className="px-1 text-base disabled:opacity-25">↑</button>
                  <button type="button" aria-label="Move later" disabled={i === rows.length - 1} onClick={() => move(i, 1)} className="px-1 text-base disabled:opacity-25">↓</button>
                  <button type="button" className="underline" onClick={() => setEditing(r.id)}>Edit</button>
                  <button
                    type="button"
                    className="underline"
                    onClick={() =>
                      run(async () => {
                        const saved = await adminApi.updateTestimonial(r.id, { quote_en: r.quote_en, quote_id: r.quote_id, author: r.author, published: !r.published })
                        setRows((all) => all.map((x) => (x.id === saved.id ? saved : x)))
                      })
                    }
                  >
                    {r.published ? 'Hide' : 'Show'}
                  </button>
                  <button
                    type="button"
                    className="text-rose-300 underline"
                    onClick={() => {
                      if (!window.confirm(`Delete this testimonial from ${r.author}?`)) return
                      run(async () => {
                        await adminApi.removeTestimonial(r.id)
                        setRows((all) => all.filter((x) => x.id !== r.id))
                      })
                    }}
                  >
                    Delete
                  </button>
                </div>
              </li>
            ),
          )}
          {rows.length === 0 && <li className="text-white/60">No testimonials yet.</li>}
        </ul>
      )}
    </>
  )
}
