import { esc, lang, other, path, translate, type Locale } from '../src/shared.ts'
import { git } from './data.ts'

const strokes: Record<string, string> = {
  arrow: 'M3 12h17m-6-6 6 6-6 6',
  back: 'M21 12H4m6 6-6-6 6-6',
  down: 'M12 3v17m-6-6 6 6 6-6',
  next: 'M9 5l7 7-7 7',
  out: 'M5 19 19 5M6 5h13v13',
  chevron: 'M5 9l7 7 7-7',
  globe:
    'M21.3 12a9.3 9.3 0 1 1-18.6 0 9.3 9.3 0 1 1 18.6 0M3 12h18M12 2.7c-5 5-5 13.6 0 18.6 5-5 5-13.6 0-18.6Z',
  search: 'M17.3 10.3a7.1 7.1 0 1 1-14.2 0 7.1 7.1 0 1 1 14.2 0ZM15.3 15.4 21 21',
  check: 'm4 13 5 5L20 6',
  copy: 'M9 9h12v12H9zM15 5V3H3v12h2',
  share: 'M12 15V2m-5 5 5-5 5 5M7 10H3v11h18V10h-4',
  menu: 'M3 6h18M3 12h18M3 18h18',
  reset: 'M4 4v6h6M4.3 10a8.2 8.2 0 1 1 .7 6',
  book: 'M12 6c-3-2-6-2-10-2v14c4 0 7 0 10 2 3-2 6-2 10-2V4c-4 0-7 0-10 2Zm0 0v14',
  paper: 'M5 2h10l5 5v15H5zM14 2v6h6M9 12h7M9 16h7',
  close: 'M6 6l12 12M6 18 18 6',
  light: 'M9 18c0-4-3.5-4-3.5-9a6.5 6.5 0 1 1 13 0c0 5-3.5 5-3.5 9ZM10 21h4',
  chain:
    'M14 8.5l1.3-1.3a4.9 4.9 0 0 1 7 7l-3.7 3.7a4.9 4.9 0 0 1-7 0M10 15.5l-1.3 1.3a4.9 4.9 0 0 1-7-7l3.7-3.7a4.9 4.9 0 0 1 7 0M8.5 14l7-4',
}
export function icon(name: string, size = 19) {
  return `<svg aria-hidden="true" class="icon i-${name}" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="${strokes[name]}"/></svg>`
}
const github = `<svg class="icon" aria-hidden="true" width="23" height="23" viewBox="0 0 24 24" fill="currentColor"><path fill-rule="evenodd" d="M12 .8a11.5 11.5 0 0 0-3.64 22.4c.58.11.79-.25.79-.55 0-.28-.01-1.19-.01-2.16-3.2.59-4.04-.79-4.29-1.5-.13-.35-.69-1.41-1.18-1.7-.4-.22-.98-.75-.01-.76.91-.02 1.55.84 1.76 1.18 1.04 1.75 2.71 1.25 3.77.95.1-.75.41-1.25.74-1.54-2.54-.29-5.2-1.27-5.2-5.68 0-1.25.45-2.29 1.17-3.1-.11-.29-.51-1.47.12-3.06 0 0 .96-.3 3.17 1.18a10.8 10.8 0 0 1 5.75 0c2.19-1.49 3.15-1.18 3.15-1.18.63 1.59.23 2.77.12 3.06.73.81 1.17 1.83 1.17 3.1 0 4.42-2.68 5.39-5.23 5.68.42.36.78 1.05.78 2.13 0 1.54-.01 2.78-.01 3.4 0 .3.21.66.79.55A11.5 11.5 0 0 0 12 .8Z"/></svg>`
export const lotus = `<svg width="54" height="51" viewBox="0 0 56 52" fill="none" aria-hidden="true" class="lotus"><g stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"><path d="M28 36C37 25 38 16 28 3C18 16 19 25 28 36ZM27 36C15 34 10 23 11 11C23 15 26 26 27 36ZM29 36C41 34 46 23 45 11C33 15 30 26 29 36Z"/><path d="M27 36C14 38 6 33 2 20C15 22 18 31 27 36Zm2 0c13 2 21-3 25-16-13 2-16 11-25 16ZM4 38C14 43 20 37 28 43C36 37 42 43 52 38M9 44C16 47 22 43 28 49C34 43 40 47 47 44"/></g></svg>`
export const mark = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-7 -9 70 70"><rect x="-7" y="-9" width="70" height="70" rx="14" fill="#084a42"/><g color="#fff7df">${lotus}</g></svg>`
export function emblem(l: Locale) {
  return `<a class="identity" href="${path(l)}" title="${translate(l)('澳門法例研究首頁', 'Direito de Macau · Início')}">${lotus}<span><b lang="zh-Hant-MO">澳門法例研究</b><small lang="en">MACAU LAW IN LEAN</small></span></a>`
}
export function share(l: Locale) {
  const t = translate(l)
  return `<div class="action-line needs-js"><button type="button" class="share" data-share>${icon('share', 17)}${t('分享', 'Partilhar')}</button><button type="button" data-copy class="share">${icon('copy', 16)}${t('複製連結', 'Copiar ligação')}</button><span class="feedback" role="status"></span></div>`
}
export function crumb(l: Locale, href: string, text: string) {
  return `<a class="back link" href="${path(l, href)}">${icon('back', 17)}${esc(text)}</a>`
}
export function external(url: string, title: string) {
  return `<a class="external" href="${esc(url)}" rel="noopener noreferrer" target="_blank">${esc(title)} ${icon('out', 15)}</a>`
}
export interface Page {
  route: string
  title: string
  description: string
  body: string
  image?: string
  article?: boolean
  model?: boolean
  noindex?: boolean
}
export function template(l: Locale, page: Page, base: string, build: string) {
  const t = translate(l)
  const { route, body, title, description, image = 'home', article, model, noindex } = page
  const name = t('澳門法例研究', 'Direito de Macau em Lean')
  const head = route ? title + ' · ' + name : name + ' — ' + title
  const url = base + path(l, route)
  const shareImage = base + '/social/' + (l ? 'pt-' : 'zh-') + image + '.jpg'
  const menu = [
    ['', t('首頁', 'Início')],
    ['findings/', t('研究發現', 'Descobertas')],
    ['basic-law/', t('基本法', 'Lei Básica')],
    ['methodology/', t('研究方法', 'Método')],
  ]
  const nav = menu
    .map(
      ([key, text]) =>
        `<a href="${path(l, key)}" ${(key ? route.startsWith(key) : !route) ? 'aria-current="page"' : ''}>${text}</a>`,
    )
    .join('')
  return `<!doctype html>
<html lang="${lang(l)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#f9f7f0">
<title>${esc(head)}</title>
<meta name="description" content="${esc(description)}">
${noindex ? '<meta name="robots" content="noindex,follow">' : ''}
<link rel="canonical" href="${url}">
<link rel="alternate" hreflang="zh-Hant-MO" href="${base + path(0, route)}">
<link rel="alternate" hreflang="pt" href="${base + path(1, route)}">
<link rel="alternate" hreflang="x-default" href="${base + path(0, route)}">
<link rel="icon" type="image/svg+xml" href="/assets/lotus.svg">
${!route ? '<link rel="preload" as="image" href="/assets/macau.avif" fetchpriority="high">' : ''}
<meta property="og:site_name" content="${name}">
<meta property="og:type" content="${article ? 'article' : 'website'}">
<meta property="og:locale" content="${l ? 'pt_PT' : 'zh_MO'}">
<meta property="og:title" content="${esc(title)}">
<meta property="og:description" content="${esc(description)}">
<meta property="og:url" content="${url}">
<meta property="og:image" content="${shareImage}">
<meta property="og:image:alt" content="${esc(title)}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/assets/site.css?v=${build}">
${model ? `<script src="/assets/model.js?v=${build}" defer></script>` : ''}
<script type="module" src="/assets/reader.js?v=${build}"></script>
</head>
<body>
<a href="#main" class="skip">${t('跳至內容', 'Ir para o conteúdo')}</a>
<header class="mast"><div class="wrap mast-row">
${emblem(l)}
<nav class="navigation" id="navigation" aria-label="${t('主選單', 'Navegação principal')}">${nav}</nav>
<div class="actions">
<a class="switch" data-language lang="${lang(other(l))}" href="${path(other(l), route)}">${icon('globe', 18)}${t('Português', '繁體中文')}</a>
<a class="repository" href="${git}" aria-label="GitHub" target="_blank" rel="noopener noreferrer">${github}</a>
<button class="hamburger" type="button" aria-expanded="false" aria-controls="navigation" aria-label="${t('選單', 'Menu')}">${icon('menu', 24)}${icon('close', 24)}</button>
</div></div></header>
<main tabindex="-1" id="main">${body}</main>
<footer><div class="wrap">
<div class="foot-top">${emblem(l)}<nav aria-label="${t('頁尾', 'Rodapé')}">${nav}${external(git, 'GitHub')}</nav></div>
<div class="foot-note"><p>${t('獨立研究計劃，內容僅供參考。法例的現行效力及個案適用情況，請查閱官方原文並諮詢專業人士。', 'Estudo independente, para fins informativos. Confirme a vigência dos diplomas nas fontes oficiais e procure aconselhamento profissional para casos concretos.')}</p>${external('https://bo.dsaj.gov.mo/', t('澳門特別行政區公報', 'Boletim Oficial da RAEM'))}</div>
</div></footer>
</body></html>`
}
