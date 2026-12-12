import { calc, git, type Snapshot } from './data.ts'
import {
  type Locale,
  type Study,
  type Payment,
  categoryLabel,
  docUrl,
  esc,
  fieldLimits,
  indexNo,
  money,
  nomination,
  num,
  path,
  pictures,
  samples,
  translate,
  versions,
  wages,
} from '../src/shared.ts'
import { crumb, external, icon, share, type Page } from './ui.ts'
import { storyLink } from './front.ts'

function paymentDemo(l: Locale, rows: Payment[]) {
  const t = translate(l)
  const [, declared, , actualCn, actualPt] = calc.instalments(rows)!
  const figures = rows.slice(1)
  const value = (n: number) => money(n, l)
  return `<section class="demo" id="payments">
    <span class="kicker">${t('算一算', 'Faça as contas')}</span>
    <h2>${t('差額藏在哪一筆？', 'Onde está a diferença?')}</h2>
    <p>${t('三家供應商，每家三筆。表內按公報次序排列，單位為澳門元。', 'Três fornecedores, três parcelas por fornecedor, pela ordem do Boletim. Valores em patacas.')}</p>
    <div class="amounts">
      <table><thead><tr><th scope="col">${t('供應商', 'Empresa')}</th><th scope="col">${t('年份', 'Ano')}</th><th scope="col">${t('中文', 'Chinês')}</th><th scope="col">${t('葡文', 'Português')}</th></tr></thead>
      <tbody>${figures.map(([year, , cn, , pt], i) => `<tr data-cn="${cn}" data-pt="${pt}" class="${cn !== pt ? 'different' : ''}"><th scope="row">${String.fromCharCode(65 + Math.floor(i / 3))}</th><td>${year}</td><td>${value(cn)}</td><td>${value(pt)}</td></tr>`).join('')}</tbody>
      <tfoot><tr><th colspan="2" scope="row">${t('合計', 'Soma')}</th><td>${value(actualCn)}</td><td>${value(actualPt)}</td></tr></tfoot>
      </table></div>
    <div class="compare-bar"><div><small>${t('公報列明總額', 'Total no Boletim')}</small><b>${value(declared)}</b></div>
    <div><small>${t('兩欄相加後的差額', 'Diferença entre somas')}</small><b class="red">${value(actualPt - actualCn)}</b></div></div>
    <div class="demo-footer needs-js"><button class="button" type="button" id="compare">${icon('search', 17)}${t('逐筆核對', 'Comparar parcelas')}</button>
    <output id="comparison" aria-live="polite"></output></div>
  </section>`
}
function wageDemo(l: Locale) {
  const t = translate(l)
  const a = wages(calc, samples[0])!
  const cell = (i: number, month: string, field: string) =>
    `<td><input type="number" id="v${i}" aria-label="${month + ' · ' + field}" inputmode="numeric" min="${i % 2}" max="${fieldLimits[i]}" step="1" required value="${samples[0][i]}"></td>`
  const labels = [t('基本報酬（澳門元）', 'Remuneração (MOP)'), t('實際工時', 'Horas')]
  return `<section class="demo" id="wages">
    <span class="kicker">${t('換個算法', 'Dois cálculos')}</span>
    <h2>${t('三個月的平均，怎樣算？', 'Como calcular a média de três meses?')}</h2>
    <p>${t('2026 年 7 月，假設僱員只按實際生產結果計酬。先檢查當月有否達到每小時 35 澳門元，再按需要合計三個月。', 'Julho de 2026. Para quem é remunerado apenas pelo resultado da produção, verifica-se primeiro se a média do mês atinge 35 patacas por hora. Se ficar abaixo, consideram-se os três meses.')}</p>
    <div class="segmented needs-js"><button type="button" data-sample="0" aria-pressed="true">${t('例子甲', 'Exemplo A')}</button><button type="button" data-sample="1" aria-pressed="false">${t('例子乙', 'Exemplo B')}</button></div>
    <fieldset class="pay-inputs" disabled><legend class="sr">${t('三個月的報酬和工時', 'Remuneração e horas em três meses')}</legend>
    <table><thead><tr><th scope="col">2026</th><th scope="col">${labels[0]}</th><th scope="col">${labels[1]}</th></tr></thead>
    <tbody>${[t('5 月', 'Maio'), t('6 月', 'Junho'), t('7 月', 'Julho')].map((month, i) => `<tr><th scope="row">${month}</th>${cell(i * 2, month, labels[0])}${cell(i * 2 + 1, month, labels[1])}</tr>`).join('')}</tbody></table></fieldset>
    <div class="wage-feedback" role="status">
      <div class="compare-bar" id="averages">
        <div><small>${t('按工時加權', 'Por horas trabalhadas')}</small><b id="weighted">${money(a.weighted * 100, l)}</b><span id="formula">${num(a.pay, l)} ÷ ${a.hours}</span></div>
        <div><small>${t('三個時薪直接平均', 'Média simples')}</small><b id="simple">${money(a.simple * 100, l)}</b><span>${t('只供比較', 'Só para comparação')}</span></div>
      </div>
      <p id="verdict">${t('合計三個月後達到門檻。', 'O cálculo dos três meses atinge o mínimo.')}</p>
    </div>
    <small>${t('請輸入整數。試算以未經四捨五入的數值比較門檻。所有計算都在你的裝置上完成，輸入的數字不會上傳。', 'Introduza números inteiros. Compara-se o valor antes do arredondamento. Os cálculos ficam no dispositivo e os valores não são enviados para o servidor.')}</small>
  </section>`
}
function nominationDemo(l: Locale) {
  const t = translate(l)
  return `<section class="demo" id="nominations">
    <span class="kicker">${t('試分提名人數', 'Distribua os apoios')}</span>
    <h2>${t('能夠湊夠七組提名嗎？', 'Há apoios para sete candidatos?')}</h2>
    <p>${t('假設每名委員只提名一人，每組都剛好達到最低人數。調整組數，看看還有多少名委員。', 'Admitamos que cada membro só propõe uma pessoa e cada candidatura tem o mínimo de apoios. Mude o número de grupos e veja quantos membros sobram.')}</p>
    <label class="range-label needs-js" for="groups">${t('提名組數', 'Grupos')}<output for="groups">6</output></label>
    <input class="needs-js" id="groups" type="range" min="1" max="7" step="1" value="6">
    <div class="committees" role="status">${versions
      .map((_, i) => {
        const v = nomination(i, 6)
        return `<div data-version="${i}"><div class="c-top"><h3>${i ? t('2012 年修正案', 'Alteração de 2012') : t('附件一原文', 'Texto inicial do Anexo I')}</h3>
      <span>${v.minimum} / ${v.members} · ${i ? t('16.50%', '16,50%') : t('16.67%', '16,67%')}</span></div>
      <svg viewBox="0 0 400 24" preserveAspectRatio="none" class="segments" aria-hidden="true">${Array.from({ length: 7 }, (_, k) => `<rect x="${v.share * k * 400}" width="${v.share * 400 - 1}" height="24" class="${k === 6 ? 'off' : ''}"/>`).join('')}</svg>
      <p>6 × ${v.minimum} = ${v.minimum * 6} · ${t('餘下 ' + v.remainder + ' 人', 'Sobram ' + v.remainder + ' membros')}</p></div>`
      })
      .join('')}</div>
  </section>`
}
export function story(l: Locale, s: Study, db: Snapshot): Page {
  const t = translate(l)
  const pic = pictures[s.id]
  const demo =
    s.id === 15
      ? paymentDemo(l, db.payments)
      : s.id === 8
        ? wageDemo(l)
        : s.id === 1
          ? nominationDemo(l)
          : ''
  const next = db.studies[s.id % db.studies.length]
  const ch = s.id === 15 ? '2014' : s.id === 8 ? '2026' : '2012'
  return {
    route: 'findings/' + s.slug + '/',
    title: s.title[l],
    description: s.summary[l],
    image: s.slug,
    article: true,
    model: s.id === 8,
    body: `
  <div class="wrap inner-head">${crumb(l, 'findings/', t('全部研究發現', 'Todas as descobertas'))}${share(l)}</div>
  <article class="wrap story">
    <header class="story-head ${pic ? 'art-head' : 'text-head'}"><div>
      <div class="kicker">${categoryLabel(s, l)}<span></span>${pic ? t('互動專題', 'Estudo interactivo') : t('研究發現', 'Estudo') + ' ' + indexNo(s.id)}</div>
      <h1>${esc(s.title[l])}</h1><p class="standfirst">${esc(s.summary[l])}</p>
      ${pic ? `<a class="jump link" href="#experiment">${t('試一試', 'Experimentar')}${icon('down', 16)}</a>` : ''}
    </div>${pic ? `<figure><img width="630" height="420" src="/assets/${pic}.avif" alt=""><figcaption>${t('研究案例', 'Estudo')} ${indexNo(s.id)}　/　${ch}</figcaption></figure>` : ''}</header>
    <div class="story-grid">
      <div class="prose narrative">
        <h2 id="detail">${t('發現了甚麼？', 'O que encontrámos?')}</h2>
        <p>${esc(s.body[0][l])}</p>
        ${demo ? `<div id="experiment">${demo}</div>` : ''}
        <h2 id="evidence">${t('怎樣核對？', 'Como verificámos?')}</h2>
        ${s.body
          .slice(1)
          .map((a) => `<p>${esc(a[l])}</p>`)
          .join('')}
        <aside class="note"><h3>${t('解讀時要留意', 'Ao interpretar estes dados')}</h3><p>${esc(s.limit[l])}</p></aside>
        <section id="sources"><h2>${t('核對原文', 'Consultar as fontes')}</h2>
        <ol class="citations">${s.sources
          .map((x, i) => {
            const href = docUrl(x, l)
            const link =
              x.doc === 'BL'
                ? t('基本法對讀', 'Lei Básica')
                : db.docs.get(x.doc || '')?.text.some(Boolean)
                  ? t('查看正文', 'Ver texto')
                  : t('文書資料', 'Ver registo')
            return `<li><span>${indexNo(i + 1)}</span><div>${x.url ? external(x.url, x.label[l]) : esc(x.label[l])}
          ${href ? `<a class="read-link" href="${esc(href)}">${link}${icon('arrow', 15)}</a>` : ''}</div></li>`
          })
          .join('')}</ol></section>
        ${
          s.lean.length
            ? `<section id="proof"><h2>${t('Lean 如何核查？', 'Verificação em Lean')}</h2>
        <p>${t('展開查看這項研究使用的形式化模型。證明的結論取決於程式中明列的前提。', 'Abra o modelo usado neste estudo. As conclusões das demonstrações dependem das premissas nele especificadas.')}</p>
        ${s.lean
          .map(
            (
              name,
            ) => `<details class="code"><summary>${icon('paper')}${name}${icon('chevron', 16)}</summary>
          <pre tabindex="0"><code>${esc(db.proofs.get(name))}</code></pre><div>${external(git + '/blob/main/MacauLaw/' + name, t('在 GitHub 查看', 'Ver no GitHub'))}</div></details>`,
          )
          .join('')}</section>`
            : ''
        }
        <div class="end-actions">${share(l)}<a class="link" href="${path(l, 'methodology/')}">${t('研究方法', 'Método')}${icon('arrow', 17)}</a></div>
      </div>
      <aside class="toc"><nav aria-label="${t('本篇目錄', 'Índice do estudo')}"><h3>${t('本篇內容', 'Neste estudo')}</h3>
      <a href="#detail">${t('發現了甚麼？', 'O que encontrámos?')}</a>${demo ? `<a href="#experiment">${t('互動試算', 'Experimentar')}</a>` : ''}
      <a href="#evidence">${t('怎樣核對？', 'Como verificámos?')}</a><a href="#sources">${t('核對原文', 'Fontes')} <span>${s.sources.length}</span></a>
      ${s.lean.length ? `<a href="#proof">${t('Lean 證明', 'Provas em Lean')}</a>` : ''}</nav></aside>
    </div>
  </article><section class="wrap more"><div class="section-head"><h2>${t('繼續閱讀', 'Continue a ler')}</h2><span class="rule"></span>
  <a class="link" href="${path(l, 'findings/')}">${t('全部發現', 'Ver todos')}${icon('arrow', 17)}</a></div>
  ${storyLink(l, next)}${storyLink(l, db.studies.find((x) => x.id !== next.id && x.id !== s.id && x.category === s.category) || db.studies[(s.id + 1) % 31])}</section>`,
  }
}
