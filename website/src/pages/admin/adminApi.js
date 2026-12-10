import { API_BASE, problemOf } from '../../data/api'

// The website admin's own API. The session is an HttpOnly cookie the browser sends by itself;
// every change also carries X-Site-Admin, which a page on another site cannot add.
const ADMIN = `${API_BASE}/site-admin`

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

async function call(path, { method = 'GET', body, form } = {}) {
  const headers = {}
  if (method !== 'GET') headers['X-Site-Admin'] = '1'
  let payload
  if (form) {
    payload = form
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    payload = JSON.stringify(body)
  }
  let res
  try {
    res = await fetch(`${ADMIN}${path}`, { method, headers, body: payload, credentials: 'same-origin' })
  } catch {
    throw new ApiError('Cannot reach the server. Check your connection and try again.', 0)
  }
  if (!res.ok) throw new ApiError(await problemOf(res), res.status)
  return res.status === 204 ? null : res.json()
}

export const adminApi = {
  me: () => call('/me'),
  login: (email, password) => call('/login', { method: 'POST', body: { email, password } }),
  logout: () => call('/logout', { method: 'POST' }),
  changePassword: (current, next) =>
    call('/password', { method: 'POST', body: { current, new: next } }),
  list: () => call('/projects'),
  create: (body) => call('/projects', { method: 'POST', body }),
  update: (id, body) => call(`/projects/${id}`, { method: 'PUT', body }),
  remove: (id) => call(`/projects/${id}`, { method: 'DELETE' }),
  setPublished: (id, published) =>
    call(`/projects/${id}/visibility?published=${published}`, { method: 'POST' }),
  reorder: (ids) => call('/projects/reorder', { method: 'POST', body: { ids } }),
  logos: () => call('/logos'),
  createLogo: (body) => call('/logos', { method: 'POST', body }),
  updateLogo: (id, body) => call(`/logos/${id}`, { method: 'PUT', body }),
  removeLogo: (id) => call(`/logos/${id}`, { method: 'DELETE' }),
  reorderLogos: (ids) => call('/logos/reorder', { method: 'POST', body: { ids } }),
  testimonials: () => call('/testimonials'),
  createTestimonial: (body) => call('/testimonials', { method: 'POST', body }),
  updateTestimonial: (id, body) => call(`/testimonials/${id}`, { method: 'PUT', body }),
  removeTestimonial: (id) => call(`/testimonials/${id}`, { method: 'DELETE' }),
  reorderTestimonials: (ids) => call('/testimonials/reorder', { method: 'POST', body: { ids } }),
  upload: (kind, file) => {
    const form = new FormData()
    form.append('file', file)
    return call(`/uploads/${kind}`, { method: 'POST', form })
  },
}
