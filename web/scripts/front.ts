import {
  esc,
  categoryLabel,
  featured,
  findUrl,
  groups,
  indexNo,
  num,
  path,
  pictures,
  translate,
  type Locale,
  type Study,
} from '../src/shared.ts'
import { git, release, stats, type Snapshot } from './data.ts'
import { external, icon, type Page } from './ui.ts'

const illustrations = [
  '<path d="M6 7h16l4 5h13v25H6zM10 7V3h11l4 4h10v5M6 15h33M12 20h20M12 24h20M12 28h13"/><path d="M18 33h9"/>',
  '<path d="M22 10C16 6 10 6 5 6v27c7 0 11 0 17 4 6-4 10-4 17-4V6c-5 0-11 0-17 4Zm0 0v27M2 10v27c7-1 13 0 20 3 7-3 13-4 20-3V10M9 12l9 2M9 17l9 2M9 22l9 2M26 14l9-2M26 19l9-2M26 24l9-2"/>',
  '<path d="M22 6v28M11 39h22M15 35h14M6 13l16-4 16 4M4 25l6-12 6 12M28 25l6-12 6 12M3 25h14c0 7-14 7-14 0ZM27 25h14c0 7-14 7-14 0Z"/><circle cx="22" cy="5" r="2.4"/>',
  '<path d="M5 9h9v8H5zM29 4h10v8H29zM29 18h10v8H29zM29 32h10v8H29zM14 13h7m8-5h-8v28h8m0-14h-8"/><path d="M9 22v12m-4-4 4 4 4-4"/>',
  '<path d="M22 3c6 5 12 5 16 6v11c0 10-7 16-16 21C13 36 6 30 6 20V9c4-1 10-1 16-6Z"/><path d="M22 8c4 3 9 4 12 4v8c0 7-5 12-12 16-7-4-12-9-12-16v-8c3 0 8-1 12-4Z"/><path d="m15 21 5 5 9-10"/>',
]
function figures(l: Locale) {
  const t = translate(l)
  const values = [
    [num(stats.catalogue_records, l), t('公報目錄紀錄', 'Registos do Boletim')],
    [
      `${stats.basic_articles}<small> / ${stats.basic_articles}</small>`,
      t('基本法條文建模', 'Artigos da Lei Básica'),
    ],
    [num(stats.rules, l), t('形式化規則', 'Regras formais')],
    [num(stats.nodes, l), t('結構核查', 'Verificações estruturais')],
    [num(release.roundtrip.files, l), t('原始檔案還原', 'Ficheiros reconstituídos')],
  ]
  return `<aside class="numbers" aria-label="${t('研究統計', 'O estudo em números')}"><dl class="wrap">
  ${values.map(([value, label], i) => `<div><dt><svg aria-hidden="true" viewBox="0 0 44 44" fill="none" stroke="currentColor" stroke-width="1.55" stroke-linejoin="round" stroke-linecap="round">${illustrations[i]}</svg>${label}</dt><dd>${value}</dd></div>`).join('')}
  </dl></aside>`
}
const coverTitles: Record<number, [string, string]> = {
  15: ['同一份公報，九筆分期為何相差一千元？', 'Nove parcelas, mil patacas de diferença'],
  8: ['同樣時薪 32 元，為何只有一人達標？', 'A mesma média de 32 patacas, dois resultados diferentes'],
  1: ['提名人數增加，為何所佔比例反而下降？', 'Mais apoios, uma percentagem menor?'],
}
export function storyCard(l: Locale, s: Study, i: number) {
  return `<a class="feature feature-${s.id}" href="${findUrl(s, l)}">
    <div class="feature-art"><img src="/assets/${pictures[s.id]}.avif" loading="lazy" width="630" height="420" alt="">
    <span class="figure-no">${indexNo(i + 1)}</span></div>
    <div class="feature-text"><span class="category">${categoryLabel(s, l)}</span>
    <h3>${esc(coverTitles[s.id][l])}</h3>
    <span class="text-link">${translate(l)('閱讀專題', 'Ler o estudo')}${icon('arrow', 18)}</span></div>
  </a>`
}
export function storyLink(l: Locale, s: Study, summary = false) {
  return `<a href="${findUrl(s, l)}" class="story-row" data-category="${s.category}" data-index="${s.id}" ${summary ? `data-key="${esc([s.id, s.id === 15 ? '1,000 一千元 mil patacas' : '', ...s.title, ...s.summary, ...s.body.flat(), ...s.sources.flatMap((x) => x.label)].join(' '))}"` : ''}>
  <span class="number">${indexNo(s.id)}</span><span class="category">${categoryLabel(s, l)}</span>
  <div><h3>${esc(s.title[l])}</h3>${summary ? `<p>${esc(s.summary[l])}</p>` : ''}</div>${icon('out', 21)}</a>`
}
export function home(l: Locale, db: Snapshot): Page {
  const t = translate(l)
  const total = db.studies.length
  const lead = t(
    '同一份公報，中文和葡文的金額竟相差一千元。從一個數字、一條引文出發，看看澳門法例裏的意外發現。',
    'No mesmo Boletim Oficial, as duas línguas diferem em mil patacas. Seguimos os números e as remissões para descobrir como se lê a lei em Macau.',
  )
  return {
    route: '',
    title: t('我們用數學，重新讀澳門法律。', 'Uma leitura matemática das leis de Macau'),
    description: lead,
    body: `
  <section class="wrap hero">
    <div class="hero-copy">
      <div class="kicker">${t('法律 × 數學', 'Direito × Matemática')}<span></span>${t('澳門研究計劃', 'Macau')}</div>
      <h1>${t('我們用<em>數學</em>，<br>重新讀澳門法律。', 'As leis de Macau<br> pela lente da<br> <em>matemática</em>.')}</h1>
      <p>${lead}</p>
      <div class="cta"><a class="button" href="#featured">${t('探索研究發現', 'Ver descobertas')}${icon('down', 19)}</a>
      <a class="link" href="${path(l, 'methodology/')}">${t('了解研究方法', 'Ver método')}${icon('arrow', 17)}</a></div>
    </div>
    <div class="panorama"><img width="1224" height="816" src="/assets/macau.avif" alt="${t('大三巴牌坊、澳門旅遊塔與海上的帆船', 'Ruínas de São Paulo, Torre de Macau e um junco na baía')}" fetchpriority="high"></div>
  </section>
  ${figures(l)}
  <section class="wrap selections" id="featured">
    <div class="section-head"><h2>${t('精選發現', 'Em destaque')}</h2><span class="rule"></span>
    <a class="link" href="${path(l, 'findings/')}">${t('全部 ' + total + ' 個發現', 'Ver as ' + total + ' descobertas')}${icon('arrow')}</a></div>
    <div class="featured">${featured.map((id, i) => storyCard(l, db.studies[id - 1], i)).join('')}</div>
  </section>
  <section class="wrap other-stories">
    <div class="section-head"><h2>${t('再讀幾篇', 'Outras leituras')}</h2><span class="rule"></span></div>
    ${[14, 19, 28, 30].map((id) => storyLink(l, db.studies[id - 1])).join('')}
    <div class="see-all"><a class="button outline" href="${path(l, 'findings/')}">${t('瀏覽全部研究發現', 'Todas as descobertas')}${icon('arrow')}</a></div>
  </section>
  <section class="closing"><div class="wrap"><div><div class="kicker">${t('從原文出發', 'Partir do texto')}</div>
  <h2>${t('逐條讀《澳門基本法》', 'Leia a Lei Básica de Macau')}</h2>
  <p>${t('從序言到附件，並排閱讀中文和葡文，核對每一條的用字。', 'Compare o texto chinês e o português, artigo a artigo, desde o preâmbulo até aos anexos.')}</p>
  <a class="link" href="${path(l, 'basic-law/')}">${t('開始中葡對讀', 'Abrir textos paralelos')}${icon('arrow')}</a></div>
  <div class="closing-mark" aria-hidden="true">§</div></div></section>`,
  }
}
export function findings(l: Locale, db: Snapshot): Page {
  const t = translate(l)
  const description = t(
    '從金額、日期到條文編號，逐一追查澳門法例裏的 31 個疑問。',
    'Trinta e uma descobertas sobre montantes, datas e remissões nos diplomas de Macau.',
  )
  const title = t('研究發現', 'Descobertas')
  return {
    route: 'findings/',
    title,
    description,
    body: `
  <div class="wrap listing">
    <div class="page-intro"><div class="kicker">${t('澳門法例研究', 'Direito de Macau')}</div>
    <h1>${title}<sup>${db.studies.length}</sup></h1><p>${description}</p></div>
    <form class="tools needs-js" role="search" id="search">
    <label class="searchbox">${icon('search', 22)}<input name="q" type="search" placeholder="${t('搜尋標題、法例編號或關鍵字', 'Pesquisar por título, número ou palavra')}" aria-label="${t('搜尋研究發現', 'Pesquisar descobertas')}" maxlength="150"></label>
    <div class="chips" role="group" aria-label="${t('研究分類', 'Categorias')}">
    ${[['all', t('全部', 'Todas')], ...Object.entries(groups).map(([k, v]) => [k, v[l]])].map(([k, v]) => `<button type="button" data-filter="${k}" aria-pressed="${k === 'all'}">${v}</button>`).join('')}
    </div></form>
    <div class="results-bar"><span role="status" id="count">${t('共 31 篇', '31 estudos')}</span><a class="link" href="${path(l, 'sources/')}">${t('查閱相關文書', 'Ler os diplomas')}${icon('arrow', 17)}</a></div>
    <section id="studies" aria-label="${title}">${db.studies.map((s) => storyLink(l, s, true)).join('')}</section>
    <section id="empty" hidden class="zero"><h2>${t('沒有符合的發現', 'Sem resultados')}</h2><p>${t('試試較短的關鍵字，或取消分類篩選。', 'Experimente uma palavra mais curta ou retire o filtro.')}</p><button class="button" type="button" data-clear>${t('顯示全部研究', 'Ver todos os estudos')}</button></section>
  </div>`,
  }
}
export function methods(l: Locale, db: Snapshot): Page {
  const t = translate(l)
  const title = t('研究方法', 'Método de investigação')
  const description = t(
    '一份公報，怎樣由原始檔案變成可以核對的數學命題？',
    'Como passamos dos ficheiros do Boletim Oficial a proposições verificáveis?',
  )
  const details = [
    [
      t('保留原件', 'Preservar os originais'),
      t(
        `中文和葡文目錄各有 ${num(release.lists.cn)} 行。先用官方編號、共同的 PDF 或刊登位置配對，整理出 ${num(stats.catalogue_records)} 筆目錄紀錄。最早和最晚的刊登日期是 1872/04/15 和 ${db.lastDay}，中間有年份未收錄。`,
        `Os catálogos têm ${num(release.lists.pt, l)} linhas por língua. Cruzámos identificadores oficiais, PDF comuns e referências de publicação. Obtivemos ${num(stats.catalogue_records, l)} registos, de 15/04/1872 a ${db.lastDay.split('/').reverse().join('/')}. Há anos sem cobertura.`,
      ),
      t(
        `用 Lean 還原已保存的 ${num(release.roundtrip.files)} 份檔案，逐位元組核對。數字包括目錄頁及資料卡。還原成功表示檔案內容一致，不能證明已取得所有公報。`,
        `O Lean reconstituiu ${num(release.roundtrip.files, l)} ficheiros guardados, incluindo páginas do catálogo e fichas. Comparámos cada byte. A igualdade confirma a conservação desses ficheiros, sem garantir uma colecção completa.`,
      ),
    ],
    [
      t('對讀兩種語文', 'Comparar as línguas'),
      t(
        `在 ${num(stats.bilingual_text - 1)} 筆公報紀錄中，中文及葡文網頁都有可讀正文。另有 2,069 筆只取得目錄資料。《基本法》另計。本站只附研究用的選讀及原刊連結。`,
        `Em ${num(stats.bilingual_text - 1, l)} registos conseguimos ler o texto em linha nas duas línguas. Em 2 069 só temos dados de catálogo. Contamos a Lei Básica à parte. O portal inclui uma selecção de textos e ligações às publicações.`,
      ),
      t(
        `程式檢查了 ${num(stats.nodes)} 個結構項目，再比對條號、引文、日期和金額。遇到缺號、重號或兩邊不一致，便回看公報原刊。排版、版本和網頁連結都可能造成差異。`,
        `O programa verificou ${num(stats.nodes, l)} elementos estruturais e comparou artigos, remissões, datas e valores. Voltámos à edição impressa para distinguir diferenças de composição, versão ou ligação.`,
      ),
    ],
    [
      t('把條件寫成規則', 'Escrever as condições'),
      t(
        `《基本法》145 條正文各選至少一項法律效果，共 ${stats.rules} 項規則。以提名為例，先列出委員人數和最低人數，再問提名所佔比例有沒有改變。`,
        `Seleccionámos pelo menos um efeito jurídico em cada um dos 145 artigos da Lei Básica. As ${stats.rules} regras explicitam os pressupostos. Por exemplo, comparamos a proporção mínima de proponentes a partir do total de membros e do número de apoios.`,
      ),
      t(
        `Lean ${release.lean} 是核對數學證明的工具。它能檢查結論是否由寫下的前提推出。前提能否完整反映法例、個案適用哪個版本，仍需要人的判斷。`,
        `O Lean ${release.lean} verifica se uma conclusão decorre das premissas escritas. Determinar se as premissas representam a lei e qual a versão aplicável a um caso exige apreciação humana.`,
      ),
    ],
  ]
  return {
    route: 'methodology/',
    title,
    description,
    body: `<article class="wrap prose methods"><div class="page-intro"><div class="kicker">Macau Law in Lean</div><h1>${title}</h1><p>${description}</p></div>
    ${details.map(([h, a, b], i) => `<section><h2><span class="number">${indexNo(i + 1)}</span>${h}</h2><p>${a}</p><p>${b}</p></section>`).join('')}
    <aside class="note"><h3>${t('怎樣讀這些結果？', 'Como ler os resultados?')}</h3>
    <p>${t('本網站是獨立研究。31 篇個案包括原文觀察、網站連結問題和帶有假設的數學推論。公報網頁可能已整合修訂，歷史案例請參照該期原刊。', 'Este projecto é independente. Os 31 estudos distinguem observações sobre textos e ligações de deduções matemáticas condicionais. O texto em linha pode incorporar alterações posteriores. Para questões históricas, consulte a edição original.')}</p></aside>
    <section><h2>${t('親自核對', 'Verifique as fontes')}</h2>
    <div class="resource-links"><a href="${path(l, 'sources/')}">${t('相關文書', 'Diplomas citados')}${icon('arrow')}</a>
    ${external(git + '/blob/main/REPORT.md', t('完整研究報告', 'Relatório completo'))}
    ${external(git + '/tree/main/MacauLaw', t('Lean 證明原始碼', 'Demonstrações em Lean'))}
    <a href="/data/release.json" download>${t('核查紀錄 · JSON', 'Resultados · JSON')}${icon('down')}</a>
    ${external(git + '/blob/main/docs/REPRODUCE.md', t('重現核查步驟', 'Reproduzir a análise'))}
    ${external('https://github.com/reowszer/hong-kong-law-lean', t('方法參考 · 香港法例研究', 'Referência metodológica · Hong Kong Law in Lean'))}</div></section>
    <a class="button" href="${path(l, 'findings/')}">${t('探索研究發現', 'Ver descobertas')}${icon('arrow')}</a></article>`,
  }
}
