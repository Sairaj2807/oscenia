import { useEffect, useRef } from 'react'
import { useI18n } from '../i18n/LanguageContext'

// A photo at full size over the page. Escape or the backdrop closes it, the arrow keys (or the
// buttons) move between photos, and focus returns to the photo that opened it.
export default function Lightbox({ photos, index, onIndex, onClose }) {
  const { t } = useI18n()
  const closeBtn = useRef(null)
  const open = index !== null && index >= 0 && index < photos.length

  useEffect(() => {
    if (!open) return undefined
    const opener = document.activeElement
    closeBtn.current?.focus()
    const onKey = (e) => {
      if (e.key === 'Escape') onClose()
      else if (e.key === 'ArrowRight') onIndex((index + 1) % photos.length)
      else if (e.key === 'ArrowLeft') onIndex((index - 1 + photos.length) % photos.length)
    }
    window.addEventListener('keydown', onKey)
    const overflow = document.documentElement.style.overflow
    document.documentElement.style.overflow = 'hidden'
    return () => {
      window.removeEventListener('keydown', onKey)
      document.documentElement.style.overflow = overflow
      opener?.focus?.()
    }
    // Re-running on every photo change would steal focus back to the close button each time.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open])

  if (!open) return null
  const many = photos.length > 1
  const btn =
    'absolute flex h-11 w-11 items-center justify-center rounded-full bg-black/50 text-2xl text-white transition-colors hover:bg-black/80 focus:outline-none focus-visible:ring-2 focus-visible:ring-gold-light'

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={t.services.photoLabel}
      className="fixed inset-0 z-[100] flex items-center justify-center bg-black/90 p-4 sm:p-10"
      onClick={onClose}
    >
      <img
        src={photos[index]}
        alt=""
        className="max-h-full max-w-full rounded-lg object-contain shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      />
      <button ref={closeBtn} type="button" aria-label={t.common.close} className={`${btn} right-4 top-4`} onClick={onClose}>
        ×
      </button>
      {many && (
        <>
          <button
            type="button"
            aria-label={t.services.prev}
            className={`${btn} left-3 top-1/2 -translate-y-1/2`}
            onClick={(e) => {
              e.stopPropagation()
              onIndex((index - 1 + photos.length) % photos.length)
            }}
          >
            ‹
          </button>
          <button
            type="button"
            aria-label={t.services.next}
            className={`${btn} right-3 top-1/2 -translate-y-1/2`}
            onClick={(e) => {
              e.stopPropagation()
              onIndex((index + 1) % photos.length)
            }}
          >
            ›
          </button>
        </>
      )}
    </div>
  )
}
