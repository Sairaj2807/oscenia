import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { EVENT_RADIUS } from '../data/site'
import { useCase } from '../data/portfolio'
import { useI18n } from '../i18n/LanguageContext'
import useViewTransitionNavigate from '../components/useViewTransitionNavigate'
import Lightbox from '../components/Lightbox'
import Reveal from '../components/Reveal'
import NotFound from './NotFound'
import { LogoBadge } from './Services'

// A project's case page, /services/:slug — the reference recording at
// 3:18-3:30. The tile's photo grows into the hero (a view transition keyed on
// the slug, see useViewTransitionNavigate), with the brand, the event type and
// the logo badge over it; then the write-up, the event's photos running past
// as a strip, and the way back to the grid.
export default function ServiceCase() {
  const { slug } = useParams()
  const { t, lang } = useI18n()
  const go = useViewTransitionNavigate()
  const { status, project } = useCase(slug)
  // Which photo is open at full size (null: none), and whether the hero has turned into the player.
  const [photo, setPhoto] = useState(null)
  const [playing, setPlaying] = useState(false)
  if (status === 'missing') return <NotFound />
  if (!project) return null

  const cs = t.services.caseStudy
  // The write-up comes from the admin (both languages are required there); until it arrives, or
  // if the API is down, the page shows the generic placeholder text.
  const copy = {
    ...cs,
    ...t.services.cases[slug],
    ...(project.intro ? { intro: project.intro[lang] || project.intro.en } : {}),
    ...(project.body ? { body: project.body[lang] || project.body.en } : {}),
  }
  const hasWriteUp = status === 'ready' || status === 'fallback'
  const back = '/services#portfolio'
  const gallery = project.gallery || []

  return (
    <article className="pb-24 pt-24 sm:pt-28">
      <div className="mx-auto max-w-content px-4 sm:px-6">
        <figure
          className="relative h-[62svh] min-h-[320px] overflow-hidden rounded-2xl border border-white/10 bg-navy-800"
          style={{ viewTransitionName: `case-${project.slug}` }}
        >
          {playing && project.video ? (
            <video
              src={project.video}
              poster={project.img}
              controls
              autoPlay
              playsInline
              className="absolute inset-0 h-full w-full bg-black object-contain"
            />
          ) : (
            <img src={project.img} alt="" className="h-full w-full object-cover" />
          )}
          {!playing && <div className="absolute inset-0 bg-gradient-to-t from-black/70 via-black/10 to-transparent" />}
          {project.video && !playing && (
            <button
              type="button"
              aria-label={t.services.playVideo}
              onClick={() => setPlaying(true)}
              className="group absolute inset-0 flex items-center justify-center focus:outline-none"
            >
              <span className="flex h-20 w-20 items-center justify-center rounded-full bg-black/45 ring-1 ring-white/70 backdrop-blur-sm transition-transform duration-300 group-hover:scale-110 group-focus-visible:ring-2 group-focus-visible:ring-gold-light sm:h-24 sm:w-24">
                <svg viewBox="0 0 24 24" aria-hidden="true" className="ms-1 h-8 w-8 fill-white sm:h-10 sm:w-10">
                  <path d="M8 5v14l11-7z" />
                </svg>
              </span>
            </button>
          )}
          <figcaption
            className={`pointer-events-none absolute inset-0 flex flex-col-reverse justify-between gap-4 p-5 transition-opacity duration-300 sm:p-8 md:inset-auto md:inset-x-0 md:bottom-0 md:flex-row md:items-end md:p-10 ${
              playing ? 'opacity-0' : ''
            }`}
          >
            {/* Below `md` the logo sits at the top right and the title at the bottom, so neither
                can push the other off the edge; from `md` up it is the row it always was. */}
            <div className="min-w-0">
              <h1 className="text-4xl font-medium leading-none text-white sm:text-5xl md:text-7xl">{project.client}</h1>
              <p className="mt-2 text-sm text-white/85 sm:text-base">{t.contact.eventTypes[project.type]}</p>
            </div>
            <LogoBadge project={project} className="h-12 max-w-[55%] self-end sm:h-16 md:h-28 md:max-w-[13rem] md:self-auto" />
          </figcaption>
        </figure>
      </div>

      {hasWriteUp && (
        <Reveal className="mx-auto mt-16 max-w-3xl px-6 text-center sm:mt-20">
          <p className="whitespace-pre-line text-sm text-white/80 sm:text-base">{copy.intro}</p>
          <p className="mt-6 whitespace-pre-line text-sm leading-relaxed text-white/60">{copy.body}</p>
        </Reveal>
      )}

      {/* The event's photographs only (the video is above, in the hero). Each opens at full size. */}
      {gallery.length > 0 && (
        <ul
          className="mx-auto mt-16 grid max-w-content grid-cols-2 gap-3 px-4 sm:mt-20 sm:gap-5 sm:px-6 md:grid-cols-3"
          aria-label={copy.galleryLabel}
        >
          {gallery.map((src, i) => (
            <li key={src + i}>
              <button
                type="button"
                onClick={() => setPhoto(i)}
                aria-label={`${t.services.photoLabel} ${i + 1}`}
                className="group block aspect-[783/498] w-full overflow-hidden focus:outline-none focus-visible:ring-2 focus-visible:ring-gold"
                style={EVENT_RADIUS}
              >
                <img
                  src={src}
                  alt=""
                  loading="lazy"
                  className="h-full w-full object-cover transition-transform duration-700 ease-out group-hover:scale-[1.05]"
                />
              </button>
            </li>
          ))}
        </ul>
      )}
      <Lightbox photos={gallery} index={photo} onIndex={setPhoto} onClose={() => setPhoto(null)} />

      <div className="mt-14 text-center">
        <Link
          to={back}
          onClick={(e) => {
            if (e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return
            e.preventDefault()
            go(back)
          }}
          className="btn-gold gap-2 px-7 py-2.5 font-serif text-sm normal-case italic tracking-normal"
        >
          <span aria-hidden="true">«</span> {copy.back}
        </Link>
      </div>
    </article>
  )
}
