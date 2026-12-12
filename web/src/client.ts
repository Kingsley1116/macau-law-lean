import {
  displayRate,
  nomination,
  normalise,
  num,
  samples,
  translate,
  wages,
  type Calculator,
  type Locale,
} from './shared.ts'
import { mountReader } from './passages.ts'

declare const Model: Calculator
const l: Locale = document.documentElement.lang === 'pt' ? 1 : 0
const t = translate(l)
document.documentElement.classList.add('js')
const $ = <T extends HTMLElement = HTMLElement>(selector: string) => document.querySelector<T>(selector)!
const all = <T extends HTMLElement = HTMLElement>(selector: string) =>
  Array.from(document.querySelectorAll<T>(selector))
const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches
const switcher = $<HTMLAnchorElement>('[data-language]')
function keepLocation() {
  const next = new URL(switcher.href)
  next.search = location.search
  next.hash = location.hash
  switcher.href = next.href
}
keepLocation()
window.addEventListener('hashchange', keepLocation)

const toggle = $('button.hamburger')
function setMenu(open: boolean) {
  toggle.setAttribute('aria-expanded', String(open))
  $('.mast').classList.toggle('open', open)
}
toggle.onclick = (event) => {
  const open = toggle.getAttribute('aria-expanded') !== 'true'
  setMenu(open)
  if (open && !event.detail) $('#navigation a').focus()
}
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') {
    setMenu(false)
    toggle.focus()
  }
})
document.addEventListener('click', (e) => {
  if (!(e.target as Element).closest('.mast')) setMenu(false)
})
document.addEventListener('focusin', (e) => {
  if (!(e.target as Element).closest('.mast')) setMenu(false)
})

for (const el of all('[data-share],[data-copy]')) {
  if (el.hasAttribute('data-share') && typeof navigator.share !== 'function') {
    el.hidden = true
    continue
  }
  el.onclick = async () => {
    const feedback = el.closest('.action-line')!.querySelector<HTMLElement>('.feedback')!
    const url = location.href
    if (el.hasAttribute('data-share') && navigator.share) {
      try {
        await navigator.share({ url, title: document.title })
        return
      } catch (e) {
        if (e instanceof DOMException && e.name === 'AbortError') return
      }
    }
    try {
      await navigator.clipboard.writeText(url)
      feedback.textContent = t('已複製連結', 'Ligação copiada')
      window.setTimeout(() => (feedback.textContent = ''), 3200)
    } catch {
      window.prompt(t('複製以下連結', 'Copie esta ligação'), url)
    }
  }
}
function searchable(form: HTMLFormElement) {
  const field = form.querySelector<HTMLInputElement>('input')!
  const studies = form.id === 'search'
  const filterButtons = all<HTMLButtonElement>('[data-filter]')
  const rows = all(studies ? '#studies .story-row' : '[data-entry]').map((el) => ({
    el,
    text: normalise((el.dataset.key || '') + ' ' + el.textContent),
    group: el.dataset.category,
  }))
  const url = new URL(location.href)
  field.value = (url.searchParams.get('q') || '').slice(0, field.maxLength)
  let group =
    filterButtons.find((b) => b.dataset.filter === url.searchParams.get('category'))?.dataset.filter ||
    'all'
  const update = () => {
    const q = normalise(field.value.trim())
    let count = 0
    for (const row of rows) {
      row.el.hidden = !(group === 'all' || group === row.group) || !row.text.includes(q)
      if (!row.el.hidden) count++
    }
    for (const sect of all('[data-group]')) sect.hidden = !sect.querySelector('[data-entry]:not([hidden])')
    for (const btn of filterButtons) btn.setAttribute('aria-pressed', String(btn.dataset.filter === group))
    $('#count').textContent = studies
      ? t('共 ' + count + ' 篇', count === 1 ? '1 estudo' : count + ' estudos')
      : t('共 ' + count + ' 項', count === 1 ? '1 resultado' : count + ' resultados')
    $('#empty').hidden = !!count
    url.hash = location.hash
    if (field.value.trim()) url.searchParams.set('q', field.value.trim())
    else url.searchParams.delete('q')
    if (group !== 'all') url.searchParams.set('category', group)
    else url.searchParams.delete('category')
    if (location.href !== url.href) history.replaceState(null, '', url)
    keepLocation()
  }
  field.addEventListener('input', update)
  form.onsubmit = (e) => {
    e.preventDefault()
    update()
    field.blur()
  }
  for (const btn of filterButtons)
    btn.onclick = () => {
      group = btn.dataset.filter!
      update()
    }
  $('[data-clear]').onclick = () => {
    field.value = ''
    group = 'all'
    update()
    field.focus()
  }
  update()
}
const form = $<HTMLFormElement>('#search,#directory')
if (form) searchable(form)
const jump = $<HTMLSelectElement>('#basic-jump')
if (jump) jump.onchange = () => location.assign(jump.value)
for (const tab of all('[data-view]')) {
  tab.onclick = () => {
    $('.parallel').dataset.mode = tab.dataset.view
    for (const b of all('[data-view]')) b.setAttribute('aria-pressed', String(b === tab))
  }
}
if ($('#source')?.dataset.file) void mountReader($('#source'), l, keepLocation)
function compare() {
  const rows = all('#payments tbody tr'),
    button = $<HTMLButtonElement>('#compare')
  const message = $('#comparison')
  const grid = $('#payments')
  button.onclick = async () => {
    button.disabled = true
    grid.classList.add('comparing')
    grid.classList.remove('compared')
    let diff = 0,
      changed = 0
    message.textContent = t('正在逐筆比較…', 'A comparar…')
    for (const [i, row] of rows.entries()) {
      row.classList.add('inspecting')
      const amount = Number(row.dataset.pt) - Number(row.dataset.cn)
      if (amount) changed = i + 1
      diff += amount
      if (!reduced()) await new Promise((resolve) => setTimeout(resolve, 160))
      row.classList.remove('inspecting')
    }
    grid.classList.remove('comparing')
    grid.classList.add('compared')
    message.textContent = t(
      '第 ' + changed + ' 筆，葡文比中文多 ' + num(diff / 100, l) + ' 澳門元。',
      'Na parcela ' + changed + ', o valor em português é superior em ' + num(diff / 100, l) + ' patacas.',
    )
    button.disabled = false
  }
}
if ($('#compare')) compare()
function trial() {
  const inputs = all<HTMLInputElement>('#wages input')
  $<HTMLFieldSetElement>('.pay-inputs').disabled = false
  const buttons = all('[data-sample]')
  const verdict = $('#verdict')
  function evaluate() {
    const values = inputs.map((x) => x.valueAsNumber)
    const result = wages(Model, values)
    for (const [i, b] of buttons.entries()) {
      b.setAttribute('aria-pressed', String(samples[i].every((v, j) => v === values[j])))
    }
    $('#averages').hidden = !result
    if (!result) {
      verdict.textContent = t(
        '請填整數。報酬由 0 至 999,999 元，工時由 1 至 744 小時，6 月最多 720 小時。',
        'Introduza valores inteiros. De 0 a 999 999 patacas e de 1 a 744 horas, até 720 em Junho.',
      )
      return
    }
    const { weighted, simple, rate, pay, hours, equal } = result
    const meets = pay >= hours * rate
    $('#weighted').textContent = displayRate(weighted, meets, rate, l)
    $('#simple').textContent = displayRate(simple, equal, rate, l)
    $('#formula').textContent = num(pay, l) + ' ÷ ' + num(hours, l)
    const monthly = result.result === 'month'
    $('#weighted').classList.toggle('red', !monthly && !meets)
    $('#simple').classList.toggle('red', !monthly && !equal)
    verdict.textContent =
      result.result === 'month'
        ? t(
            '7 月本身已達門檻，毋須再用三個月的平均數判斷。',
            'Em Julho, o mínimo já foi atingido. Não é necessário recorrer à média dos três meses.',
          )
        : (result.result === 'three'
            ? t(
                '合計三個月後，平均時薪達到 35 元的門檻。',
                'A média ponderada dos três meses atinge o mínimo de 35 patacas.',
              )
            : t(
                '合計三個月後，平均時薪未達 35 元的門檻。',
                'A média ponderada dos três meses fica abaixo das 35 patacas.',
              )) +
          (meets !== equal
            ? t('直接平均三個月的時薪，結果剛好相反。', ' A média simples daria o resultado contrário.')
            : '')
  }
  for (const input of inputs) input.oninput = evaluate
  for (const [i, button] of buttons.entries())
    button.onclick = () => {
      inputs.forEach((el, k) => (el.value = String(samples[i][k])))
      evaluate()
    }
  evaluate()
}
if ($('#wages')) trial()
const range = $<HTMLInputElement>('#groups')
if (range)
  range.oninput = () => {
    const n = range.valueAsNumber
    $('.range-label output').textContent = String(n)
    for (const row of all('[data-version]')) {
      const { minimum, remainder } = nomination(Number(row.dataset.version), n)
      row.classList.toggle('short', remainder < 0)
      row.querySelectorAll('rect').forEach((el, i) => el.classList.toggle('off', i >= n))
      row.querySelector('p')!.textContent =
        n +
        ' × ' +
        minimum +
        ' = ' +
        n * minimum +
        ' · ' +
        (remainder < 0
          ? t('尚欠 ' + -remainder + ' 人', 'Faltam ' + -remainder + ' membros')
          : t('餘下 ' + remainder + ' 人', 'Sobram ' + remainder + ' membros'))
    }
  }
