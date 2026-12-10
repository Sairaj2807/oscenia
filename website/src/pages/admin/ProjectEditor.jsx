import { useEffect, useMemo, useRef, useState } from 'react'
import { dict } from '../../i18n/dict'
import { EVENT_RADIUS } from '../../data/site'
import { adminApi } from './adminApi'
import ImageField from './ImageField'
import VideoField from './VideoField'

const TYPES = dict.en.contact.eventTypes
const FIELD = 'w-full rounded-lg border border-white/15 bg-navy-800 px-3 py-2 text-sm text-white placeholder:text-white/30 focus:border-gold focus:outline-none'

const slugOf = (s) =>
  s.toLowerCase().normalize('NFKD').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 60)

const asImage = (key, url) => (key ? { key, url } : null)

function blank() {
  return {
    client: '', slug: '', slugTouched: false, eventType: 0, logo: null, tile: null, hero: null, video: null,
    introEn: '', bodyEn: '', introId: '', bodyId: '', published: true, gallery: [],
  }
}

function fromProject(p) {
  return {
    client: p.client, slug: p.slug, slugTouched: true, eventType: p.event_type,
    logo: asImage(p.logo_key, p.logo_url), tile: asImage(p.tile_key, p.tile_url),
    hero: asImage(p.hero_key, p.hero_url), video: asImage(p.video_key, p.video_url),
    introEn: p.intro_en, bodyEn: p.body_en, introId: p.intro_id, bodyId: p.body_id,
    published: p.published, gallery: p.gallery.map((g) => ({ key: g.key, url: g.url })),
  }
}

function Field({ label, hint, children, count, max }) {
  return (
    <label className="block">
      <span className="mb-1 flex items-baseline justify-between text-sm font-medium text-white/90">
        {label}
        {max ? <span className="text-xs font-normal text-white/40">{count}/{max}</span> : null}
      </span>
      {hint && <span className="mb-1.5 block text-xs text-white/50">{hint}</span>}
      {children}
    </label>
  )
}

function Preview({ form }) {
  const hero = form.hero || form.tile
  const badge = (size) => (
    <span className={`flex shrink-0 items-center justify-center overflow-hidden rounded-full bg-gold-light font-medium text-navy-950 ${size}`}>
      {form.logo ? <img src={form.logo.url} alt="" className="h-[62%] w-[62%] object-contain" /> : 'Logo'}
    </span>
  )
  return (
    <div className="space-y-5">
      <div>
        <p className="mb-2 text-xs uppercase tracking-widest text-white/50">Services page tile</p>
        <figure className="relative aspect-[783/498] overflow-hidden bg-navy-700 shadow-lg" style={EVENT_RADIUS}>
          {form.tile && <img src={form.tile.url} alt="" className="h-full w-full object-cover" />}
          <div className="absolute inset-0 bg-gradient-to-t from-black/75 via-black/10 to-transparent" />
          <figcaption className="absolute inset-x-0 bottom-0 flex items-end justify-between gap-3 p-3">
            <div>
              <p className="text-base font-medium leading-tight text-white">{form.client || 'Brand name'}</p>
              <p className="mt-0.5 text-[10px] text-white/75">{TYPES[form.eventType]}</p>
            </div>
            {badge('h-8 w-8 text-[8px]')}
          </figcaption>
        </figure>
        <p className="mt-1 text-xs text-white/40">On the site the tile is grey until hovered; this shows its hover state.</p>
      </div>
      <div>
        <p className="mb-2 text-xs uppercase tracking-widest text-white/50">Case page</p>
        <figure className="relative h-44 overflow-hidden rounded-2xl border border-white/10 bg-navy-700">
          {hero && <img src={hero.url} alt="" className="h-full w-full object-cover" />}
          <div className="absolute inset-0 bg-gradient-to-t from-black/70 via-black/10 to-transparent" />
          <figcaption className="absolute inset-x-0 bottom-0 flex items-end justify-between gap-3 p-4">
            <div>
              <p className="text-2xl font-medium leading-none text-white">{form.client || 'Brand name'}</p>
              <p className="mt-1 text-xs text-white/85">{TYPES[form.eventType]}</p>
            </div>
            {badge('h-12 w-12 text-[10px]')}
          </figcaption>
        </figure>
        <p className="mx-auto mt-4 max-w-sm text-center text-xs text-white/80">{form.introEn || 'Introduction…'}</p>
        {form.gallery.length > 0 && (
          <div className="mt-4 flex gap-2 overflow-hidden">
            {form.gallery.slice(0, 5).map((g) => (
              <img key={g.key} src={g.url} alt="" className="aspect-[783/498] h-14 object-cover" style={EVENT_RADIUS} />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

// Create or edit one project. Both languages are required: the site shows the visitor's own.
export default function ProjectEditor({ project, onSaved, onCancel }) {
  const [form, setForm] = useState(() => (project ? fromProject(project) : blank()))
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [adding, setAdding] = useState(false)
  const fileInput = useRef(null)
  const start = useRef(JSON.stringify(form))
  const dirty = JSON.stringify(form) !== start.current
  const editing = Boolean(project)

  useEffect(() => {
    if (!dirty) return undefined
    const warn = (e) => e.preventDefault()
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [dirty])

  const set = (patch) => setForm((f) => ({ ...f, ...patch }))
  const problems = useMemo(() => {
    const out = []
    if (!form.client.trim()) out.push('Brand name')
    if (!form.slug) out.push('Page address')
    if (!form.tile) out.push('Tile image')
    if (!form.introEn.trim()) out.push('Introduction (English)')
    if (!form.bodyEn.trim()) out.push('Full story (English)')
    if (!form.introId.trim()) out.push('Introduction (Indonesian)')
    if (!form.bodyId.trim()) out.push('Full story (Indonesian)')
    return out
  }, [form])

  async function addPhotos(files) {
    setAdding(true)
    setError('')
    try {
      const added = []
      for (const file of files) {
        const stored = await adminApi.upload('image', file)
        added.push({ key: stored.key, url: URL.createObjectURL(file) })
      }
      setForm((f) => ({ ...f, gallery: [...f.gallery, ...added] }))
    } catch (e) {
      setError(e.message)
    } finally {
      setAdding(false)
      if (fileInput.current) fileInput.current.value = ''
    }
  }

  const move = (i, d) =>
    setForm((f) => {
      const g = [...f.gallery]
      const j = i + d
      if (j < 0 || j >= g.length) return f
      ;[g[i], g[j]] = [g[j], g[i]]
      return { ...f, gallery: g }
    })

  async function save(e) {
    e.preventDefault()
    if (problems.length) return setError(`Still needed: ${problems.join(', ')}.`)
    setSaving(true)
    setError('')
    const body = {
      slug: form.slug, client: form.client.trim(), event_type: Number(form.eventType),
      logo_key: form.logo?.key ?? null, tile_key: form.tile.key, hero_key: form.hero?.key ?? null, video_key: form.video?.key ?? null,
      intro_en: form.introEn, body_en: form.bodyEn, intro_id: form.introId, body_id: form.bodyId,
      published: form.published, gallery: form.gallery.map((g) => g.key),
    }
    try {
      const saved = editing ? await adminApi.update(project.id, body) : await adminApi.create(body)
      start.current = JSON.stringify(form)
      onSaved(saved)
    } catch (err) {
      setError(err.message)
      setSaving(false)
    }
  }

  function cancel() {
    if (dirty && !window.confirm('Discard your unsaved changes?')) return
    onCancel()
  }

  return (
    <form onSubmit={save} className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_380px]">
      <div className="space-y-6">
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Brand name">
            <input
              className={FIELD}
              value={form.client}
              maxLength={80}
              onChange={(e) => set({ client: e.target.value, ...(form.slugTouched ? {} : { slug: slugOf(e.target.value) }) })}
            />
          </Field>
          <Field label="Event type">
            <select className={FIELD} value={form.eventType} onChange={(e) => set({ eventType: Number(e.target.value) })}>
              {TYPES.map((t, i) => <option key={t} value={i}>{t}</option>)}
            </select>
          </Field>
        </div>
        <Field label="Page address" hint={editing ? 'Fixed once created: it is part of every link to the page.' : 'osceniaevents.com/services/…'}>
          <input
            className={`${FIELD} ${editing ? 'opacity-60' : ''}`}
            value={form.slug}
            disabled={editing}
            maxLength={60}
            onChange={(e) => set({ slug: slugOf(e.target.value), slugTouched: true })}
          />
        </Field>

        <div className="grid gap-6 sm:grid-cols-2">
          <ImageField label="Tile image" hint="Shown on the Services page. Required." value={form.tile} onChange={(v) => set({ tile: v })} />
          <ImageField label="Hero image" hint="Top of the case page. Uses the tile image if empty." optional value={form.hero} onChange={(v) => set({ hero: v })} />
        </div>
        <VideoField
          label="Video"
          hint="Plays silently when a visitor hovers over the tile, and with controls on the case page. H.264 MP4 or WebM, up to 100 MB. A short clip (10–20 MB) loads fastest."
          value={form.video}
          onChange={(v) => set({ video: v })}
        />
        <ImageField label="Logo" hint="Shown in the gold circle. PNG or WebP, transparent background." kind="logo" optional value={form.logo} onChange={(v) => set({ logo: v })} />

        <div className="grid gap-4 md:grid-cols-2">
          <div className="space-y-4">
            <p className="text-xs uppercase tracking-widest text-gold">English</p>
            <Field label="Introduction" count={form.introEn.length} max={400}>
              <textarea className={FIELD} rows={3} maxLength={400} value={form.introEn} onChange={(e) => set({ introEn: e.target.value })} />
            </Field>
            <Field label="Full story" count={form.bodyEn.length} max={4000}>
              <textarea className={FIELD} rows={7} maxLength={4000} value={form.bodyEn} onChange={(e) => set({ bodyEn: e.target.value })} />
            </Field>
          </div>
          <div className="space-y-4">
            <p className="text-xs uppercase tracking-widest text-gold">Bahasa Indonesia (required)</p>
            <Field label="Pengantar" count={form.introId.length} max={400}>
              <textarea className={FIELD} rows={3} maxLength={400} value={form.introId} onChange={(e) => set({ introId: e.target.value })} />
            </Field>
            <Field label="Kisah lengkap" count={form.bodyId.length} max={4000}>
              <textarea className={FIELD} rows={7} maxLength={4000} value={form.bodyId} onChange={(e) => set({ bodyId: e.target.value })} />
            </Field>
          </div>
        </div>

        <div>
          <p className="mb-1 text-sm font-medium text-white/90">Photos from the event</p>
          <p className="mb-3 text-xs text-white/50">Photos only (the video goes in its own slot above). They show as a grid on the case page and open larger when clicked. Order them with the arrows.</p>
          <ul className="flex flex-wrap gap-3">
            {form.gallery.map((g, i) => (
              <li key={g.key + i} className="w-36">
                <img src={g.url} alt="" className="aspect-[783/498] w-full object-cover" style={EVENT_RADIUS} />
                <div className="mt-1 flex justify-between text-xs text-white/70">
                  <button type="button" aria-label="Move earlier" disabled={i === 0} onClick={() => move(i, -1)} className="px-2 disabled:opacity-30">←</button>
                  <button type="button" onClick={() => set({ gallery: form.gallery.filter((_, j) => j !== i) })} className="text-rose-300">Remove</button>
                  <button type="button" aria-label="Move later" disabled={i === form.gallery.length - 1} onClick={() => move(i, 1)} className="px-2 disabled:opacity-30">→</button>
                </div>
              </li>
            ))}
            <li className="flex w-36 items-center">
              <button type="button" className="btn-pill px-4 py-2 text-xs" disabled={adding} onClick={() => fileInput.current?.click()}>
                {adding ? 'Uploading…' : '+ Add photos'}
              </button>
              <input ref={fileInput} type="file" multiple className="hidden" accept="image/jpeg,image/png,image/webp" onChange={(e) => addPhotos([...e.target.files])} />
            </li>
          </ul>
          {form.gallery.length >= 24 && <p className="mt-2 text-xs text-white/50">24 photos is the most a project can hold.</p>}
        </div>

        <label className="flex items-center gap-2 text-sm text-white/90">
          <input type="checkbox" checked={form.published} onChange={(e) => set({ published: e.target.checked })} />
          Published (visible on the website)
        </label>

        {error && <p role="alert" className="rounded-lg bg-rose-500/15 px-3 py-2 text-sm text-rose-200">{error}</p>}
        <div className="flex items-center gap-3">
          <button type="submit" className="btn-gold px-7 py-2.5 text-sm" disabled={saving}>{saving ? 'Saving…' : editing ? 'Save changes' : 'Create project'}</button>
          <button type="button" className="text-sm text-white/70 underline" onClick={cancel}>Cancel</button>
          {dirty && <span className="text-xs text-gold">Unsaved changes</span>}
        </div>
      </div>
      <aside className="lg:sticky lg:top-6 lg:self-start">
        <Preview form={form} />
      </aside>
    </form>
  )
}
