import { useEffect, useState } from 'react'
import { PORTFOLIO } from './site'
import { API_BASE } from './api'

// The Services page and the case pages read their projects from the API, so an admin can change
// them without a deploy. The six projects below in site.js are only the fallback: they show if
// the API cannot be reached, so the page is never empty.

const fromTile = (p) => ({
  slug: p.slug,
  client: p.client,
  type: p.event_type,
  logo: p.logo_url || '',
  img: p.tile_url,
  video: p.video_url || '',
})

let listCache = null

export function usePortfolio() {
  const [state, setState] = useState(() =>
    listCache ? { status: 'ready', projects: listCache } : { status: 'loading', projects: [] },
  )
  useEffect(() => {
    let live = true
    fetch(`${API_BASE}/site/portfolio`)
      .then((res) => {
        if (!res.ok) throw new Error(String(res.status))
        return res.json()
      })
      .then((rows) => {
        listCache = rows.map(fromTile)
        if (live) setState({ status: 'ready', projects: listCache })
      })
      .catch(() => {
        if (live) setState({ status: 'fallback', projects: PORTFOLIO })
      })
    return () => {
      live = false
    }
  }, [])
  return state
}

// One project for its case page. The tile data (from the list, if the visitor came from it) shows
// at once so the tile's photo can grow into the hero; the write-up and the strip arrive with the
// detail. `missing` is a project that is hidden, deleted or never existed.
export function useCase(slug) {
  const seed = (listCache || []).find((p) => p.slug === slug) || null
  const [state, setState] = useState({ status: seed ? 'partial' : 'loading', project: seed })
  useEffect(() => {
    let live = true
    fetch(`${API_BASE}/site/portfolio/${encodeURIComponent(slug)}`)
      .then((res) => {
        if (res.status === 404) return null
        if (!res.ok) throw new Error(String(res.status))
        return res.json()
      })
      .then((c) => {
        if (!live) return
        if (!c) return setState({ status: 'missing', project: null })
        setState({
          status: 'ready',
          project: {
            ...fromTile(c),
            img: c.hero_url,
            video: c.video_url || '',
            intro: c.intro,
            body: c.body,
            gallery: c.gallery,
          },
        })
      })
      .catch(() => {
        if (!live) return
        const local = PORTFOLIO.find((p) => p.slug === slug)
        setState(local ? { status: 'fallback', project: local } : { status: 'missing', project: null })
      })
    return () => {
      live = false
    }
  }, [slug])
  return state
}

// The Home page's client strip and testimonials come from the same API. Each returns `null` until
// it has heard back, and `null` again if the API cannot be reached, so the page can keep showing
// its built-in placeholder content instead of an empty band.
const cache = {}
function useSiteList(path) {
  const [rows, setRows] = useState(() => cache[path] ?? null)
  useEffect(() => {
    let live = true
    fetch(`${API_BASE}/site/${path}`)
      .then((res) => {
        if (!res.ok) throw new Error(String(res.status))
        return res.json()
      })
      .then((data) => {
        cache[path] = data
        if (live) setRows(data)
      })
      .catch(() => {})
    return () => {
      live = false
    }
  }, [path])
  return rows
}

export const useLogos = () => useSiteList('logos')
export const useTestimonials = () => useSiteList('testimonials')
