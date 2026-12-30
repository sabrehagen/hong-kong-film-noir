// Run with the T3 list/read functions for the current project. See docs/GLOSSARY.md.
// The returned ledger is a proposal. Only the reviewer can mark a range reviewed.
export async function collectGlossary({ projectId, list, read, previous, full = false, review }) {
  if (!projectId || (previous && previous.projectId !== projectId)) throw Error('Check the glossary project ID')
  const threads = new Map()
  for (const archived of [false, true]) {
    const cursors = new Set()
    const ids = new Set()
    let cursor, total
    do {
      if (cursors.has(cursor)) throw Error('Repeated inventory cursor')
      cursors.add(cursor)
      const page = await list({ projectId, includeSubagents: true, archived, limit: 100, cursor })
      if (page.projectId && page.projectId !== projectId) throw Error('Wrong project in inventory')
      for (const thread of page.threads) {
        ids.add(thread.threadId)
        threads.set(thread.threadId, thread)
      }
      cursor = page.nextCursor
      total = page.total
    } while (cursor != null)
    if (ids.size !== total) throw Error('Inventory changed or incomplete. List again.')
  }

  const sources = { ...previous?.sources }
  const gaps = []
  for (const id of Object.keys(sources)) {
    if (!threads.has(id)) gaps.push({ id, reason: 'Missing from inventory' })
  }

  async function scan(thread) {
    const id = thread.threadId
    const old = sources[id]
    const start = full || old?.retry ? -1 : old?.afterPosition ?? -1
    const messages = []
    let cursor = start
    let last = start
    if (thread.movedTo) throw Error('Follow moved thread on its linked host')
    if (thread.parentThreadId && !threads.has(thread.parentThreadId)) {
      gaps.push({ id, reason: 'Missing parent' })
    }
    const options = { threadId: id, view: 'messages', maxCharsPerItem: 20000, runLimit: 1 }
    for (;;) {
      const page = await read({ ...options, afterPosition: cursor, limit: 100 })
      for (const item of page.items) {
        if (item.position <= last) throw Error('Messages out of order')
        let part = item
        let text = part.text ?? ''
        let offset = 0
        while (part.textTruncated || part.nextTextOffset != null) {
          if (!(part.nextTextOffset > offset)) throw Error('Incomplete message')
          offset = part.nextTextOffset
          const more = await read({ ...options, itemId: item.itemId, textOffset: offset })
          part = more.items[0]
          if (part?.itemId !== item.itemId || !part.text) throw Error('Missing message continuation')
          text += part.text
        }
        messages.push({ ...item, text, nextTextOffset: null, textTruncated: false })
        last = item.position
      }
      if (!page.hasMore) break
      if (!(page.nextPosition > cursor)) throw Error('Stalled thread cursor')
      cursor = page.nextPosition
    }
    if (old && last < old.afterPosition) throw Error('Shortened history')
    const proposed = {
      ...(thread.parentThreadId && { parent: thread.parentThreadId }),
      ...(old?.source && { source: old.source }),
      afterPosition: last,
      messages: (start === -1 ? 0 : old.messages) + messages.length,
    }
    // Text can already contain omissions in the source, independent of API pagination.
    const clipped = messages.filter(m => /<truncated \d+ bytes>|\[Earlier output truncated\]/.test(m.text))
    const decision = await review({ thread, start, messages, clipped })
    if (decision?.retry || (clipped.length && !decision?.checkedClips)) proposed.retry = true
    sources[id] = proposed
  }

  // A failed source retains its last confirmed checkpoint. Other threads can still proceed.
  const queue = threads.values()
  async function worker() {
    for (const thread of queue) {
      try {
        await scan(thread)
      } catch (error) {
        gaps.push({ id: thread.threadId, reason: error.message })
      }
    }
  }
  await Promise.all(Array.from({ length: 4 }, worker))
  return { projectId, sources: Object.fromEntries(Object.entries(sources).sort(([a], [b]) => a.localeCompare(b))), gaps }
}
