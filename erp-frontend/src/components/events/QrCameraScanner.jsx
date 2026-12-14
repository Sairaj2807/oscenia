// A live camera that reads QR codes: the check-in desk's real scanner.
//
// It opens the device camera (the back one on a phone), looks at the picture a few times a second
// and hands the text of the first QR it reads to onDetect. Where the browser can read QR codes
// itself (BarcodeDetector: Chrome and Edge on Android and recent desktop builds) it uses that;
// everywhere else (iPhone Safari, Firefox) it falls back to jsQR, a small pure-JavaScript decoder
// that is only downloaded when it is needed.
//
// Cameras need a secure page (https, or localhost) and the person's permission. When either is
// missing, or there is no camera, onUnavailable explains why and the desk falls back to typing
// or pasting a code and to search by name or phone. The camera is always released on unmount, and
// a code is reported once per second at most so a QR held in view does not fire a stream of scans.

import { useEffect, useRef, useState } from 'react'
import { Camera, CameraOff } from 'lucide-react'

const SCAN_EVERY_MS = 150
const SAME_CODE_MS = 1500

/** Why the camera could not start, in words a person at the desk can act on. */
export function cameraProblem(err) {
  const name = err?.name || ''
  if (!window.isSecureContext) return 'The camera needs a secure (https) page.'
  if (!navigator.mediaDevices?.getUserMedia) return 'This browser cannot open a camera.'
  if (name === 'NotAllowedError' || name === 'SecurityError') return 'Camera permission was refused. Allow it in the browser’s site settings, then try again.'
  if (name === 'NotFoundError' || name === 'OverconstrainedError') return 'No camera was found on this device.'
  if (name === 'NotReadableError' || name === 'AbortError') return 'The camera is busy in another app. Close it and try again.'
  return 'The camera could not be started.'
}

export default function QrCameraScanner({ onDetect, onUnavailable }) {
  const video = useRef(null)
  const canvas = useRef(null)
  const [state, setState] = useState('starting') // starting | scanning | failed
  const [message, setMessage] = useState('')
  // The latest callbacks, without restarting the camera each time the parent re-renders.
  const detect = useRef(onDetect)
  const unavailable = useRef(onUnavailable)
  detect.current = onDetect
  unavailable.current = onUnavailable

  useEffect(() => {
    let stopped = false
    let stream = null
    let timer = 0
    let last = { text: '', at: 0 }

    const fail = (err) => {
      if (stopped) return
      const why = cameraProblem(err)
      setMessage(why)
      setState('failed')
      unavailable.current?.(why)
    }

    const start = async () => {
      if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) return fail(null)
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: 'environment' }, width: { ideal: 1280 }, height: { ideal: 720 } },
          audio: false,
        })
      } catch (err) {
        return fail(err)
      }
      if (stopped) { stream.getTracks().forEach((t) => t.stop()); return }
      const el = video.current
      el.srcObject = stream
      el.setAttribute('playsinline', 'true') // iPhone Safari would otherwise open it full screen
      try { await el.play() } catch (err) { return fail(err) }
      setState('scanning')

      // The native reader if there is one; otherwise jsQR, fetched on first use.
      let read
      if ('BarcodeDetector' in window) {
        try {
          const formats = await window.BarcodeDetector.getSupportedFormats()
          if (formats.includes('qr_code')) {
            const detector = new window.BarcodeDetector({ formats: ['qr_code'] })
            read = async () => (await detector.detect(el))[0]?.rawValue || ''
          }
        } catch { /* fall through to jsQR */ }
      }
      if (!read) {
        const { default: jsQR } = await import('jsqr')
        const ctx = canvas.current.getContext('2d', { willReadFrequently: true })
        read = async () => {
          const w = el.videoWidth
          const h = el.videoHeight
          if (!w || !h) return ''
          // A smaller copy decodes much faster and still reads a QR held at a normal distance.
          const scale = Math.min(1, 640 / w)
          canvas.current.width = Math.round(w * scale)
          canvas.current.height = Math.round(h * scale)
          ctx.drawImage(el, 0, 0, canvas.current.width, canvas.current.height)
          const img = ctx.getImageData(0, 0, canvas.current.width, canvas.current.height)
          return jsQR(img.data, img.width, img.height, { inversionAttempts: 'dontInvert' })?.data || ''
        }
      }

      const tick = async () => {
        if (stopped) return
        try {
          const text = el.readyState >= 2 ? await read() : ''
          const now = Date.now()
          if (text && (text !== last.text || now - last.at > SAME_CODE_MS)) {
            last = { text, at: now }
            detect.current?.(text)
          }
        } catch { /* a frame that cannot be read is just skipped */ }
        if (!stopped) timer = window.setTimeout(tick, SCAN_EVERY_MS)
      }
      tick()
    }

    start()
    return () => {
      stopped = true
      window.clearTimeout(timer)
      stream?.getTracks().forEach((t) => t.stop())
      if (video.current) video.current.srcObject = null
    }
  }, [])

  if (state === 'failed') {
    return (
      <div role="alert" className="flex items-start gap-2 rounded-lg border border-amber-400/30 bg-amber-400/5 p-3 text-sm text-amber-200/90">
        <CameraOff size={16} className="mt-0.5 shrink-0" />
        <span>{message} You can still type a code below or search for the guest by name or phone.</span>
      </div>
    )
  }

  return (
    <div className="relative mx-auto aspect-[4/3] w-full max-w-md overflow-hidden rounded-xl border border-white/10 bg-black">
      <video ref={video} muted playsInline className="h-full w-full object-cover" aria-label="Camera view for scanning a guest’s QR code" />
      <canvas ref={canvas} className="hidden" />
      {/* A square to aim at. */}
      <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
        <div className="h-3/5 w-3/5 rounded-2xl border-2 border-gold/80 shadow-[0_0_0_9999px_rgba(0,0,0,0.35)]" />
      </div>
      {state === 'starting' && (
        <div className="absolute inset-0 flex items-center justify-center gap-2 bg-black/60 text-sm text-white/70">
          <Camera size={16} /> Starting the camera…
        </div>
      )}
    </div>
  )
}
