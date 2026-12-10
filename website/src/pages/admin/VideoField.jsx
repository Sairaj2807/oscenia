import { useRef, useState } from 'react'
import { adminApi } from './adminApi'

const MAX_MB = 100

// One video slot: shows what is there, uploads a replacement, and can clear it. `value` is
// {key, url} or null.
export default function VideoField({ label, hint, value, onChange }) {
  const input = useRef(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function pick(file) {
    if (!file) return
    setError('')
    if (file.size > MAX_MB * 1024 * 1024) {
      setError(`That video is ${(file.size / 1048576).toFixed(0)} MB. The most is ${MAX_MB} MB: compress it first (H.264 MP4).`)
      if (input.current) input.current.value = ''
      return
    }
    setBusy(true)
    try {
      const stored = await adminApi.upload('video', file)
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
      <div className="flex items-start gap-3">
        <div className="aspect-[783/498] w-44 shrink-0 overflow-hidden rounded-lg border border-white/15 bg-navy-700">
          {value ? (
            <video src={value.url} controls muted preload="metadata" className="h-full w-full object-cover" />
          ) : (
            <div className="flex h-full items-center justify-center text-xs text-white/40">No video</div>
          )}
        </div>
        <div className="flex flex-col items-start gap-2">
          <button type="button" className="btn-pill px-4 py-1.5 text-xs" disabled={busy} onClick={() => input.current?.click()}>
            {busy ? 'Uploading… (can take a minute)' : value ? 'Replace' : 'Upload video'}
          </button>
          {value && !busy && (
            <button type="button" className="text-xs text-white/60 underline" onClick={() => onChange(null)}>
              Remove
            </button>
          )}
        </div>
        <input ref={input} type="file" className="hidden" accept="video/mp4,video/webm" onChange={(e) => pick(e.target.files?.[0])} />
      </div>
      {error && <p role="alert" className="mt-2 text-xs text-rose-300">{error}</p>}
    </div>
  )
}
