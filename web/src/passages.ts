import { translate, type Locale, type Targets, type Texts, type Position } from './shared.ts'

export async function mountReader(root: HTMLElement, l: Locale, keep: () => void) {
  const t = translate(l)
  const status = root.querySelector<HTMLElement>('.source-status')!
  status.textContent = t('正在開啟原文…', 'A abrir o texto…')
  try {
    const response = await fetch(root.dataset.file!)
    if (!response.ok) throw new Error('unavailable')
    const { text, targets }: { text: Texts; targets: Targets } = await response.json()
    const perPage = 60
    const positions: Position = [1, 1]
    const params = new URLSearchParams(location.search)
    const key = [...params].filter(([k]) => ['article', 'item', 'passage', 'lang', 'pos'].includes(k))
    const query = new URLSearchParams(key).toString()
    const starts = Object.hasOwn(targets, query) ? targets[query] : [0, 0]
    const panes = root.querySelectorAll<HTMLElement>('[data-side]')
    let first: HTMLElement | null = null
    for (const pane of Array.from(panes)) {
      const i = pane.dataset.side === 'cn' ? 0 : 1
      const data = text[i]
      if (!data) continue
      const v = translate(i)
      const area = pane.querySelector<HTMLElement>('.scroller')!
      const prev = pane.querySelector<HTMLButtonElement>('[data-prev]')!
      const next = pane.querySelector<HTMLButtonElement>('[data-next]')!
      const select = pane.querySelector<HTMLSelectElement>('select')!
      const progress = pane.querySelector<HTMLElement>('.position')!
      const headings = new Set(data.headings.map(([n]) => n))
      if (data.headings.length) {
        select.hidden = false
        select.add(new Option(v('按條號跳轉', 'Ir para artigo'), ''))
        for (const [n, id] of data.headings)
          select.add(new Option(v('第 ' + id + ' 條', 'Artigo ' + id + '.º'), String(n)))
      }
      function show(n: number, focus: boolean, save = false) {
        if (!data) return
        const start = n > 0 && n <= data.lines.length && Number.isInteger(n) ? n : 1
        const end = Math.min(data.lines.length, start + perPage - 1)
        positions[i] = start
        const contents = document.createDocumentFragment()
        data.lines.slice(start - 1, end).forEach((line, index) => {
          const j = start + index
          const p = document.createElement('p')
          p.textContent = line
          p.dataset.position = String(j)
          p.classList.toggle('is-heading', headings.has(j))
          p.classList.toggle('highlight', focus && !index)
          contents.append(p)
        })
        area.replaceChildren(contents)
        area.scrollTop = 0
        prev.disabled = start <= 1
        next.disabled = end === data.lines.length
        progress.textContent = start + '–' + end + ' / ' + data.lines.length
        select.value = headings.has(start) ? String(start) : ''
        if (save) {
          const url = new URL(location.href)
          url.search = ''
          for (const [a, p] of positions.entries())
            if (p !== 1) url.searchParams.set(a ? 'pt' : 'cn', String(p))
          history.replaceState(null, '', url)
          keep()
        }
      }
      select.onchange = () => show(Number(select.value) || 1, !!select.value, true)
      prev.onclick = () => show(Math.max(1, positions[i] - perPage), false, true)
      next.onclick = () => show(positions[i] + perPage, false, true)
      const start = starts[i] || Number(params.get(i ? 'pt' : 'cn'))
      show(start, start > 0)
      if (start && !first) first = pane
    }
    status.textContent = ''
    if (first && !location.hash && window.scrollY < 10) {
      const dest =
        first !== panes[0] && matchMedia('(max-width:760px)').matches
          ? first
          : root.querySelector('.reader-tools')
      dest?.scrollIntoView({ block: 'start', behavior: 'instant' })
    }
  } catch {
    status.textContent = t(
      '全文暫時未能載入，請重試或開啟公報原文。',
      'Não foi possível abrir o texto completo. Tente novamente ou consulte o Boletim Oficial.',
    )
    const retry = document.createElement('button')
    retry.textContent = t('重試', 'Tentar novamente')
    retry.className = 'link'
    retry.onclick = () => {
      void mountReader(root, l, keep)
    }
    status.append(retry)
  }
}
