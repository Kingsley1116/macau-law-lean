import {
  basicLabel,
  basicSlug,
  chapterTitles,
  esc,
  findUrl,
  indexNo,
  lang,
  other,
  path,
  translate,
  type Basic,
  type Locale,
  type Study,
} from '../src/shared.ts'
import { type Document, type Edition, type Snapshot, safeURL, stats } from './data.ts'
import { crumb, external, icon, share, type Page } from './ui.ts'

export function missing(l: Locale): Page {
  const t = translate(l)
  const title = t('找不到這個頁面', 'Página não encontrada')
  const description = t(
    '連結可能已更改。可以按關鍵字搜尋研究發現。',
    'A ligação pode ter mudado. Pesquise os estudos por palavra-chave.',
  )
  return {
    route: '404.html',
    title,
    description,
    noindex: true,
    body: `<div class="wrap zero"><div class="kicker">404</div><h1>${title}</h1><p>${description}</p><a class="button" href="${path(l, 'findings/')}">${t('瀏覽研究發現', 'Ver descobertas')}${icon('arrow')}</a></div>`,
  }
}
const chapter = (row: Basic) => (row[0].startsWith('an') || row[0].startsWith('c') ? 10 : row[1])
const blocks = (v: string) =>
  v
    .split('\n')
    .filter(Boolean)
    .map((line) => `<p>${esc(line)}</p>`)
    .join('')
const textCode = (l: Locale) => (l ? 'pt' : 'cn')
function tabs(l: Locale) {
  const t = translate(l)
  return `<div class="segmented needs-js" role="group" aria-label="${t('閱讀語言', 'Línguas de leitura')}">
  <button data-view="both" aria-pressed="true">${t('中葡對讀', 'Lado a lado')}</button>
  <button data-view="cn" lang="zh-Hant-MO" aria-pressed="false">中文</button>
  <button data-view="pt" lang="pt" aria-pressed="false">Português</button></div>`
}
function filter(l: Locale, placeholder: string, count: number) {
  const t = translate(l)
  return `<form class="tools needs-js" id="directory" role="search"><label class="searchbox">${icon('search')}<input type="search" name="q" placeholder="${placeholder}" aria-label="${placeholder}" maxlength="140"></label>
  <div class="results-bar"><span role="status" id="count">${t('共 ' + count + ' 項', count + ' resultados')}</span>
  <button type="button" class="link" data-clear>${t('清除搜尋', 'Limpar pesquisa')}${icon('reset', 16)}</button></div></form>
  <p id="empty" class="zero" hidden>${t('未找到相符項目，請試試其他關鍵字。', 'Sem resultados. Experimente outra palavra.')}</p>`
}
function related(l: Locale, studies: Study[]) {
  if (!studies.length) return ''
  return `<section class="related"><h2>${translate(l)('相關發現', 'Descobertas relacionadas')}</h2>${studies.map((s) => `<a class="link" href="${findUrl(s, l)}">${esc(s.title[l])}${icon('arrow')}</a>`).join('')}</section>`
}
export function basicIndex(l: Locale, db: Snapshot): Page {
  const t = translate(l)
  const title = t('澳門基本法', 'Lei Básica de Macau')
  const description = t(
    '逐條對讀 145 條正文、序言、附件及修正案。',
    'Compare as duas línguas nos 145 artigos, no preâmbulo, nos anexos e nas alterações.',
  )
  return {
    route: 'basic-law/',
    title,
    description,
    body: `<div class="wrap directory">
  <div class="page-intro"><div class="kicker">${t('中葡對讀', 'Chinês e português')}</div><h1>${title}</h1><p>${description}</p></div>
  ${filter(l, t('搜尋條號或中葡原文，如「宗教信仰」', 'Número ou texto, por exemplo «religião»'), db.basic.length)}
  <div class="chapters">${chapterTitles
    .map(
      ([cn, pt], i) => `<section data-group>
  <h2>${i > 0 && i < 10 ? `<span class="number">${indexNo(i)}</span>` : ''}${t(cn, pt)}</h2>
  <div class="article-links">${db.basic
    .filter((b) => chapter(b) === i)
    .map(
      (r) =>
        `<a data-entry data-key="${esc([r[0], ...r.slice(3)].join(' '))}" href="${path(l, basicSlug(r[0]))}">${basicLabel(r[0], l)}${icon('next', 15)}</a>`,
    )
    .join('')}</div>
  </section>`,
    )
    .join('')}</div></div>`,
  }
}
export function basicText(l: Locale, db: Snapshot, i: number): Page {
  const t = translate(l)
  const r = db.basic[i],
    k = r[0]
  const title = basicLabel(k, l) + ' · ' + t('澳門基本法', 'Lei Básica de Macau')
  const step = (offset: number) => {
    const b = db.basic[i + offset]
    if (!b) return '<span></span>'
    const prev = offset < 0
    return `<a class="link" rel="${prev ? 'prev' : 'next'}" href="${path(l, basicSlug(b[0]))}">${prev ? icon('back') : ''}${basicLabel(b[0], l)}${prev ? '' : icon('arrow')}</a>`
  }
  return {
    route: basicSlug(k),
    title,
    description: r[l ? 6 : 5].slice(0, 146),
    body: `
  <div class="wrap inner-head">${crumb(l, 'basic-law/', t('基本法目錄', 'Índice da Lei Básica'))}${share(l)}</div>
  <article class="wrap reading">
    <div class="kicker">${t('澳門基本法', 'Lei Básica')}<span></span>${chapterTitles[chapter(r)][l]}</div>
    <div class="reader-top"><h1>${basicLabel(k, l)}</h1>
    <div class="needs-js"><select id="basic-jump" aria-label="${t('跳至條文', 'Ir para artigo')}">
    ${db.basic.map((b) => `<option value="${path(l, basicSlug(b[0]))}" ${b[0] === k ? 'selected' : ''}>${basicLabel(b[0], l)}</option>`).join('')}
    </select></div></div>
    <div class="reader-tools">${tabs(l)}<span>${t('官方版本', 'Fonte oficial')} · ${t('澳門特別行政區公報', 'Boletim Oficial da RAEM')}</span></div>
    <div class="parallel" data-mode="both">${[l, other(l)]
      .map(
        (j) => `<section lang="${lang(j)}" data-side="${textCode(j)}">
      <div class="language-title"><b>${j ? 'Português' : '繁體中文'}</b>
      ${external('https://bo.dsaj.gov.mo/bo/i/1999/leibasica' + textCode(j) + '/default.asp#' + k, j ? 'Original' : '公報原文')}</div>
      <div class="legal"><h2>${esc(r[3 + j])}</h2>${blocks(r[j ? 6 : 5])}</div></section>`,
      )
      .join('')}</div>
    <nav class="prev-next" aria-label="${t('前後條文', 'Navegação entre artigos')}">${step(-1)}<a href="${path(l, 'basic-law/')}">${t('目錄', 'Índice')}</a>${step(1)}</nav>
    ${related(
      l,
      db.studies.filter((s) => s.sources.some((c) => c.doc === 'BL' && c.target === k)),
    )}
  </article>`,
  }
}
function docName(doc: Document, l: Locale) {
  return (doc.editions[l] || doc.editions[other(l)])![0]
}
export function sources(l: Locale, db: Snapshot): Page {
  const t = translate(l)
  const title = t('相關文書', 'Diplomas e fontes')
  const description = t(
    `收錄 ${stats.reading_records} 筆選讀及研究引用的公報資料。部分歷史文書只可查看原刊或目錄。`,
    `Uma selecção de ${stats.reading_records} textos e referências do Boletim. Para alguns diplomas históricos, só está disponível a edição impressa ou o catálogo.`,
  )
  const rows = [...db.docs.values()].sort(
    (a, b) =>
      Number(!!b.related.length) - Number(!!a.related.length) ||
      docName(a, l).localeCompare(docName(b, l), l ? 'pt' : 'zh-Hant', { numeric: true }),
  )
  return {
    route: 'sources/',
    title,
    description,
    body: `<div class="wrap directory">
    <div class="page-intro"><div class="kicker">${t('研究資料', 'Documentação')}</div><h1>${title}</h1><p>${description}</p></div>
    ${filter(l, t('搜尋文書名稱、編號或目錄編號', 'Pesquisar por título, número ou registo'), rows.length)}
    <div class="directory-rows">${rows
      .map(
        (
          d,
        ) => `<a data-entry data-key="${esc(d.key + ' ' + docName(d, other(l)))}" href="${path(l, 'sources/' + d.key + '/')}">
      <span>${d.text.filter(Boolean).length === 2 ? t('中葡正文', 'Chinês e português') : d.text[0] ? t('中文正文', 'Chinês') : d.text[1] ? t('葡文正文', 'Português') : d.editions.some((e) => e?.[10] || e?.[6]) ? t('原刊影印', 'Digitalização') : t('目錄', 'Catálogo')}</span><strong>${esc(docName(d, l))}</strong>${icon('arrow')}</a>`,
      )
      .join('')}</div></div>`,
  }
}
function official(e: Edition, l: Locale) {
  const t = translate(l)
  const meta = e[11],
    review = meta?.review || meta,
    page = meta?.start || meta
  const mismatch = review?.scan && !['match', 'supplement'].includes(review.scan)
  const links = []
  const volume = e[10]
  if (e[4] === 'stored' && e[3] && !e[3].split('#')[0].toLowerCase().endsWith('.pdf') && !meta?.empty)
    links.push(external(safeURL(e[3]), t('公報網頁', 'Original')))
  if (e[6] && !mismatch && !volume) {
    const suffix = page?.page ? '#page=' + page.page : ''
    links.push(external(safeURL(e[6].split('#')[0] + suffix), t('原刊 PDF', 'PDF original')))
  }
  if (volume) {
    const link = page?.page ? volume.split('#')[0] + '#page=' + page.page : volume
    const label =
      page?.printed && page.printed !== '-'
        ? t('原刊第 ' + page.printed + ' 頁', 'Boletim, p. ' + page.printed)
        : volume.includes('#page=')
          ? t('摘錄 PDF', 'Extracto em PDF')
          : t('整期公報', 'Edição completa')
    links.push(external(safeURL(link), label))
  }
  if (e[5]) links.push(external(safeURL(e[5]), t('當期目錄', 'Sumário')))
  return `<div class="official">${links.join('')}</div>
  ${mismatch ? `<p class="caution">${t('目錄連結與文書資料有出入，請核對當期公報。', 'Há uma divergência entre o catálogo e a digitalização. Consulte a edição do Boletim.')}</p>` : ''}`
}
export function source(l: Locale, d: Document, dataPath: string): Page {
  const t = translate(l)
  const title = docName(d, l)
  const description = t(
    '研究引用文書。網頁可能已整合修訂，核對歷史版本請查看當期公報。',
    'O texto em linha pode incluir alterações posteriores. Para a versão histórica, consulte o Boletim da época.',
  )
  const pane = (i: Locale) => {
    const edition = d.editions[i]
    const text = d.text[i]
    const v = translate(i)
    const fallback = !edition
      ? v('此語文沒有目錄紀錄。', 'Sem registo nesta língua.')
      : edition[11]?.empty
        ? v('此頁沒有中文正文。', 'Sem texto em português nesta página.')
        : edition[10]?.includes('#page=')
          ? v('原刊只列出摘錄。', 'O Boletim contém apenas um extracto.')
          : edition[10] || edition[6]
            ? v('此處未收錄正文，請核對公報。', 'Consulte a edição do Boletim. O texto não está incluído.')
            : v('只有目錄資料，未取得正文。', 'Apenas o registo de catálogo está disponível.')
    return `<section lang="${lang(i)}" data-side="${textCode(i)}">
      <div class="language-title"><b>${v('繁體中文', 'Português')}</b></div>
      <div class="source-head"><h2>${esc(edition?.[0] || title)}</h2>
        ${edition ? `<p>${esc(edition[2])}</p>${official(edition, i)}` : ''}</div>
      ${
        text
          ? `<div class="source-nav needs-js">
        <select hidden aria-label="${v('選擇條號', 'Artigo')}"></select>
        <div><button type="button" data-prev disabled aria-label="${v('上一段', 'Anterior')}">${icon('back', 17)}</button><small class="position"></small>
        <button type="button" data-next disabled aria-label="${v('下一段', 'Seguinte')}">${icon('arrow', 17)}</button></div>
        </div>
        <div class="scroller legal" tabindex="0" aria-label="${v('中文正文', 'Texto em português')}">${text.lines
          .slice(0, 40)
          .map((v) => `<p>${esc(v)}</p>`)
          .join('')}</div>
        ${text.lines.length > 40 ? `<noscript>${v('顯示首 40 段，完整內容請參閱公報。', 'Primeiros 40 blocos. Consulte o Boletim para o texto integral.')}</noscript>` : ''}`
          : `<div class="source-empty">${esc(fallback)}</div>`
      }
    </section>`
  }
  return {
    route: 'sources/' + d.key + '/',
    title,
    description,
    noindex: true,
    body: `<div class="wrap inner-head">${crumb(l, 'sources/', t('相關文書', 'Diplomas'))}${share(l)}</div>
  <article class="wrap reading document" id="source" data-file="${esc(dataPath)}">
    <div class="kicker">${t('公報目錄', 'Boletim Oficial')}<span></span>${esc(d.key)}</div>
    <h1>${esc(title)}</h1><p class="muted">${description}</p>
    ${related(l, d.related)}
    <div class="reader-tools">${tabs(l)}<span class="source-status" role="status"></span></div>
    <div class="parallel" data-mode="both">${pane(l)}${pane(other(l))}</div>
  </article>`,
  }
}
