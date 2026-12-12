import assert from 'node:assert/strict'
import { test } from 'node:test'
import { calc, checked, loadSnapshot, parseData, release, stats, validateStudies } from '../scripts/data.ts'
import {
  basicLabel,
  basicSlug,
  displayRate,
  docUrl,
  money,
  nomination,
  normalise,
  samples,
  wages,
} from '../src/shared.ts'

const db = loadSnapshot()

test('use the verified snapshot and the complete bilingual editorial set', () => {
  assert.equal(stats.catalogue_records, 46206)
  assert.equal(stats.nodes, 787203)
  assert.equal(stats.rules, 220)
  assert.equal(release.roundtrip.files, 123009)
  assert.equal(db.lastDay, '2026/12/09')
  assert.equal(db.studies.length, 31)
  assert.equal(db.studies.flatMap((s) => s.sources).length, 125)
  assert.equal(db.proofs.size, 13)
  assert.equal(db.docs.size, 144)
  assert.equal([...db.docs.values()].filter((d) => d.text.some(Boolean)).length, 140)
  assert.equal([...db.docs.values()].flatMap((d) => d.text.filter(Boolean)).length, 259)
  assert.equal(db.basic.length, 151)
  assert.equal(new Set(db.basic.map(([key]) => basicSlug(key))).size, 151)
  for (let i = 1; i <= 145; i++) {
    const r = db.basic.find(([k]) => k === 'a' + i)!
    assert(r[5] && r[6], String(i))
    assert.equal(basicSlug(r[0]), 'basic-law/' + i + '/')
    assert.equal(basicLabel(r[0], 1), 'Artigo ' + i + '.º')
  }
  assert.equal(basicLabel('an1', 0), '附件一')
  assert.equal(basicLabel('c10', 1), 'Alteração ao Anexo I')
  assert.equal(
    db.studies.flatMap((s) => s.lean).every((p) => db.proofs.get(p)?.trim()),
    true,
  )
})

test('fail closed on a changed digest, a non-JSON wrapper or an invalid translation', () => {
  const key = 'site/basic.js',
    digest = release.sha256[key]
  try {
    release.sha256[key] = '0000'
    assert.throws(() => checked(key), /Snapshot mismatch/)
  } finally {
    release.sha256[key] = digest
  }
  assert.throws(() => parseData('window.BASIC=unknown();', 'BASIC'))
  for (const change of ['duplicate', 'empty', 'unsafe']) {
    const studies = structuredClone(db.studies)
    if (change === 'duplicate') studies[1].slug = studies[0].slug
    if (change === 'empty') studies[9].body[0][1] = ' '
    if (change === 'unsafe') studies[10].sources[0].url = 'https://invalid.example/'
    assert.throws(() => validateStudies(studies))
  }
})

test('every precise source reference resolves to a real passage in the intended edition', () => {
  const references = db.studies.flatMap((s) => s.sources)
  for (const ref of references) {
    if (!ref.doc) continue
    if (ref.doc === 'BL') assert(db.basic.some((r) => r[0] === ref.target))
    else {
      const doc = db.docs.get(ref.doc)!
      assert(doc)
      if (ref.target) {
        const pos = doc.targets[ref.target]
        assert(pos.some((n) => n > 0))
        for (const i of [0, 1] as const) if (pos[i]) assert(doc.text[i]?.lines[pos[i] - 1])
      }
    }
    assert.equal(docUrl(ref, 1), '/pt' + docUrl(ref, 0))
  }
  const process = db.docs.get('17551')!
  const pos = process.targets['article=986']
  assert.match(process.text[0]!.lines[pos[0] - 1], /第九百八十六條/)
  assert.match(process.text[1]!.lines[pos[1] - 1], /986/)
  assert.notDeepEqual(
    db.docs.get('17332')!.targets['passage=reference'],
    db.docs.get('17332')!.targets['passage=appendix'],
  )
  assert.equal(db.docs.get('45420')!.targets['item=5'].filter(Boolean).length, 2)
  assert.equal(db.docs.get('34815')!.targets['lang=pt&pos=11'][1], 11)
})

test('nine instalments use integer centavos and one discrepancy in the third row', () => {
  const result = calc.instalments(db.payments)!
  assert.deepEqual(result, [9, 4008220000, 4008220000, 4008220000, 4008320000, 1])
  assert.deepEqual(
    db.payments.flatMap((r, i) => (r[2] !== r[4] ? [i] : [])),
    [3],
  )
  assert.equal(db.payments[3][4] - db.payments[3][2], 100000)
  assert.equal(money(result[4] - result[3], 0), '1,000.00')
  assert.match(money(result[4] - result[3], 1), /^1\s?000,00$/)
  assert.equal(calc.instalments(db.payments.slice(1)), null)
})

test('only the weighted three-month rate matches the two published examples', () => {
  const a = wages(calc, samples[0])!,
    b = wages(calc, samples[1])!
  assert.deepEqual(
    [a.rate, a.pay, a.hours, a.weighted, a.result, a.equal],
    [35, 14080, 400, 35.2, 'three', false],
  )
  assert.deepEqual(
    [b.rate, b.pay, b.hours, b.weighted, b.result, b.equal],
    [35, 11040, 320, 34.5, 'below', true],
  )
  assert.equal(a.simple.toFixed(2), '34.67')
  assert.equal(b.simple.toFixed(2), '35.33')
  assert.equal(wages(calc, [0, 80, 0, 80, 2800, 80])?.result, 'month')
  assert.equal(wages(calc, [3501, 100, 3500, 100, 3499, 100])?.result, 'three')
  assert.equal(wages(calc, [3500, 100, 3500, 100, 3499, 100])?.result, 'below')
  assert.equal(wages(calc, [999999, 744, 999999, 720, 999999, 744])?.result, 'month')
  assert.equal(wages(calc, [1, 744, 1, 721, 1, 744]), null)
  for (const bad of [
    [],
    [0, 0, 0, 0, 0, 0],
    [20, 1, 20, 1, 30, 0],
    [0, 2, 1, 745, 1, 2],
    [1000000, 1, 1, 2, 1, 1],
    [-1, 1, 2, 3, 0, 1],
    [NaN, 1, 1, 1, 1, 1],
    [0, 1, 2.4, 1, 3, 1],
    [1, 1, 2, 3, 0, Infinity],
  ])
    assert.equal(wages(calc, bad), null)
})

test('rounded figures stay on the correct side of the wage threshold', () => {
  const x = wages(calc, [3500, 100, 3500, 100, 3499, 100])!
  assert.equal(displayRate(x.weighted, x.result === 'three', x.rate, 0), '< 35.00')
  assert.equal(displayRate(x.simple, x.equal, x.rate, 1), '< 35,00')
  assert.equal(displayRate(35, true, 35, 0), '35.00')
})

test('raising the required number of nominations decreases its share but keeps the six-group cap', () => {
  const a = nomination(0, 6),
    b = nomination(1, 6)
  assert(a.minimum < b.minimum && a.share > b.share)
  assert.deepEqual([a.remainder, b.remainder], [0, 4])
  assert.deepEqual([nomination(0, 7).remainder, nomination(1, 7).remainder], [-50, -62])
  assert.deepEqual([nomination(0, 1).remainder, nomination(1, 1).remainder], [250, 334])
})

test('Portuguese accents, full-width numbers and thousands separators do not block a search', () => {
  assert.equal(normalise('REMISSÕES'), normalise('remissoes'))
  assert.equal(normalise('1,000'), normalise('１ ０００'))
  assert.equal(normalise('第　１　條'), normalise('第1條'))
})
