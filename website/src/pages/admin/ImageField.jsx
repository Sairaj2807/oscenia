import { useRef, useState } from 'react'
import { adminApi } from './adminApi'

// One image slot: shows what is there, uploads a replacement, and can clear an optional one.
// `value` is {key, url} or null. `kind` is the upload type: "image" or "logo".
export default function ImageField({ label, hint, value, onChange, kind = 'image', optional = false }) {
  const input = useRef(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function pick(file) {
    if (!file) return
    setBusy(true)
    setError('')
    try {
      // The site only serves an image once a saved project uses it, so until then the editor shows
      // the file from this computer.
      const stored = await adminApi.upload(kind, file)
      onChange({ key: stored.key, url: URL.createObjectURL(file) })
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
      if (input.current) input.current.value = ''
    }
  }

  return (
    <div>
      <p className="mb-1 text-sm font-medium text-white/90">{label}</p>
      {hint && <p className="mb-2 text-xs text-white/50">{hint}</p>}
      <div className="flex items-center gap-3">
        <div
          className={`flex items-center justify-center overflow-hidden border border-white/15 bg-navy-700 ${
            kind === 'logo' ? 'h-20 w-20 rounded-full bg-gold-light' : 'aspect-[783/498] w-44 rounded-lg'
          }`}
        >
          {value ? (
            <img src={value.url} alt="" className={`h-full w-full ${kind === 'logo' ? 'object-contain p-3' : 'object-cover'}`} />
          ) : (
            <span className="text-xs text-white/40">{kind === 'logo' ? 'Logo' : 'No image'}</span>
          )}
        </div>
        <div className="flex flex-col items-start gap-2">
          <button type="button" className="btn-pill px-4 py-1.5 text-xs" disabled={busy} onClick={() => input.current?.click()}>
            {busy ? 'Uploading…' : value ? 'Replace' : 'Upload'}
          </button>
          {optional && value && (
            <button type="button" className="text-xs text-white/60 underline" onClick={() => onChange(null)}>
              Remove
            </button>
          )}
        </div>
        <input
          ref={input}
          type="file"
          className="hidden"
          accept={kind === 'logo' ? 'image/png,image/webp' : 'image/jpeg,image/png,image/webp'}
          onChange={(e) => pick(e.target.files?.[0])}
        />
      </div>
      {error && <p role="alert" className="mt-2 text-xs text-rose-300">{error}</p>}
    </div>
  )
}
