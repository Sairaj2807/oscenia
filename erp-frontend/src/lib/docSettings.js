// How the printed documents look: the logo, colours, bank box, footer contacts and signatures.
//
// The choices are one company-wide record on the server (`/document-settings`). The PDFs are drawn
// in the browser, synchronously, so this module keeps the *prepared* look in one place: the colours
// as RGB triples and the logo already filtered on a canvas. `applyDocumentSettings` prepares it
// (the logo is the only async part) and `lib/pdf.js` reads it through `getBrand()`.

export const DEFAULT_DOC_SETTINGS = {
  logoData: null,
  logoHeight: 56,
  logoOffsetX: 0,
  logoOffsetY: 0,
  showBrandText: true,
  logoFilter: 'original',
  logoBlend: 'normal',
  watermarkOn: true,
  watermarkOpacity: 6,
  primaryColor: '#0A1424',
  accentColor: '#C6A15B',
  paperColor: '#FFFFFF',
  letterheadData: null,
  letterheadOpacity: 15,
  companyName: 'PT Oscenia Kreasi Prima',
  companyAddress: '',
  bankName: '',
  bankAccountName: '',
  bankAccountNo: '',
  contactWhatsapp: '',
  contactEmail: '',
  contactWebsite: '',
  signatureScale: 115,
  signatories: [],
}

export const LOGO_FILTERS = [
  ['original', 'Original'],
  ['gold', 'Accent colour'],
  ['contrast', 'High contrast'],
  ['white', 'White'],
]

export const LOGO_BLENDS = [
  ['normal', 'Keep as is'],
  ['remove_white', 'Remove white background'],
  ['remove_dark', 'Remove dark background'],
]

export function hexToRgb(hex, fallback = [0, 0, 0]) {
  const m = /^#?([0-9a-f]{6})$/i.exec(String(hex || ''))
  if (!m) return fallback
  const n = parseInt(m[1], 16)
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255]
}

/** Settings as the screens hold them, with anything missing filled from the defaults. */
export function withDefaults(settings) {
  return { ...DEFAULT_DOC_SETTINGS, ...(settings || {}), signatories: settings?.signatories || [] }
}

/** Any picture → a PNG/JPEG data URL no larger than `max` px on its long side. */
export async function resizeImageFile(file, { max = 600, type = 'image/png', quality = 0.9 } = {}) {
  const url = URL.createObjectURL(file)
  try {
    const img = await loadImage(url)
    const k = Math.min(1, max / Math.max(img.width, img.height))
    const canvas = document.createElement('canvas')
    canvas.width = Math.max(1, Math.round(img.width * k))
    canvas.height = Math.max(1, Math.round(img.height * k))
    const ctx = canvas.getContext('2d')
    if (type === 'image/jpeg') {
      ctx.fillStyle = '#fff'
      ctx.fillRect(0, 0, canvas.width, canvas.height)
    }
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
    return canvas.toDataURL(type, quality)
  } finally {
    URL.revokeObjectURL(url)
  }
}

function loadImage(src) {
  return new Promise((resolve, reject) => {
    const img = new Image()
    img.onload = () => resolve(img)
    img.onerror = () => reject(new Error('That picture could not be read.'))
    img.src = src
  })
}

/**
 * Applies the logo's colour treatment and background knock-out on a canvas.
 * Returns `{ dataUrl, w, h }` (a PNG, so transparency survives) or null with no logo.
 */
export async function prepareLogo(dataUrl, { filter = 'original', blend = 'normal', accent = '#C6A15B' } = {}) {
  if (!dataUrl || typeof document === 'undefined') return null
  const img = await loadImage(dataUrl)
  const canvas = document.createElement('canvas')
  canvas.width = img.width
  canvas.height = img.height
  const ctx = canvas.getContext('2d', { willReadFrequently: true })
  ctx.drawImage(img, 0, 0)
  if (filter !== 'original' || blend !== 'normal') {
    const frame = ctx.getImageData(0, 0, canvas.width, canvas.height)
    const px = frame.data
    const [ar, ag, ab] = hexToRgb(accent)
    for (let i = 0; i < px.length; i += 4) {
      const lum = 0.299 * px[i] + 0.587 * px[i + 1] + 0.114 * px[i + 2]
      if (blend === 'remove_white') px[i + 3] = Math.round(px[i + 3] * clamp01((250 - lum) / 40))
      else if (blend === 'remove_dark') px[i + 3] = Math.round(px[i + 3] * clamp01((lum - 20) / 40))
      if (filter === 'gold') { px[i] = ar; px[i + 1] = ag; px[i + 2] = ab }
      else if (filter === 'white') { px[i] = 255; px[i + 1] = 255; px[i + 2] = 255 }
      else if (filter === 'contrast') {
        for (let c = 0; c < 3; c += 1) px[i + c] = Math.max(0, Math.min(255, (px[i + c] - 128) * 1.45 + 128))
      }
    }
    ctx.putImageData(frame, 0, 0)
  }
  return { dataUrl: canvas.toDataURL('image/png'), w: canvas.width, h: canvas.height }
}

const clamp01 = (n) => Math.max(0, Math.min(1, n))

function imageFormat(dataUrl) {
  return /^data:image\/jpe?g/i.test(dataUrl || '') ? 'JPEG' : 'PNG'
}

// The look the PDFs read. Starts as the original Oscenia look, so a document printed before the
// settings load (or by a server that has none) is unchanged.
let brand = buildBrand(DEFAULT_DOC_SETTINGS, null)

function buildBrand(s, logo) {
  return {
    primary: hexToRgb(s.primaryColor, [10, 20, 36]),
    accent: hexToRgb(s.accentColor, [198, 161, 91]),
    paper: hexToRgb(s.paperColor, [255, 255, 255]),
    paperIsWhite: String(s.paperColor).toUpperCase() === '#FFFFFF',
    logo,
    logoHeight: s.logoHeight,
    logoOffsetX: s.logoOffsetX,
    logoOffsetY: s.logoOffsetY,
    showBrandText: s.showBrandText,
    watermarkOn: s.watermarkOn,
    watermarkOpacity: s.watermarkOpacity / 100,
    letterhead: s.letterheadData || null,
    letterheadFormat: imageFormat(s.letterheadData),
    letterheadOpacity: s.letterheadOpacity / 100,
    company: { name: s.companyName || '', address: s.companyAddress || '' },
    bank: { name: s.bankName, accountName: s.bankAccountName, accountNo: s.bankAccountNo },
    hasBank: Boolean(s.bankName || s.bankAccountName || s.bankAccountNo),
    contacts: [
      s.contactWhatsapp && `WhatsApp ${s.contactWhatsapp}`,
      s.contactEmail,
      s.contactWebsite,
    ].filter(Boolean),
    signatureScale: s.signatureScale / 100,
    signatories: (s.signatories || []).filter((x) => x.enabled !== false),
    imageFormat,
  }
}

// Set only while one document is drawn from a frozen look (see `runWithLook`).
let override = null

export function getBrand() {
  return override || brand
}

/**
 * Draws one document with a *frozen* look (the one it was issued with) instead of the company's
 * current one. `fn` must be synchronous, as every PDF generator is, so nothing else can print while
 * the override is set. The current look is untouched afterwards.
 */
export async function runWithLook(settings, fn) {
  const s = withDefaults(settings)
  let logo = null
  try {
    logo = await prepareLogo(s.logoData, { filter: s.logoFilter, blend: s.logoBlend, accent: s.accentColor })
  } catch { /* unreadable logo: text mark */ }
  override = buildBrand(s, logo)
  try {
    return fn()
  } finally {
    override = null
  }
}

/** Prepares `settings` (logo included) and makes it the look every PDF uses from now on. */
export async function applyDocumentSettings(settings) {
  const s = withDefaults(settings)
  let logo = null
  try {
    logo = await prepareLogo(s.logoData, { filter: s.logoFilter, blend: s.logoBlend, accent: s.accentColor })
  } catch { /* an unreadable logo leaves the text mark rather than failing every document */ }
  brand = buildBrand(s, logo)
  return brand
}
