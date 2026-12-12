import assert from 'node:assert/strict'
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { gzipSync } from 'node:zlib'
import { test } from 'node:test'
import { preview } from 'vite'
import sharp from 'sharp'
import { sha } from '../scripts/data.ts'

const root = '.cloudflare/output/v1/workers/default/assets'
const files = readdirSync(root, { recursive: true, encoding: 'utf8' }).filter((f) =>
  statSync(join(root, f)).isFile(),
)
const read = (f: string) => readFileSync(join(root, f))
const text = (f: string) => read(f).toString('utf8')
const html = files.filter((f) => f.endsWith('.html'))
const pages: string[] = JSON.parse(text('data/pages.json'))
const published = new Set(pages)
const pathOf = (f: string) => '/' + f.replace(/index\.html$/, '')
const sourceFile = (p: string) => p.slice(1) + (p.endsWith('/') ? 'index.html' : '')
const urls = new Set(files.map(pathOf))

test('the complete bilingual site is self-contained, with no missing anchors or local data dependencies', () => {
  assert.equal(html.length, 664)
  assert.equal(published.size, 374)
  assert.equal(pages.length, published.size)
  assert(files.every((f) => !/(^|\/)(\.cache|local|node_modules|\.env)(\/|$)/.test(f)))
  for (const f of html) {
    const markup = text(f)
    const path = pathOf(f)
    const pt = path.startsWith('/pt/')
    assert(markup.includes(pt ? '<html lang="pt">' : '<html lang="zh-Hant-MO">'), path)
    assert.equal(markup.match(/<h1\b/g)?.length, 1, path)
    const ids = Array.from(markup.matchAll(/\sid="([^"]+)"/g), (m) => m[1])
    assert.equal(ids.length, new Set(ids).size, path)
    const noIndex = /^\/(?:pt\/)?(?:sources\/[^/]+\/|404\.html)$/.test(path)
    assert.equal(markup.includes('content="noindex,follow"'), noIndex, path)
    assert.equal(published.has(path), !noIndex, path)
    const other = pt ? path.slice(3) : '/pt' + path
    assert(markup.includes('href="' + other + '"'), path)
    assert.doesNotMatch(markup, /\/Users\/|file:\/\/|\.cache\/|site\/local\/|localhost:\d+/)
    for (const [, ref] of markup.matchAll(/\s(?:href|src|data-file|value)="([^"]+)"/g)) {
      if (ref.startsWith('#')) assert(ids.includes(ref.slice(1)), path + ' -> ' + ref)
      if (!ref.startsWith('/')) continue
      const target = ref.split(/[?#]/, 1)[0]
      assert(urls.has(target), path + ' -> ' + ref)
    }
    const card = markup.match(/property="og:image" content="([^"]+)"/)![1]
    assert(urls.has(card), card)
  }
})

test('only the chosen text is included per request, with a digest in every document URL', () => {
  const texts = files.filter((f) => f.startsWith('texts/'))
  assert.equal(texts.length, 140)
  for (const f of texts) {
    assert.equal(f, 'texts/' + sha(read(f)).slice(0, 24) + '.json')
    assert(JSON.parse(text(f)).text.some(Boolean))
  }
  assert(files.every((f) => statSync(join(root, f)).size < 25 * 1024 * 1024))
  const mismatch = text('sources/print-8f5ce124dceadfa1/index.html')
  assert.match(mismatch, /class="caution"/)
  assert.doesNotMatch(mismatch, /class="scroller legal"/)
  assert.equal(read('data/release.json').compare(readFileSync('../results/release.json')), 0)
})

test('each locale has an illustrated cover and 31 case-specific 1200 × 630 cards', async () => {
  const images = files.filter((f) => f.startsWith('social/'))
  assert.equal(images.length, 64)
  assert.equal(new Set(images.map((f) => sha(read(f)))).size, 64)
  for (const img of images) {
    const info = await sharp(read(img)).metadata()
    assert.deepEqual([info.width, info.height, info.format], [1200, 630, 'jpeg'], img)
  }
})

test('the home page, including all three lazy illustrations, stays under 300 KiB', () => {
  const common = files.filter(
    (f) => f.startsWith('assets/') && !f.endsWith('.txt') && !f.endsWith('model.js'),
  )
  for (const home of ['index.html', 'pt/index.html']) {
    assert.doesNotMatch(text(home), /<(?:img|script|iframe)\s[^>]*src="https?:|\/texts\/|\/model.js/)
    const total = [home, ...common].reduce(
      (s, file) => s + (/\.(woff2|avif)$/.test(file) ? read(file) : gzipSync(read(file))).length,
      0,
    )
    assert(total < 300 * 1024, home + ' ' + total + ' bytes')
  }
})

test('the real Workers preview serves every public URL, absolute metadata, sitemap, assets and both 404s', async (t) => {
  const server = await preview({ preview: { host: '127.0.0.1', port: 0 }, logLevel: 'silent' })
  t.after(async () => server.close())
  const address = server.httpServer.address()
  assert(address && typeof address !== 'string')
  const origin = 'http://127.0.0.1:' + address.port
  const request = (path: string, opts?: RequestInit) =>
    fetch(origin + path, { redirect: 'manual', ...opts })
  const paths = html.filter((f) => !f.endsWith('404.html')).map(pathOf)
  async function check(p: string) {
    const res = await request(p)
    assert.equal(res.status, 200, p)
    assert.match(res.headers.get('content-type') || '', /^text\/html/)
    assert.match(res.headers.get('content-security-policy') || '', /default-src 'self'/)
    const markup = await res.text()
    assert(markup.includes('<link rel="canonical" href="' + origin + p + '">'), p)
    assert(markup.includes('property="og:url" content="' + origin + p + '"'), p)
    assert(markup.includes('property="og:image" content="' + origin + '/social/'), p)
    assert.equal(markup.split('rel="alternate"').length, 4)
    assert.equal(
      markup.match(/<title>(.*?)<\/title>/)?.[1],
      text(sourceFile(p)).match(/<title>(.*?)<\/title>/)?.[1],
    )
  }
  for (let i = 0; i < paths.length; i += 6) await Promise.all(paths.slice(i, i + 6).map(check))
  const robots = await (await request('/robots.txt')).text()
  assert(robots.includes('Sitemap: ' + origin + '/sitemap.xml'))
  const sitemap = await (await request('/sitemap.xml')).text()
  const indexed = Array.from(sitemap.matchAll(/<loc>(.*?)<\/loc>/g), (m) => m[1])
  assert.deepEqual(
    indexed,
    pages.map((p) => origin + p),
  )
  for (const p of ['/not-a-page/', '/pt/not-a-page/', '/sources/missing/', '/pt/findings/gone/']) {
    const res = await request(p)
    assert.equal(res.status, 404, p)
    const body = await res.text()
    assert(body.includes(p.startsWith('/pt/') ? 'Página não encontrada' : '找不到這個頁面'), p)
  }
  const alias = await request('/findings/thousand-patacas?ref=demo')
  assert([301, 302, 307, 308].includes(alias.status))
  assert.equal(
    new URL(alias.headers.get('location')!, origin).href,
    origin + '/findings/thousand-patacas/?ref=demo',
  )
  const post = await request('/methodology/', { method: 'POST' })
  assert.equal(post.status, 405)
  for (const p of ['/', '/pt/', '/sitemap.xml', '/robots.txt']) {
    const head = await request(p, { method: 'HEAD' })
    assert.equal(head.status, 200)
    assert.equal(await head.text(), '')
  }
  for (const f of files.filter((f) => /^(assets|social|texts)\//.test(f))) {
    const res = await request('/' + f)
    assert.equal(res.status, 200, f)
    if (f.startsWith('texts/')) assert.match(res.headers.get('cache-control') || '', /immutable/)
    assert.equal(sha(Buffer.from(await res.arrayBuffer())), sha(read(f)), f)
  }
})
