import { copyFileSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { loadSnapshot, sha } from './data.ts'
import { mark, template, type Page } from './ui.ts'
import { home, methods, findings } from './front.ts'
import { story } from './features.ts'
import { basicIndex, basicText, missing, source, sources } from './reader.ts'
import { renderSocial } from './social.ts'
import { path, type Locale } from '../src/shared.ts'

const dir = '.generated/public'
const snapshot = loadSnapshot()
const styles = readFileSync('src/site.css')
const model = readFileSync('../site/model.js')
const build = sha(
  Buffer.concat([
    styles,
    model,
    ...['client', 'passages', 'shared'].map((f) => readFileSync('src/' + f + '.ts')),
  ]),
).slice(0, 12)
const pages: string[] = []
const written = new Set<string>()
function write(file: string, data: string | Buffer) {
  if (written.has(file)) throw new Error('Duplicate output ' + file)
  written.add(file)
  const dest = join(dir, file)
  mkdirSync(dirname(dest), { recursive: true })
  writeFileSync(dest, data)
}
function page(l: Locale, p: Page) {
  const url = path(l, p.route)
  if (!p.noindex) pages.push(url)
  write(url.slice(1) + (url.endsWith('/') ? 'index.html' : ''), template(l, p, '', build))
}
rmSync(dir, { recursive: true, force: true })
write('assets/site.css', styles)
write('assets/model.js', model)
write('assets/lotus.svg', mark)
for (const name of [
  'macau.avif',
  'payments.avif',
  'wages.avif',
  'nominations.avif',
  'cover.woff2',
  'figures.woff2',
  'NotoSerifTC-OFL.txt',
  'Newsreader-OFL.txt',
]) {
  copyFileSync('art/' + name, join(dir, 'assets', name))
}
write('data/release.json', readFileSync('../results/release.json'))
for (const l of [0, 1] as const) {
  page(l, home(l, snapshot))
  page(l, methods(l, snapshot))
  page(l, findings(l, snapshot))
  page(l, missing(l))
  page(l, basicIndex(l, snapshot))
  page(l, sources(l, snapshot))
  snapshot.studies.forEach((s) => page(l, story(l, s, snapshot)))
  snapshot.basic.forEach((_, i) => page(l, basicText(l, snapshot, i)))
}
for (const doc of snapshot.docs.values()) {
  const { text, targets } = doc
  let href = ''
  if (text.some(Boolean)) {
    const json = JSON.stringify({ text, targets })
    href = '/texts/' + sha(json).slice(0, 24) + '.json'
    if (!written.has(href.slice(1))) write(href.slice(1), json)
  }
  for (const l of [0, 1] as const) page(l, source(l, doc, href))
}
write('data/pages.json', JSON.stringify(pages))
write(
  '_headers',
  `/*
  Content-Security-Policy: default-src 'self'; base-uri 'none'; object-src 'none'; frame-ancestors 'none'; form-action 'self'
  Referrer-Policy: strict-origin-when-cross-origin
  X-Content-Type-Options: nosniff
  Permissions-Policy: camera=(), microphone=(), geolocation=()
/texts/*
  Cache-Control: public, max-age=31536000, immutable
`,
)
mkdirSync(join(dir, 'social'), { recursive: true })
await renderSocial(join(dir, 'social'), snapshot.studies)
console.log(
  `Built ${[...written].filter((s) => s.endsWith('.html')).length} pages, ${snapshot.studies.length} studies, ${snapshot.docs.size} sources, 64 share images.`,
)
