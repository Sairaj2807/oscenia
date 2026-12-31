import { useEffect, useRef, useState } from 'react'
import { Eye, ImagePlus, PenLine, Plus, Save, Trash2, Upload } from 'lucide-react'
import Modal from './Modal'
import { Field, TextInput, Select } from './ui'
import { useStore } from '../store/useStore'
import { useT } from '../i18n'
import {
  LOGO_BLENDS, LOGO_FILTERS, applyDocumentSettings, resizeImageFile, withDefaults,
} from '../lib/docSettings'
import { buildInvoiceDoc } from '../lib/pdf'

const SAMPLE_INVOICE = {
  id: 'INV-SAMPLE', project: 'PRJ-001', status: 'Unpaid', due: '2027-01-15',
  type: 'Down Payment', amount: 25_000_000,
}

const MAX_SIGNATORIES = 6

function Section({ title, hint, children }) {
  return (
    <section className="rounded-lg border border-white/10 bg-white/[0.02] p-3 space-y-3">
      <div>
        <div className="text-[11px] uppercase tracking-wider text-gold/80">{title}</div>
        {hint && <div className="text-[11px] text-white/40 mt-0.5">{hint}</div>}
      </div>
      {children}
    </section>
  )
}

function Slider({ label, value, min, max, step = 1, onChange, unit = '' }) {
  return (
    <label className="block">
      <div className="flex justify-between text-[11px] text-white/45 mb-1">
        <span>{label}</span><span className="tabular-nums">{value}{unit}</span>
      </div>
      <input
        type="range" min={min} max={max} step={step} value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="w-full accent-[#C6A15B]"
      />
    </label>
  )
}

function ColorInput({ label, value, onChange }) {
  return (
    <Field label={label}>
      <div className="flex items-center gap-2">
        <input
          type="color" value={value} onChange={(e) => onChange(e.target.value.toUpperCase())}
          className="h-10 w-12 rounded border border-white/10 bg-transparent p-0.5 cursor-pointer"
        />
        <TextInput value={value} onChange={(e) => onChange(e.target.value)} maxLength={7} className="font-mono" />
      </div>
    </Field>
  )
}

// A small pad to draw a signature with a mouse, finger or stylus.
function SignaturePad({ onDone, onCancel }) {
  const t = useT()
  const ref = useRef(null)
  const drawing = useRef(false)
  const [dirty, setDirty] = useState(false)

  const point = (e) => {
    const r = ref.current.getBoundingClientRect()
    return [(e.clientX - r.left) * (ref.current.width / r.width), (e.clientY - r.top) * (ref.current.height / r.height)]
  }
  const down = (e) => {
    drawing.current = true
    ref.current.setPointerCapture?.(e.pointerId)
    const ctx = ref.current.getContext('2d')
    const [x, y] = point(e)
    ctx.beginPath()
    ctx.moveTo(x, y)
  }
  const move = (e) => {
    if (!drawing.current) return
    const ctx = ref.current.getContext('2d')
    ctx.lineWidth = 3
    ctx.lineCap = 'round'
    ctx.lineJoin = 'round'
    ctx.strokeStyle = '#111827'
    const [x, y] = point(e)
    ctx.lineTo(x, y)
    ctx.stroke()
    setDirty(true)
  }
  const up = () => { drawing.current = false }
  const clear = () => {
    const c = ref.current
    c.getContext('2d').clearRect(0, 0, c.width, c.height)
    setDirty(false)
  }

  return (
    <div className="space-y-2">
      <canvas
        ref={ref} width={560} height={200}
        onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerLeave={up}
        className="w-full rounded-lg bg-white touch-none cursor-crosshair"
        aria-label={t('Signature pad')}
      />
      <div className="flex gap-2 justify-end">
        <button type="button" onClick={onCancel} className="btn-ghost text-xs">{t('Cancel')}</button>
        <button type="button" onClick={clear} className="btn-ghost text-xs">{t('Clear')}</button>
        <button type="button" disabled={!dirty} onClick={() => onDone(ref.current.toDataURL('image/png'))} className="btn-gold text-xs">
          {t('Use this signature')}
        </button>
      </div>
    </div>
  )
}

function SignatoryEditor({ person, onChange, onRemove }) {
  const t = useT()
  const [drawing, setDrawing] = useState(false)
  const fileRef = useRef(null)

  const upload = async (file) => {
    if (!file) return
    try {
      onChange({ signature: await resizeImageFile(file, { max: 500 }) })
    } catch { /* unreadable file: leave the signature as it was */ }
  }

  return (
    <div className="rounded-lg border border-white/10 p-3 space-y-2">
      <div className="grid sm:grid-cols-3 gap-2">
        <TextInput value={person.label} onChange={(e) => onChange({ label: e.target.value })} placeholder={t('Line label, e.g. Approved by')} maxLength={80} />
        <TextInput value={person.name} onChange={(e) => onChange({ name: e.target.value })} placeholder={t('Name')} maxLength={120} />
        <TextInput value={person.title} onChange={(e) => onChange({ title: e.target.value })} placeholder={t('Title')} maxLength={120} />
      </div>
      {drawing ? (
        <SignaturePad onCancel={() => setDrawing(false)} onDone={(signature) => { onChange({ signature }); setDrawing(false) }} />
      ) : (
        <div className="flex flex-wrap items-center gap-3">
          <div className="h-14 w-40 rounded bg-white/90 flex items-center justify-center overflow-hidden">
            {person.signature
              ? <img src={person.signature} alt="" className="max-h-full max-w-full" />
              : <span className="text-[10px] text-slate-400">{t('No signature yet')}</span>}
          </div>
          <button type="button" onClick={() => setDrawing(true)} className="btn-ghost text-xs"><PenLine size={13} /> {t('Draw')}</button>
          <button type="button" onClick={() => fileRef.current?.click()} className="btn-ghost text-xs"><Upload size={13} /> {t('Upload')}</button>
          <input ref={fileRef} type="file" accept="image/*" hidden onChange={(e) => { upload(e.target.files?.[0]); e.target.value = '' }} />
          {person.signature && (
            <button type="button" onClick={() => onChange({ signature: null })} className="text-xs text-white/40 hover:text-rose-300">{t('Remove picture')}</button>
          )}
          <label className="ml-auto inline-flex items-center gap-1.5 text-xs text-white/60">
            <input type="checkbox" checked={person.enabled !== false} onChange={(e) => onChange({ enabled: e.target.checked })} />
            {t('Print on documents')}
          </label>
          <button type="button" onClick={onRemove} className="text-white/35 hover:text-rose-300" aria-label={t('Delete signatory')}><Trash2 size={15} /></button>
        </div>
      )}
    </div>
  )
}

export default function DocumentSettingsModal({ onClose }) {
  const t = useT()
  const saved = useStore((s) => s.documentSettings)
  const save = useStore((s) => s.saveDocumentSettings)
  const [draft, setDraft] = useState(() => withDefaults(saved))
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [previewUrl, setPreviewUrl] = useState('')
  const logoRef = useRef(null)
  const letterRef = useRef(null)

  const set = (patch) => setDraft((d) => ({ ...d, ...patch }))

  // A preview applies the draft to the PDF generator; leaving without saving puts the saved look back.
  useEffect(() => () => { applyDocumentSettings(useStore.getState().documentSettings) }, [])
  useEffect(() => () => { if (previewUrl) URL.revokeObjectURL(previewUrl) }, [previewUrl])

  const pickImage = async (file, key, options) => {
    if (!file) return
    setError('')
    try {
      set({ [key]: await resizeImageFile(file, options) })
    } catch (e) {
      setError(e.message || t('That picture could not be read.'))
    }
  }

  const preview = async () => {
    setError('')
    try {
      await applyDocumentSettings(draft)
      const doc = buildInvoiceDoc(SAMPLE_INVOICE, 'Sample event', 'Sample client', 'Jl. Contoh No. 1, Jakarta 12345')
      setPreviewUrl(URL.createObjectURL(doc.output('blob')))
    } catch (e) {
      setError(e.message || t('The preview could not be drawn.'))
    }
  }

  const submit = async () => {
    setBusy(true)
    setError('')
    // An empty picture is sent as "" (clear it); the server keeps anything not sent.
    const body = { ...draft, logoData: draft.logoData || '', letterheadData: draft.letterheadData || '' }
    const res = await save(body)
    setBusy(false)
    if (res?.ok) onClose()
    else setError(res?.error?.message || t('Could not save.'))
  }

  const addPerson = () => set({
    signatories: [...draft.signatories, {
      id: `s${Date.now().toString(36)}`, label: 'Authorized Signature', name: '', title: '', signature: null, enabled: true,
    }],
  })
  const patchPerson = (id, patch) => set({
    signatories: draft.signatories.map((p) => (p.id === id ? { ...p, ...patch } : p)),
  })

  return (
    <Modal
      title="Document look"
      subtitle={t('Logo, colours, payment details and signatures printed on invoices and quotations. Applies to documents from now on: quotations already sent and invoices already raised keep the look they were issued with.')}
      size="2xl"
      onClose={onClose}
      footer={
        <>
          <button onClick={preview} className="btn-ghost mr-auto"><Eye size={14} /> {t('Preview invoice')}</button>
          {error && <span className="text-xs text-rose-300 self-center">{error}</span>}
          <button onClick={onClose} className="btn-ghost">{t('Cancel')}</button>
          <button onClick={submit} disabled={busy} className="btn-gold"><Save size={14} /> {busy ? t('Saving…') : t('Save')}</button>
        </>
      }
    >
      {previewUrl && (
        <div className="space-y-2">
          <iframe title="Invoice preview" src={previewUrl} className="w-full h-[480px] rounded-lg bg-white" />
          <button onClick={() => setPreviewUrl('')} className="text-xs text-white/50 hover:text-white">{t('Close preview')}</button>
        </div>
      )}

      <Section title={t('Brand and logo')}>
        <div className="flex flex-wrap items-center gap-3">
          <div className="h-16 w-40 rounded bg-navy-900 border border-white/10 flex items-center justify-center overflow-hidden">
            {draft.logoData ? <img src={draft.logoData} alt="" className="max-h-full max-w-full" /> : <span className="text-[10px] text-white/30">{t('No logo')}</span>}
          </div>
          <button type="button" onClick={() => logoRef.current?.click()} className="btn-ghost text-xs"><ImagePlus size={13} /> {t('Upload logo')}</button>
          <input ref={logoRef} type="file" accept="image/*" hidden onChange={(e) => { pickImage(e.target.files?.[0], 'logoData', { max: 600 }); e.target.value = '' }} />
          {draft.logoData && <button type="button" onClick={() => set({ logoData: null })} className="text-xs text-white/40 hover:text-rose-300">{t('Remove')}</button>}
        </div>
        {draft.logoData && (
          <div className="grid sm:grid-cols-2 gap-3">
            <Slider label={t('Logo size')} value={draft.logoHeight} min={20} max={120} onChange={(v) => set({ logoHeight: v })} />
            <Slider label={t('Move right')} value={draft.logoOffsetX} min={-60} max={80} onChange={(v) => set({ logoOffsetX: v })} />
            <Slider label={t('Move down')} value={draft.logoOffsetY} min={-40} max={40} onChange={(v) => set({ logoOffsetY: v })} />
            <Slider label={t('Watermark strength')} value={draft.watermarkOpacity} min={0} max={20} unit="%" onChange={(v) => set({ watermarkOpacity: v })} />
            <Field label="Colour treatment">
              <Select value={draft.logoFilter} onChange={(e) => set({ logoFilter: e.target.value })}>
                {LOGO_FILTERS.map(([k, l]) => <option key={k} value={k}>{t(l)}</option>)}
              </Select>
            </Field>
            <Field label="Background">
              <Select value={draft.logoBlend} onChange={(e) => set({ logoBlend: e.target.value })}>
                {LOGO_BLENDS.map(([k, l]) => <option key={k} value={k}>{t(l)}</option>)}
              </Select>
            </Field>
            <label className="inline-flex items-center gap-2 text-xs text-white/60">
              <input type="checkbox" checked={draft.watermarkOn} onChange={(e) => set({ watermarkOn: e.target.checked })} />
              {t('Faint watermark of the logo behind the page')}
            </label>
            <label className="inline-flex items-center gap-2 text-xs text-white/60">
              <input type="checkbox" checked={draft.showBrandText} onChange={(e) => set({ showBrandText: e.target.checked })} />
              {t('Also print the OSCENIA name beside the logo')}
            </label>
          </div>
        )}
      </Section>

      <Section title={t('Colours and letterhead')}>
        <div className="grid sm:grid-cols-3 gap-3">
          <ColorInput label="Header colour" value={draft.primaryColor} onChange={(v) => set({ primaryColor: v })} />
          <ColorInput label="Accent colour" value={draft.accentColor} onChange={(v) => set({ accentColor: v })} />
          <ColorInput label="Paper colour" value={draft.paperColor} onChange={(v) => set({ paperColor: v })} />
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <button type="button" onClick={() => letterRef.current?.click()} className="btn-ghost text-xs"><ImagePlus size={13} /> {t('Upload letterhead / background')}</button>
          <input ref={letterRef} type="file" accept="image/*" hidden onChange={(e) => { pickImage(e.target.files?.[0], 'letterheadData', { max: 1500, type: 'image/jpeg', quality: 0.75 }); e.target.value = '' }} />
          {draft.letterheadData && (
            <>
              <img src={draft.letterheadData} alt="" className="h-14 rounded border border-white/10" />
              <button type="button" onClick={() => set({ letterheadData: null })} className="text-xs text-white/40 hover:text-rose-300">{t('Remove')}</button>
            </>
          )}
        </div>
        {draft.letterheadData && (
          <Slider label={t('Letterhead strength')} value={draft.letterheadOpacity} min={3} max={100} unit="%" onChange={(v) => set({ letterheadOpacity: v })} />
        )}
      </Section>

      <Section title={t('Company (sender)')} hint={t('Printed as FROM on every quotation and invoice. Each client’s own address is kept on the client (CRM).')}>
        <div className="grid gap-3">
          <Field label="Company name"><TextInput value={draft.companyName} maxLength={160} onChange={(e) => set({ companyName: e.target.value })} /></Field>
          <Field label="Company address / Tax ID / notes">
            <textarea value={draft.companyAddress} maxLength={1000} rows={3} onChange={(e) => set({ companyAddress: e.target.value })}
              placeholder={t('Street, city, postal code · NPWP')}
              className="w-full rounded-lg border border-white/10 bg-navy-900 p-2.5 text-sm text-white/85 focus:border-gold/50 outline-none resize-y" />
          </Field>
        </div>
      </Section>

      <Section title={t('Payment information')} hint={t('Printed in a box on invoices when at least one field is filled in.')}>
        <div className="grid sm:grid-cols-3 gap-3">
          <Field label="Bank name"><TextInput value={draft.bankName} maxLength={120} onChange={(e) => set({ bankName: e.target.value })} /></Field>
          <Field label="Account name"><TextInput value={draft.bankAccountName} maxLength={160} onChange={(e) => set({ bankAccountName: e.target.value })} /></Field>
          <Field label="Account no."><TextInput value={draft.bankAccountNo} maxLength={64} onChange={(e) => set({ bankAccountNo: e.target.value })} /></Field>
        </div>
      </Section>

      <Section title={t('Footer contacts')} hint={t('One line at the bottom of every page.')}>
        <div className="grid sm:grid-cols-3 gap-3">
          <Field label="WhatsApp"><TextInput value={draft.contactWhatsapp} maxLength={64} onChange={(e) => set({ contactWhatsapp: e.target.value })} /></Field>
          <Field label="Email"><TextInput value={draft.contactEmail} maxLength={160} onChange={(e) => set({ contactEmail: e.target.value })} /></Field>
          <Field label="Website"><TextInput value={draft.contactWebsite} maxLength={160} onChange={(e) => set({ contactWebsite: e.target.value })} /></Field>
        </div>
      </Section>

      <Section title={t('Signatures')} hint={t('Saved once, printed on every invoice and quotation while switched on.')}>
        {draft.signatories.map((p) => (
          <SignatoryEditor
            key={p.id} person={p}
            onChange={(patch) => patchPerson(p.id, patch)}
            onRemove={() => set({ signatories: draft.signatories.filter((x) => x.id !== p.id) })}
          />
        ))}
        <div className="flex flex-wrap items-center gap-4">
          <button type="button" onClick={addPerson} disabled={draft.signatories.length >= MAX_SIGNATORIES} className="btn-ghost text-xs">
            <Plus size={13} /> {t('Add signatory')}
          </button>
          <div className="min-w-[200px] flex-1 max-w-xs">
            <Slider label={t('Signature size')} value={draft.signatureScale} min={80} max={160} unit="%" onChange={(v) => set({ signatureScale: v })} />
          </div>
        </div>
      </Section>
    </Modal>
  )
}
