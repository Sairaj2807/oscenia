import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { CLIENTS } from '../data/site'
import { useLogos } from '../data/portfolio'

// The client strip: a band of warm paper laid straight across the hero's film,
// with the client marks travelling through it.
//
// CLIENTS entries fall back to their name set in the brand serif where no logo
// file exists yet — drop a file in /public and set `logo` to swap a name for a
// mark, without touching this component.
//
// TODO: client names are blank pending client confirmation. Add the company
// name and logo per client in data/site.js with the same styling and animation
// once confirmed. Until then each blank entry renders an invisible fixed-width
// slot so the band keeps its spacing and the loop runs unchanged.
//
// How the loop stays seamless
// ---------------------------
// The track holds two identical groups side by side, and slides left by exactly one group's
// width, so the picture at the end of a cycle is the picture at its start. That only holds if
// the numbers are true, so they are measured, never guessed:
//   - Spacing is padding on every item (not `gap`), so a group is exactly n items wide. With
//     `gap` the space after a group's last item belongs to nobody, and "half the track" falls
//     half a gap short of one group: the strip snapped back by 48px every loop.
//   - A group is the list repeated until it is at least as wide as the strip. Otherwise, once
//     the strip is wider than a group, the right end of the track slides into view and shows
//     blank paper. This is re-measured whenever the strip or the logos change size.
//   - Nothing moves until every logo has loaded. An image that has not loaded has no width, so
//     measuring then gives a group that is far too short and a distance that is wrong the moment
//     the images arrive (the strip used to start empty and then pop in, mid-slide). The strip
//     fades in once it is measured, and a logo that fails to load is dropped.
//   - The slide is a Web Animation (not a CSS keyframe in percent), so its distance is the
//     measured pixel width and, when the strip is resized, it carries on from where it was.

// Same pace as the old 38-second loop, in pixels per second (the logos are smaller on a phone).
const SPEED_WIDE = 49
const SPEED_NARROW = 37
const WIDE_QUERY = '(min-width: 640px)'
const REDUCED_QUERY = '(prefers-reduced-motion: reduce)'

export default function LogoMarquee() {
  // The admin's logos, once the API has answered with at least one; until then, and if there are
  // none, the placeholder slots above.
  const logos = useLogos()
  const source = useMemo(
    () => (logos?.length ? logos.map((l) => ({ name: l.name, logo: l.logo_url })) : CLIENTS),
    [logos],
  )
  // A logo whose file will not load is left out rather than leaving an empty slot in the loop.
  const [failed, setFailed] = useState(() => new Set())
  const clients = useMemo(() => source.filter((c) => !(c.logo && failed.has(c.logo))), [source, failed])
  const signature = clients.map((c) => c.logo || c.name || '').join('|')

  const box = useRef(null)
  const track = useRef(null)
  const anim = useRef(null)
  const distance = useRef(0)
  const frame = useRef(0)
  // How many times the list is repeated inside one group.
  const [repeat, setRepeat] = useState(1)
  const [ready, setReady] = useState(false)

  const n = clients.length
  const group = useMemo(() => Array.from({ length: repeat }, () => clients).flat(), [clients, repeat])
  const run = useMemo(() => [...group, ...group], [group])

  // Restart the measuring whenever the list itself changes.
  useEffect(() => {
    setRepeat(1)
    setReady(false)
    if (anim.current) {
      anim.current.cancel()
      anim.current = null
      distance.current = 0
    }
  }, [signature])

  const measure = useCallback(() => {
    const el = track.current
    const strip = box.current
    if (!el || !strip || !n) return
    const items = el.children
    if (items.length < 2 * n * repeat) return
    // Every logo must be in, or the widths are not the real ones.
    if ([...el.querySelectorAll('img')].some((img) => !img.complete)) return

    let one = 0
    for (let i = 0; i < n; i++) one += items[i].getBoundingClientRect().width
    if (one < 1) return

    // A group must be at least as wide as the strip (plus a pixel for rounding).
    const need = Math.max(1, Math.ceil((strip.clientWidth + 1) / one))
    if (need !== repeat) {
      setRepeat(need)
      return
    }

    const slide = one * repeat
    if (window.matchMedia(REDUCED_QUERY).matches) {
      setReady(true)
      return
    }
    const speed = window.matchMedia(WIDE_QUERY).matches ? SPEED_WIDE : SPEED_NARROW
    const duration = (slide / speed) * 1000
    const current = anim.current
    if (current && Math.abs(distance.current - slide) < 0.01 && Math.abs(current.effect.getTiming().duration - duration) < 1) {
      setReady(true)
      return
    }
    // Carry on from the same point in the loop when the size changes, instead of starting over.
    let progress = 0
    if (current) {
      const d = current.effect.getTiming().duration
      progress = (((current.currentTime || 0) % d) + d) % d / d
      current.cancel()
    }
    const next = el.animate(
      [{ transform: 'translate3d(0,0,0)' }, { transform: `translate3d(${-slide}px,0,0)` }],
      { duration, iterations: Infinity, easing: 'linear' },
    )
    next.currentTime = progress * duration
    anim.current = next
    distance.current = slide
    setReady(true)
  }, [n, repeat])

  const schedule = useCallback(() => {
    cancelAnimationFrame(frame.current)
    frame.current = requestAnimationFrame(measure)
  }, [measure])

  // Measure on mount and again whenever the strip, the track (a logo or the web font arriving)
  // or the number of repeats changes.
  useEffect(() => {
    schedule()
    const ro = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver(schedule)
    if (ro) {
      if (box.current) ro.observe(box.current)
      if (track.current) ro.observe(track.current)
    }
    const wake = () => {
      const a = anim.current
      if (!document.hidden && a && a.playState !== 'running') a.play()
      schedule()
    }
    document.addEventListener('visibilitychange', wake)
    window.addEventListener('pageshow', wake)
    return () => {
      cancelAnimationFrame(frame.current)
      ro?.disconnect()
      document.removeEventListener('visibilitychange', wake)
      window.removeEventListener('pageshow', wake)
    }
  }, [schedule, run.length, signature])

  // Leaving the page stops the animation.
  useEffect(
    () => () => {
      anim.current?.cancel()
      anim.current = null
    },
    [],
  )

  const onLoad = schedule
  const onError = (logo) => () => setFailed((prev) => new Set(prev).add(logo))

  return (
    <div ref={box} className="relative w-full overflow-hidden bg-paper py-5 sm:py-7">
      {n > 0 && (
        <ul
          ref={track}
          data-marquee-track
          className="flex w-max items-center"
          style={{
            // Fades in once measured; goes hidden at once (no fade-out) whenever it has to be
            // measured again, so a half-built strip is never on show.
            opacity: ready ? 1 : 0,
            transition: ready ? 'opacity 0.4s ease-out' : 'none',
            willChange: 'transform',
            backfaceVisibility: 'hidden',
          }}
          aria-hidden="true"
        >
          {run.map((client, i) => (
            <li key={i} className="shrink-0 pr-16 sm:pr-24">
              {client.logo ? (
                <img
                  src={client.logo}
                  alt=""
                  className="h-8 w-auto max-w-[10rem] object-contain opacity-80 sm:h-10"
                  decoding="async"
                  draggable="false"
                  onLoad={onLoad}
                  onError={onError(client.logo)}
                />
              ) : client.name ? (
                <span className="whitespace-nowrap font-serif text-xl tracking-[0.08em] text-[#1a1c20]/80 sm:text-2xl">
                  {client.name}
                </span>
              ) : (
                // Placeholder slot: holds the spacing until the client confirms this name.
                <span className="inline-block w-32 font-serif text-xl sm:w-40 sm:text-2xl">&nbsp;</span>
              )}
            </li>
          ))}
        </ul>
      )}
      {/* The same list once, readable, for anything that is not watching. */}
      <ul className="sr-only">
        {clients.filter((client) => client.name).map((client, i) => (
          <li key={i}>{client.name}</li>
        ))}
      </ul>
    </div>
  )
}
