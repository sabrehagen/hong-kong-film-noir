// Run from the repository root. Check the two handoff guides against the
// checkout, including study originals, heading links and source line ranges.
import { existsSync, readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'

const headings = new Map()
function hasTarget(file, fragment) {
  if (!fragment) return true
  if (/^L\d+(-L\d+)?$/.test(fragment)) {
    const [start, end = start] = fragment.split('-').map((part) => Number(part.slice(1)))
    return start > 0 && end >= start && end <= readFileSync(file, 'utf8').trimEnd().split('\n').length
  }
  if (!headings.has(file)) {
    const titles = [...readFileSync(file, 'utf8').matchAll(/^#+ +(.+)$/gm)]
    headings.set(file, new Set(titles.map(([, title]) => title.toLowerCase()
      .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
      .replace(/[^\p{L}\p{N}_ -]/gu, '')
      .replaceAll(' ', '-'))))
  }
  return headings.get(file).has(fragment)
}

let checked = 0
for (const guide of ['docs/WEBSITE.md', 'docs/GLOSSARY.md']) {
  const markdown = readFileSync(guide, 'utf8').replace(/^```[^\n]*\n[\s\S]*?^```/gm, '')
  for (const [, target] of markdown.matchAll(/\[[^\]\n]*\]\(([^\s)]+)\)/g)) {
    if (/^[a-z][a-z0-9+.-]*:/i.test(target)) continue
    const [path, fragment = ''] = target.split('#')
    const file = path ? resolve(dirname(guide), decodeURIComponent(path)) : resolve(guide)
    if (!existsSync(file) || !hasTarget(file, decodeURIComponent(fragment))) {
      console.error(guide, '→', target)
      process.exitCode = 1
    }
    checked++
  }
}
console.log(checked, 'local guide links checked')
