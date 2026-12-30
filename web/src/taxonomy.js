import { entries, normalise, ranker } from './glossaryIndex.js'
import { classifications, connections } from './taxonomyData.js'

const paths = new Map()
const neighbours = new Map()
for (const term of entries.keys()) {
  paths.set(term, [])
  neighbours.set(term, new Set())
}

export const subjects = Object.entries(classifications).map(([subject, groups]) => {
  const branches = Object.entries(groups).map(([label, terms]) => {
    const branch = { subject, label, terms }
    for (const term of terms) {
      const list = paths.get(term)
      // The original glossary section is the default route to a cross-listed term.
      if (entries.get(term).section === subject && list[0]?.subject !== subject) list.unshift(branch)
      else list.push(branch)
    }
    return branch
  })
  return { subject, branches }
})

for (const [from, ...others] of connections) {
  for (const to of others) {
    neighbours.get(from).add(to)
    neighbours.get(to).add(from)
  }
}

export const pathsFor = (term) => paths.get(term)
export const branchCount = subjects.reduce((n, s) => n + s.branches.length, 0)
export const distinctCount = (branches) => new Set(branches.flatMap((b) => b.terms)).size

export function relatedTerms(term, branch) {
  const explicit = neighbours.get(term)
  const links = new Set(explicit)
  for (const other of branch.terms) {
    if (links.size >= 5) break
    if (other !== term) links.add(other)
  }
  return [...links].map((name) => ({
    term: name,
    branch: branch.terms.includes(name) ? branch : pathsFor(name)[0],
  }))
}

// Search the same vocabulary as Glossary, plus the labels of each path.
// A cross-listed term can match more than one branch.
export function searchTree(query) {
  if (!query) return subjects
  const rank = ranker(query)
  const matches = []
  for (const { subject, branches } of subjects) {
    const visible = []
    for (const { label, terms } of branches) {
      const location = normalise(subject + ' ' + label)
      const ranked = terms
        .map((term) => ({ term, score: rank(entries.get(term), location) }))
        .filter((row) => row.score >= 0)
        .sort((a, b) => b.score - a.score)
      if (ranked.length) {
        visible.push({ label, terms: ranked.map((row) => row.term), score: ranked[0].score })
      }
    }
    if (visible.length) {
      visible.sort((a, b) => b.score - a.score)
      matches.push({ subject, branches: visible })
    }
  }
  return matches.sort((a, b) => b.branches[0].score - a.branches[0].score)
}
