import { useState } from 'react'
import { CONTACT, SOCIALS } from '../data/site'
import { dict } from '../i18n/dict'
import { API_BASE, problemOf } from '../data/api'
import { useI18n } from '../i18n/LanguageContext'
import Reveal from '../components/Reveal'
import Icon from '../components/Icon'

export default function Contact() {
  return (
    <>
      <Inquiry />
      <Office />
    </>
  )
}

function Inquiry() {
  const { t } = useI18n()
  const c = t.contact
  // idle · sending · sent · failed
  const [status, setStatus] = useState('idle')
  const [problem, setProblem] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    const form = e.currentTarget
    const data = new FormData(form)
    const typeIndex = Number(data.get('eventType'))
    setStatus('sending')
    setProblem('')
    try {
      const res = await fetch(`${API_BASE}/site/inquiry`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: data.get('name') || '',
          email: data.get('email') || '',
          company: data.get('company') || '',
          phone: data.get('phone') || '',
          // The team reads these in English whichever language the visitor browsed in.
          event_type: Number.isInteger(typeIndex) ? dict.en.contact.eventTypes[typeIndex] || '' : '',
          guests: data.get('guests') || '',
          event_date: data.get('date') || '',
          details: data.get('details') || '',
          website: data.get('website') || '',
        }),
      })
      if (!res.ok) throw new Error(await problemOf(res))
      form.reset()
      setStatus('sent')
    } catch (err) {
      setProblem(err.message || '')
      setStatus('failed')
    }
  }

  return (
    <section className="mx-auto max-w-content px-6 pb-16 pt-40">
      <Reveal>
        <h1 className="font-serif text-5xl text-gold-light sm:text-7xl">{c.heading}</h1>
      </Reveal>

      <div className="mt-14 grid gap-14 md:grid-cols-[1fr_1.4fr]">
        <Reveal>
          <p className="max-w-sm leading-relaxed text-white/70">{c.intro}</p>
          <div className="mt-10 flex gap-4">
            {SOCIALS.map((s) => (
              <a
                key={s.name}
                href={s.href}
                target="_blank"
                rel="noreferrer"
                aria-label={s.name}
                className="flex h-12 w-12 items-center justify-center rounded-full border border-white/15 text-white/80 transition-all hover:border-gold hover:text-gold-light"
              >
                <Icon name={s.icon} />
              </a>
            ))}
          </div>
          <div className="mt-10 space-y-2 text-sm text-white/60">
            <p>
              {t.footer.whatsapp} {CONTACT.phone}
            </p>
            <p>
              <a href={`mailto:${CONTACT.email}`} className="hover:text-gold-light">
                {CONTACT.email}
              </a>
            </p>
          </div>
        </Reveal>

        <Reveal delay={120}>
          <form onSubmit={handleSubmit} className="space-y-8">
            <div className="grid gap-8 sm:grid-cols-2">
              <Field name="name" label={c.labels.name} required />
              <Field name="company" label={c.labels.company} />
            </div>

            {/* The one thing the client wanted added to this page. */}
            <div className="grid gap-8 sm:grid-cols-2">
              <Field name="email" label={c.labels.email} type="email" required />
              <Field name="phone" label={c.labels.phone} type="tel" />
            </div>

            <div>
              <Label>{c.labels.eventType}</Label>
              <select
                name="eventType"
                defaultValue=""
                className="w-full rounded-md border border-white/15 bg-navy-800/60 px-4 py-3 text-white outline-none transition-colors focus:border-gold"
              >
                <option value="" disabled>
                  {c.labels.selectPlaceholder}
                </option>
                {c.eventTypes.map((tp, i) => (
                  <option key={tp} value={i} className="bg-navy-800">
                    {tp}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid gap-8 sm:grid-cols-2">
              <Field name="guests" label={c.labels.guests} type="number" />
              <Field name="date" label={c.labels.date} type="date" />
            </div>

            <div>
              <Label>{c.labels.more}</Label>
              <textarea
                name="details"
                rows={4}
                className="w-full resize-none border-b border-white/20 bg-transparent py-2 text-white outline-none transition-colors focus:border-gold"
              />
            </div>

            {/* A person never sees this field; a script that fills every box does. */}
            <input
              type="text"
              name="website"
              tabIndex={-1}
              autoComplete="off"
              aria-hidden="true"
              className="absolute -left-[9999px] h-0 w-0 opacity-0"
            />

            <button type="submit" className="btn-solid" disabled={status === 'sending'}>
              {status === 'sending' ? t.common.sendingInquiry : t.common.sendInquiry}
            </button>
            <p role="status" className="min-h-[1.5rem] text-sm">
              {status === 'sent' && <span className="text-emerald-300">{t.common.inquirySent}</span>}
              {status === 'failed' && (
                <span className="text-rose-300">
                  {problem || t.common.inquiryFailed}{' '}
                  <a href={`mailto:${CONTACT.email}`} className="underline">
                    {CONTACT.email}
                  </a>
                </span>
              )}
            </p>
          </form>
        </Reveal>
      </div>
    </section>
  )
}

function Label({ children }) {
  return <label className="mb-2 block text-xs uppercase tracking-[0.18em] text-white/60">{children}</label>
}

function Field({ name, label, type = 'text', required = false }) {
  return (
    <div>
      <Label>{label}</Label>
      <input
        type={type}
        name={name}
        required={required}
        className="w-full border-b border-white/20 bg-transparent py-2 text-white outline-none transition-colors focus:border-gold"
      />
    </div>
  )
}

// The client asked for the map itself here, with the location beneath it,
// rather than a bare "Location" button that jumps out to Google Maps.
function Office() {
  const { t } = useI18n()
  return (
    <section className="mx-auto max-w-content px-6 py-24">
      <div className="border-t border-white/10 pt-16">
        <Reveal>
          <h2 className="font-serif text-5xl text-gold-light sm:text-6xl">{t.contact.office.heading}</h2>
        </Reveal>

        <Reveal delay={80}>
          <div className="mt-10 overflow-hidden rounded-lg border border-white/10">
            <iframe
              src={CONTACT.mapEmbedUrl}
              title={t.contact.office.heading}
              className="block h-[380px] w-full border-0 grayscale-[0.35] invert-[0.92] hue-rotate-180"
              loading="lazy"
              referrerPolicy="no-referrer-when-downgrade"
              allowFullScreen
            />
          </div>
        </Reveal>

        <Reveal delay={140}>
          <div className="mt-8 flex flex-col gap-6 sm:flex-row sm:items-start sm:justify-between">
            <div>
              <p className="eyebrow mb-3">{t.common.location}</p>
              <address className="max-w-md text-lg not-italic leading-relaxed text-white/75">
                {CONTACT.addressLines.map((line) => (
                  <span key={line} className="block">
                    {line}
                  </span>
                ))}
              </address>
            </div>
            <a
              href={CONTACT.mapUrl}
              target="_blank"
              rel="noreferrer"
              className="btn-solid shrink-0 whitespace-nowrap"
            >
              {t.common.location}
            </a>
          </div>
        </Reveal>
      </div>
    </section>
  )
}
