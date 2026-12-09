// Where the site's API lives. Relative by default: the site and the API share one origin
// (nginx sends /api/ to the backend), so no address is baked into the build. A build that needs
// a different API sets VITE_API_URL; there is deliberately no localhost fallback.
export const API_BASE = (import.meta.env?.VITE_API_URL || '/api/v1').replace(/\/$/, '')

// The message a problem response carries, whatever shape it came in.
export async function problemOf(res) {
  try {
    const body = await res.json()
    if (typeof body.detail === 'string') return body.detail
    if (Array.isArray(body.detail) && body.detail[0]?.msg) {
      const first = body.detail[0]
      const where = Array.isArray(first.loc) ? first.loc.filter((p) => p !== 'body').join(' › ') : ''
      return where ? `${where}: ${first.msg}` : first.msg
    }
    if (body.title) return body.title
  } catch {
    /* not JSON */
  }
  return `The server answered ${res.status}.`
}
