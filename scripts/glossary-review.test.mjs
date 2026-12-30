import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { collectGlossary } from './glossary-review.mjs'
import { glossaryMessages } from '../web/src/glossaryMessages.js'

const projectId = 'film'
const previous = { projectId, sources: {
  main: { afterPosition: 12, messages: 5 },
  brief: { afterPosition: 28, messages: 2, source: 'Brief', retry: true },
} }

test('both inventories, nested children, retries and separate message cursors', async () => {
  const starts = {}
  const reviewed = {}
  const proposal = await collectGlossary({
    projectId, previous,
    list: async ({ projectId, includeSubagents, archived, cursor }) => {
      assert.equal(projectId, 'film')
      assert.equal(includeSubagents, true)
      if (archived) return { threads: [{ threadId: 'brief', parentThreadId: 'child' }], total: 1 }
      return cursor == null
        ? { threads: [{ threadId: 'main' }], nextCursor: 1, total: 2 }
        : { threads: [{ threadId: 'child', parentThreadId: 'main', readOnly: true }], total: 2 }
    },
    read: async ({ threadId, afterPosition, itemId, textOffset }) => {
      if (itemId) {
        assert.equal(textOffset, 4)
        return { items: [{ itemId, text: 'let' }] }
      }
      starts[threadId] ??= afterPosition
      if (afterPosition === 14) return { items: [{ position: 28, text: 'edge' }] }
      return {
        items: [{ position: 14, itemId: 'part', text: ' fil', nextTextOffset: 4 }],
        nextPosition: 14, hasMore: true,
      }
    },
    review: ({ thread, messages }) => { reviewed[thread.threadId] = messages.map(m => m.text) },
  })
  assert.deepEqual(starts, { main: 12, child: -1, brief: -1 })
  assert.deepEqual(reviewed.child, [' fillet', 'edge'])
  assert.equal(proposal.sources.main.messages, 7)
  assert.equal(proposal.sources.child.messages, 2)
  assert.deepEqual(proposal.sources.brief, { parent: 'child', source: 'Brief', afterPosition: 28, messages: 2 })
  assert.deepEqual(proposal.gaps, [])
  assert.equal(previous.sources.main.afterPosition, 12)
})

test('an incomplete read or missing thread never advances a saved position', async () => {
  const proposal = await collectGlossary({
    projectId, previous, full: true,
    list: async ({ archived }) => archived
      ? { threads: [], total: 0 }
      : { threads: [{ threadId: 'main' }, { threadId: 'new' }], total: 2 },
    read: async ({ threadId, afterPosition }) => {
      assert.equal(afterPosition, -1)
      return { items: threadId === 'main'
        ? [{ position: 20, textTruncated: true }]
        : [{ position: 0, text: 'early <truncated 527 bytes> late' }] }
    },
    review: ({ thread }) => assert.equal(thread.threadId, 'new'),
  })
  assert.deepEqual(proposal.sources.main, previous.sources.main)
  assert.deepEqual(proposal.sources.brief, previous.sources.brief)
  assert.deepEqual(proposal.gaps.map(g => g.id).sort(), ['brief', 'main'])
  assert.equal(proposal.sources.new.retry, true)
})

test('every excerpt resolves to one project discussion and a reviewed position', () => {
  const { sources, productionThread } = JSON.parse(readFileSync(new URL('../docs/glossary-sources.json', import.meta.url)))
  const captions = new Map([[undefined, sources[productionThread]]])
  for (const source of Object.values(sources)) {
    if (source.parent) assert.ok(sources[source.parent])
    assert.ok(Number.isInteger(source.afterPosition) && source.afterPosition >= -1)
    assert.ok(Number.isInteger(source.messages) && source.messages >= 0)
    if (source.source) {
      assert.ok(!captions.has(source.source), source.source)
      captions.set(source.source, source)
    }
  }
  for (const { source, position } of glossaryMessages) {
    assert.ok(captions.get(source)?.afterPosition >= position, (source ?? 'Production') + '#' + position)
  }
})
