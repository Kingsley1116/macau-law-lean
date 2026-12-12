// HTML is generated at build time. Only the final public origin is unknown
// until the Worker is reached via a custom domain or a workers.dev address.
function metadata(origin: string, attr: string) {
  return {
    element(el: Element) {
      const value = el.getAttribute(attr)
      if (value?.startsWith('/')) el.setAttribute(attr, origin + value)
    },
  }
}
export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url)
    const { origin, pathname } = url
    if (request.method !== 'GET' && request.method !== 'HEAD')
      return new Response(null, { status: 405, headers: { Allow: 'GET, HEAD' } })
    const reply = (s: string, type: string) =>
      new Response(request.method === 'HEAD' ? null : s, {
        headers: { 'Content-Type': type + '; charset=utf-8', 'Cache-Control': 'public, max-age=600' },
      })
    if (pathname === '/robots.txt')
      return reply(`User-agent: *\nAllow: /\nSitemap: ${origin}/sitemap.xml\n`, 'text/plain')
    if (pathname === '/sitemap.xml') {
      const list = await env.ASSETS.fetch(new URL('/data/pages.json', origin))
      if (!list.ok) return new Response(null, { status: 503 })
      const pages = await list.json<string[]>()
      const links = pages.map((p) => `<url><loc>${origin}${p}</loc></url>`).join('\n')
      return reply(
        `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${links}</urlset>`,
        'application/xml',
      )
    }
    let response = await env.ASSETS.fetch(request)
    if (response.status === 404 && pathname.startsWith('/pt/')) {
      const local = await env.ASSETS.fetch(new URL('/pt/404', origin))
      if (local.ok) response = new Response(local.body, { status: 404, headers: local.headers })
    }
    if (!response.headers.get('Content-Type')?.startsWith('text/html') || !response.body) return response
    const link = metadata(origin, 'href'),
      meta = metadata(origin, 'content')
    return new HTMLRewriter()
      .on('link[rel="canonical"]', link)
      .on('link[rel="alternate"]', link)
      .on('meta[property="og:url"]', meta)
      .on('meta[property="og:image"]', meta)
      .transform(response)
  },
} satisfies ExportedHandler<Env>
