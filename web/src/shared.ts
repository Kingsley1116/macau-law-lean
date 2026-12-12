export type Locale = 0 | 1
export type Pair = [string, string]
export const groups = {
  money: ['金額核算', 'Valores'],
  rules: ['法律門檻', 'Limiares legais'],
  languages: ['中葡對讀', 'Versões linguísticas'],
  references: ['條文引用', 'Remissões'],
  history: ['版本與日期', 'Versões e datas'],
  records: ['公報核對', 'Boletim Oficial'],
} satisfies Record<string, Pair>
export interface Citation {
  label: Pair
  url: string
  doc?: string
  target?: string
}
export interface Study {
  id: number
  slug: string
  title: Pair
  category: keyof typeof groups
  summary: Pair
  body: Pair[]
  limit: Pair
  sources: Citation[]
  lean: string[]
}
export type Basic = [
  key: string,
  chapter: number,
  section: number,
  zhTitle: string,
  ptTitle: string,
  zhBody: string,
  ptBody: string,
]
export type Payment = [year: number, cnPos: number, cnCents: number, ptPos: number, ptCents: number]
export type Position = [number, number]
export type Passage = { lines: string[]; headings: [number, string][] }
export type Texts = [Passage | null, Passage | null]
export type Targets = Record<string, Position>
export const featured = [15, 8, 1]
export const pictures: Record<number, string> = { 1: 'nominations', 8: 'wages', 15: 'payments' }
export const chapterTitles: Pair[] = [
  ['序言', 'Preâmbulo'],
  ['總則', 'Princípios gerais'],
  [
    '中央和澳門特別行政區的關係',
    'Relacionamento entre as Autoridades Centrais e a Região Administrativa Especial de Macau',
  ],
  ['居民的基本權利和義務', 'Direitos e deveres fundamentais dos residentes'],
  ['政治體制', 'Sistema político'],
  ['經濟', 'Economia'],
  ['文化和社會事務', 'Cultura e assuntos sociais'],
  ['對外事務', 'Assuntos externos'],
  ['本法的解釋和修改', 'Interpretação e revisão desta Lei'],
  ['附則', 'Disposições complementares'],
  ['附件及修正案', 'Anexos e alterações'],
]
export const lang = (l: Locale) => (l ? 'pt' : 'zh-Hant-MO')
export const other = (l: Locale): Locale => (l ? 0 : 1)
export const translate = (l: Locale) => (a: string, b: string) => (l ? b : a)
export const path = (l: Locale, value = '') => (l ? '/pt/' : '/') + value
export const basicSlug = (key: string) => 'basic-law/' + key.replace(/^a(?=\d)/, '') + '/'
export const esc = (v: unknown) =>
  String(v)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;')
export const indexNo = (x: number) => String(x).padStart(2, '0')
export const num = (v: number, l: Locale = 0) => v.toLocaleString(l ? 'pt-PT' : 'en-US')
export const money = (v: number, l: Locale) =>
  (v / 100).toLocaleString(l ? 'pt-PT' : 'en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
export function normalise(s: string) {
  return s
    .normalize('NFKD')
    .replace(/[\u0300-\u036f\s,，]/g, '')
    .toLowerCase()
}
export const docUrl = (s: Citation, l: Locale) =>
  !s.doc
    ? ''
    : path(
        l,
        s.doc === 'BL'
          ? basicSlug(s.target || 'a1')
          : 'sources/' + s.doc + '/' + (s.target ? '?' + s.target : ''),
      )
export const categoryLabel = (s: Study, l: Locale) => groups[s.category][l]
export const findUrl = (s: Study, l: Locale) => path(l, 'findings/' + s.slug + '/')
export const basicLabel = (k: string, l: Locale) => {
  if (k === 'pr') return chapterTitles[0][l]
  if (k === 'c10' || k === 'c11')
    return translate(l)(
      k === 'c10' ? '附件一修正案' : '附件二修正案',
      k === 'c10' ? 'Alteração ao Anexo I' : 'Alteração ao Anexo II',
    )
  if (k.startsWith('an'))
    return translate(l)('附件' + ['', '一', '二', '三'][+k.slice(2)], 'Anexo ' + 'I'.repeat(+k.slice(2)))
  return translate(l)('第 ' + k.slice(1) + ' 條', 'Artigo ' + k.slice(1) + '.º')
}
export interface Calculator {
  wage: (
    ym: number,
    a: number,
    h: number,
    b: number,
    j: number,
    c: number,
    k: number,
  ) => {
    result: 'month' | 'three' | 'below' | 'review'
    equal: boolean
    pay: number
    hours: number
    rate?: number
  }
  instalments: (r: Payment[]) => [number, number, number, number, number, number] | null
  covers: (label: string, query: string) => boolean
}
export const samples = [
  [5760, 160, 5760, 160, 2560, 80],
  [2960, 80, 2960, 80, 5120, 160],
] as const
export const versions = [
  [300, 50],
  [400, 66],
] as const
// The fixed example covers May, June and July 2026. June has only 720 hours.
export const fieldLimits = [999999, 744, 999999, 720, 999999, 744] as const
export function displayRate(value: number, meets: boolean, minimum: number, l: Locale) {
  const formatted = money(value * 100, l)
  // A rate such as 10,499 / 300 must not appear to reach 35 after rounding.
  return !meets && formatted === money(minimum * 100, l) ? '< ' + formatted : formatted
}
export function wages(model: Calculator, values: readonly number[]) {
  // Keep every product in the original integer model below Number.MAX_SAFE_INTEGER.
  if (
    values.length !== 6 ||
    !values.every((v, i) => Number.isSafeInteger(v) && v >= i % 2 && v <= fieldLimits[i])
  )
    return null
  const [a, h, b, j, c, k] = values
  const x = model.wage(202607, a, h, b, j, c, k)
  if (!x.rate || x.result === 'review') return null
  return { ...x, rate: x.rate, weighted: x.pay / x.hours, simple: (a / h + b / j + c / k) / 3 }
}
export function nomination(index: number, groups: number) {
  const [members, minimum] = versions[index]
  return { members, minimum, share: minimum / members, remainder: members - groups * minimum }
}
