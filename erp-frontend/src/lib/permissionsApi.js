// Which screens each role may open (CEO only). The reply is always the whole matrix, so the page
// can replace what it holds after every save or reset.

import { api } from './api.js'

export const permissionsApi = {
  matrix: () => api.get('/permissions/modules'),
  saveRole: (role, modules) => api.put(`/permissions/modules/${encodeURIComponent(role)}`, { modules }),
  resetRole: (role) => api.post(`/permissions/modules/${encodeURIComponent(role)}/reset`),
}
