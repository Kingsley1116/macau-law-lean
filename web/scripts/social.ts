import { Resvg } from '@resvg/resvg-js'
import sharp from 'sharp'
import { esc, indexNo, pictures, translate, type Locale, type Study } from '../src/shared.ts'
import { lotus } from './ui.ts'

const ink = '#073f3b',
  red = '#c03927'
const font = { fontFiles: ['art/social.ttf'], loadSystemFonts: false, defaultFontFamily: 'Macau Study' }
const frame = (s: string) =>
  `<svg width="1200" height="630" xmlns="http://www.w3.org/2000/svg"><g font-family="Macau Study" font-weight="700" fill="${ink}">${s}</g></svg>`
const txt = (value: string, x: number, y: number, size: number, fill = ink) =>
  `<text x="${x}" y="${y}" font-size="${size}" fill="${fill}">${esc(value)}</text>`
function width(value: string, size: number) {
  return new Resvg(frame(txt(value, 0, 240, size)), { font }).innerBBox()?.width || 0
}
function wrap(title: string, l: Locale, size: number, limit = 564) {
  const words = l ? title.split(' ') : title.match(/[A-Za-z0-9]+(?:[,.]\d+)*|./gu)!
  const lines: string[] = []
  let row = ''
  for (const word of words) {
    const candidate = (row && l ? row + ' ' : row) + word
    if (row && width(candidate, size) > limit && !/^[，。？：！、」》]/u.test(word)) {
      lines.push(row)
      row = word
    } else row = candidate
  }
  return [...lines, row]
}
export function titleLayout(title: string, l: Locale) {
  // Keep short clauses together, then balance longer headlines across the available lines.
  if (!l && title.split('，').length === 2) {
    const split = title.indexOf('，') + 1
    const lines = [title.slice(0, split), title.slice(split)]
    for (let size = 62; size >= 46; size -= 2) {
      if (lines.every((a) => width(a, size) <= 576)) return { lines, size }
    }
  }
  let size = l ? 54 : 62,
    lines = wrap(title, l, size)
  while (
    (lines.length > 4 || (lines.length === 4 && size > 47) || lines.some((a) => width(a, size) > 580)) &&
    size > 32
  ) {
    size -= 1
    lines = wrap(title, l, size)
  }
  for (let limit = 540; limit >= 380; limit -= 24) {
    const balanced = wrap(title, l, size, limit)
    if (balanced.length > lines.length || balanced.some((a) => width(a, size) > 580)) break
    lines = balanced
  }
  if (lines.length > 4 || lines.some((a) => width(a, size) > 580))
    throw new Error('Social title does not fit: ' + title)
  return { lines, size }
}
export async function renderSocial(folder: string, stories: Study[]) {
  const drawings = new Map<string, Buffer>()
  for (const img of ['macau', ...Object.values(pictures)]) {
    const layer = await sharp('art/' + img + '.avif')
      .resize(500, 345, { fit: 'contain', background: '#ffffff' })
      .png()
      .toBuffer()
    drawings.set(img, layer)
  }
  for (const l of [0, 1] as const) {
    const t = translate(l)
    for (const s of [undefined, ...stories]) {
      const title =
        s?.title[l] || t('我們用數學，重新讀澳門法律。', 'As leis de Macau pela lente da matemática.')
      const { lines, size } = titleLayout(title, l)
      const y = 349 - (lines.length - 1) * size * 0.65
      const visual = s && pictures[s.id] ? pictures[s.id] : 'macau'
      const tag = s
        ? t('研究發現', 'DESCOBERTA') + '  /  ' + indexNo(s.id)
        : t('法律與數學', 'DIREITO E MATEMÁTICA')
      const svg = frame(`<rect width="1200" height="630" fill="#faf7ed"/>
      <path d="M60 130H1140M60 526H1140" stroke="#95aaa0"/>
      <g transform="translate(60 47)" color="${ink}">${lotus}</g>
      ${txt('澳門法例研究', 140, 86, 35)}${txt('MACAU LAW IN LEAN', 815, 83, 27)}
      ${txt(tag, 62, 186, 23, red)}
      ${lines.map((line, i) => txt(line, 60, y + size * 0.45 + i * size * 1.3, size)).join('')}
      ${txt(t('31 個研究案例', '31 estudos de caso'), 62, 586, 23)}${txt('LEAN 4     /     2026', 908, 585, 23)}`)
      const rendered = new Resvg(svg, { font }).render().asPng()
      await sharp(rendered)
        .composite([{ input: drawings.get(visual)!, left: 648, top: 159, blend: 'multiply' }])
        .jpeg({ quality: 86, mozjpeg: true })
        .toFile(folder + '/' + (l ? 'pt-' : 'zh-') + (s?.slug || 'home') + '.jpg')
    }
  }
}
