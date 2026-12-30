// Printing an issued document with the look it was issued with.
//
// A quotation that was sent, or an invoice that was raised, carries `docLookId`: the id of a frozen
// copy of the company's document look. Drawing it from that copy means a later change to the logo,
// bank box or signatures never rewrites a document that already went out. A draft (no id) follows
// the current look.
import { api } from './api.js'
import { runWithLook } from './docSettings.js'

const cache = new Map()

async function frozenLook(id) {
  if (!cache.has(id)) cache.set(id, api.get(`/document-settings/versions/${id}`))
  try {
    return await cache.get(id)
  } catch (err) {
    cache.delete(id)
    throw err
  }
}

/** Runs `draw` (a synchronous PDF generator call) with the document's own look. */
export async function printWithLook(docLookId, draw) {
  if (docLookId == null) return draw()
  let look
  try {
    look = await frozenLook(docLookId)
  } catch {
    // The frozen copy cannot be read (offline, or an old server): print with the current look
    // rather than not at all.
    return draw()
  }
  return runWithLook(look, draw)
}
