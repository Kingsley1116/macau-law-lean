import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { gunzipSync } from 'node:zlib'
import assert from 'node:assert/strict'
import {
  groups,
  type Basic,
  type Study,
  type Texts,
  type Payment,
  type Targets,
  type Calculator,
  type Position,
} from '../src/shared.ts'

export const calc = createRequire(import.meta.url)('../../site/model.js') as Calculator
export const sha = (v: string | Buffer) => createHash('sha256').update(v).digest('hex')
const file = (p: string) => readFileSync('../' + p)
const json = (p: string) => JSON.parse(readFileSync(p, 'utf8'))
const decode = (s: string) => JSON.parse(gunzipSync(Buffer.from(s, 'base64')).toString('utf8'))
export const release = json('../results/release.json')
export const stats: Record<string, number> = release.stats
export const git = 'https://github.com/Kingsley1116/macau-law-lean'
export const checked = (name: string) => {
  const raw = file(name)
  assert.equal(sha(raw), release.sha256[name], 'Snapshot mismatch: ' + name)
  return raw
}
export function parseData(raw: string, name: string) {
  const pre = 'window.' + name + '='
  const line = raw.split('\n').find((l) => l.startsWith(pre))
  assert(line && line.endsWith(';'), 'Invalid data wrapper ' + name)
  return JSON.parse(line.slice(pre.length, -1))
}
export type Scan = {
  page?: number
  printed?: string
  heading?: string
  scan?: string
  empty?: string
  start?: Scan
  parent?: string
  review?: Scan
}
export type Edition = [
  title: string,
  summary: string,
  date: string,
  official: string,
  state: string,
  issue: string,
  pdf: string,
  raw: string,
  rows: unknown[],
  extra: string,
  volume: string,
  scan?: Scan,
]
type CatalogueRow = [
  key: string,
  cn: Edition | null,
  pt: Edition | null,
  chunk: number,
  status: string[] | null,
  flag: string,
  day: string | null,
  payments: Payment[],
]
export interface Document {
  key: string
  editions: [Edition | null, Edition | null]
  text: Texts
  targets: Targets
  related: Study[]
}
export interface Snapshot {
  studies: Study[]
  basic: Basic[]
  docs: Map<string, Document>
  payments: Payment[]
  proofs: Map<string, string>
  lastDay: string
}
export const safeURL = (url: string) => {
  const u = new URL(url)
  assert(
    u.protocol === 'https:' &&
      !u.username &&
      !u.password &&
      (u.hostname.endsWith('.gov.mo') ||
        u.hostname === 'diariodarepublica.pt' ||
        u.hostname.endsWith('.diariodarepublica.pt') ||
        u.hostname.endsWith('.dre.pt') ||
        u.hostname === 'www.al.gov.mo'),
    'Unexpected public URL ' + url,
  )
  return url
}
function pair(v: unknown) {
  assert(
    Array.isArray(v) && v.length === 2 && v.every((s) => typeof s === 'string' && s.trim().length > 0),
    'Missing bilingual text',
  )
}
export function validateStudies(studies: Study[]) {
  assert.equal(studies.length, 31)
  assert.equal(new Set(studies.map((s) => s.slug)).size, studies.length)
  for (const [i, s] of studies.entries()) {
    assert.equal(i + 1, s.id)
    assert.match(s.slug, /^[a-z0-9]+(?:-[a-z0-9]+)*$/)
    assert(Object.hasOwn(groups, s.category))
    assert(s.body.length >= 2 && s.sources.length >= 1)
    ;[s.title, s.summary, s.limit, ...s.body].forEach(pair)
    s.sources.forEach((x) => {
      pair(x.label)
      assert(x.doc || x.url)
      if (x.url) safeURL(x.url)
      if (x.doc) assert.match(x.doc, /^(BL|\d+|(?:print|pdf)-[a-z0-9]+)$/)
      if (x.target) assert(x.doc)
    })
    for (const name of s.lean) assert.match(name, /^[A-Za-z0-9]+\.lean$/)
  }
}
function targets(key: string, texts: Texts, related: Study[], confirmations: string[][]): Targets {
  const out: Targets = {}
  for (const s of related.flatMap((x) => x.sources)) {
    if (s.doc !== key || !s.target) continue
    const params = new URLSearchParams(s.target)
    const pos: Position = [0, 0]
    for (const i of [0, 1] as const) {
      const language = i ? 'pt' : 'cn'
      const text = texts[i]
      if (!text) continue
      const n = params.get('article')
      if (n) {
        const matching = text.headings.filter(([, label]) => calc.covers(label, n))
        if (matching.length === 1) pos[i] = matching[0][0]
      } else if (params.get('lang') === language) {
        pos[i] = Number(params.get('pos'))
      } else if (params.has('item')) {
        const matches = confirmations.filter((r) => r[0] === key && r[2] === params.get('item'))
        if (matches.length === 1) pos[i] = Number(matches[0][i ? 6 : 3])
      } else if (key === '17332' && params.has('passage')) {
        const phrases =
          params.get('passage') === 'reference'
            ? ['本規章第11條和附則4', 'número 11 do Apêndice 4.º']
            : ['11. 澳門民用航空局在重新認可', '11. Serão tidos em conta, no processo de revalidação']
        const hits = text.lines.flatMap((line, j) => (line.includes(phrases[i]) ? [j + 1] : []))
        if (hits.length === 1) pos[i] = hits[0]
      }
      assert(
        Number.isInteger(pos[i]) && pos[i] >= 0 && pos[i] <= text.lines.length,
        'Invalid text position in ' + key,
      )
    }
    assert(
      pos.some((n) => n > 0),
      'Unresolved study target ' + key + '?' + s.target,
    )
    out[s.target] = pos
  }
  return out
}
export function loadSnapshot(): Snapshot {
  assert(!release.partial && release.roundtrip?.files, 'Only publish a verified snapshot')
  const studies: Study[] = ['01-10', '11-20', '21-31'].flatMap((k) => json('content/' + k + '.json'))
  validateStudies(studies)
  const basic: Basic[] = parseData(checked('site/basic.js').toString(), 'BASIC')
  const catalogue: CatalogueRow[] = decode(parseData(checked('site/catalogue.js').toString(), 'CATALOGUE'))
  const readings: Record<string, string> = parseData(checked('site/readings.js').toString(), 'READINGS')
  const confirmations = gunzipSync(checked('results/confirmations.tsv.gz'))
    .toString()
    .trim()
    .split('\n')
    .map((line) => line.split('\t'))
  const listed = new Map(catalogue.map((row) => [row[0], row]))
  assert.equal(listed.size, stats.catalogue_records + 1)
  assert.equal(basic.filter((b) => /^a\d+$/.test(b[0])).length, stats.basic_articles)
  const proofs = new Map<string, string>()
  const keys = new Set(Object.keys(release.readings))
  assert.equal(keys.size, stats.reading_records)
  for (const s of studies) {
    for (const p of s.lean) proofs.set(p, file('MacauLaw/' + p).toString('utf8'))
    for (const x of s.sources) {
      if (x.doc === 'BL') assert(basic.some((b) => b[0] === (x.target || 'a1')))
      else if (x.doc) keys.add(x.doc)
    }
  }
  const docs = new Map<string, Document>()
  for (const key of keys) {
    const row = listed.get(key)
    assert(row, 'Missing catalogue reference ' + key)
    const hash = release.readings[key]
    const text: Texts = [null, null]
    if (hash) {
      const encoded = readings[hash]
      assert(encoded && sha(encoded) === hash, 'Invalid reading ' + key)
      const languages = decode(encoded)
      for (const i of [0, 1] as const) {
        const edition = languages[i ? 'pt' : 'cn']
        if (edition) text[i] = { lines: edition[0], headings: edition[2] }
      }
    }
    const related = studies.filter((s) => s.sources.some((x) => x.doc === key))
    docs.set(key, {
      key,
      editions: [row[1], row[2]],
      text,
      targets: targets(key, text, related, confirmations),
      related,
    })
  }
  const payments = listed.get('34815')![7]
  assert.deepEqual(calc.instalments(payments), [9, 4008220000, 4008220000, 4008220000, 4008320000, 1])
  const lastDay = catalogue.reduce((last, row) => {
    const day = (row[1] || row[2])?.[2]?.match(/\d{4}\/\d\d\/\d\d/)?.[0]
    return day && day > last ? day : last
  }, '')
  return { studies, basic, docs, payments, proofs, lastDay }
}
