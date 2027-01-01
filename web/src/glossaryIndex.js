import { glossary } from './terms.js'

export const normalise = (text) =>
  text
    .normalize('NFD')
    .toLowerCase()
    .replace(/\p{M}/gu, '')
    .replace(/[^\p{L}\p{N}]+/gu, ' ')
    .trim()
export const count = (sections) => sections.reduce((sum, section) => sum + section.terms.length, 0)
export const termCount = (n) => n + (n === 1 ? ' term' : ' terms')

export const sections = glossary.map((section, index) => ({
  ...section,
  index,
  terms: section.terms.map(([term, definition, aliases = '']) => ({
    term,
    definition,
    section: section.title,
    name: normalise(term),
    keywords: normalise([term, aliases, section.title].join(' ')),
    description: normalise(definition),
  })),
}))

export const entries = new Map(sections.flatMap(({ terms }) => terms.map((entry) => [entry.term, entry])))

export function ranker(query) {
  // A menu item like 魚蛋 can occur inside a longer name without a space.
  const words = query.split(' ').map((word) => /^\p{Script=Han}+$/u.test(word) ? word : ' ' + word)
  const matches = (text) => words.every((word) => (' ' + text).includes(word))
  // Keep entries grouped, but put headwords ahead of incidental mentions in a definition.
  return ({ name, keywords, description }, category = '') => {
    if (name === query) return 4
    if (name + 's' === query) return 3
    if (matches(name)) return 2
    // An exact abbreviation (TIR) should outrank the start of a longer alias (tire).
    if (words.length === 1 && (' ' + keywords + ' ').includes(' ' + query + ' ')) return 1.5
    if (matches(keywords + ' ' + category)) return 1
    return matches(keywords + ' ' + description) ? 0 : -1
  }
}

export function findTerms(query) {
  if (!query) return sections
  const rank = ranker(query)
  return sections.map((section) => ({
    ...section,
    terms: section.terms
      .map((entry) => ({ ...entry, rank: rank(entry) }))
      .filter((entry) => entry.rank >= 0)
      .sort((a, b) => b.rank - a.rank),
  }))
}
