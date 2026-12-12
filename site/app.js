"use strict";
const $ = (s) => document.querySelector(s);
const main = $("main"),
  textOnly = document.documentElement.hasAttribute("data-text-only"),
  info = window.RELEASE,
  stats = info.stats;
const escapeHTML = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const e = escapeHTML,
  fmt = (n) => n.toLocaleString("en-US");
let pt = false,
  catalogue = [],
  byID = new Map(),
  revision = 0;
const t = (cn, por) => (pt ? por : cn);
const page = (title, body, back = "home") =>
  `<div class="frame section stack"><a class="crumb" href="#${back}">← ${back === "research" ? t("研究發現", "Estudos") : t("法例目錄", "Catálogo")}</a><h1>${title}</h1>${body}</div>`;
const displayIssue = (text) =>
  text.replace(
    /^((?:《公報》第\d+期|B\.O\. n\.º: \d+))((?:18|19|20)\d{2}\/\d{2}\/\d{2})$/,
    "$1, $2",
  );
const anchor = (url, txt) =>
  /^https:\/\/(?:www\.|images\.|search\.)?bo\.dsaj\.gov\.mo\//i.test(url)
    ? `<a href="${e(url)}" target="_blank" rel="noopener noreferrer">${txt} ↗</a>`
    : "";
const opt = (k, v, sel) =>
  `<option value="${e(k)}"${String(k) === String(sel) ? " selected" : ""}>${e(v)}</option>`;
const mode = (k) =>
  ({
    right: t("權利", "Direito"),
    power: t("職權", "Competência"),
    ban: t("禁止", "Proibição"),
    duty: t("義務", "Dever"),
    permission: t("許可", "Permissão"),
    status: t("法律地位或條件", "Estatuto ou condição"),
  })[k];
async function unpack(s) {
  let data;
  if (Uint8Array.fromBase64) data = Uint8Array.fromBase64(s);
  else {
    const bytes = atob(s);
    data = new Uint8Array(bytes.length);
    for (let i = 0; i < bytes.length; i++) data[i] = bytes.charCodeAt(i);
  }
  // WebKit can revoke a Blob stream during rapid reloads of a file: page.
  const stream = new Response(data).body.pipeThrough(
    new DecompressionStream("gzip"),
  );
  return JSON.parse(await new Response(stream).text());
}
const pending = new Map(),
  cache = new Map();
async function verifyPayload(data, expected) {
  if (typeof data !== "string" || !expected) throw new Error("snapshot");
  if (globalThis.crypto?.subtle) {
    const digest = await crypto.subtle.digest(
      "SHA-256",
      new TextEncoder().encode(data),
    );
    const hash = Array.from(new Uint8Array(digest), (b) =>
      b.toString(16).padStart(2, "0"),
    ).join("");
    if (hash !== expected) throw new Error("snapshot");
  }
  return unpack(data);
}
let included;
function reading(key) {
  if (!included)
    included = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = "readings.js";
      script.onload = () => {
        script.remove();
        resolve(window.READINGS);
      };
      script.onerror = () => {
        script.remove();
        reject(Error("reading"));
      };
      document.head.append(script);
    });
  const hash = info.readings?.[key];
  return included.then((records) => verifyPayload(records?.[hash], hash));
}
window.receive = (i, data) => {
  const result = pending.get(i);
  if (result) {
    pending.delete(i);
    result(verifyPayload(data, info.text_chunks[i]));
  }
};
function chunk(i) {
  if (cache.has(i)) return cache.get(i);
  const p = new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = "local/" + i + ".js";
    pending.set(i, resolve);
    script.onerror = () => {
      pending.delete(i);
      script.remove();
      reject(Error("local"));
    };
    script.onload = () => {
      if (pending.delete(i)) reject(Error("snapshot"));
      script.remove();
    };
    document.head.append(script);
  });
  if (cache.size >= 4) cache.delete(cache.keys().next().value);
  cache.set(i, p);
  return p;
}
const heading = (r) => r[pt ? 2 : 1] || r[pt ? 1 : 2];
const docTitle = (k) =>
  k === "BL"
    ? t("澳門基本法", "Lei Básica de Macau")
    : byID.has(k)
      ? heading(byID.get(k))[0]
      : k;
function nav(view) {
  document.documentElement.lang = t("zh-Hant-MO", "pt");
  $("#lang").textContent = t("Português", "繁體中文");
  const items = {
    home: t("法例目錄", "Catálogo"),
    basic: t("基本法", "Lei Básica"),
    lab: t("規則實驗", "Simulador"),
    research: t("研究發現", "Estudos"),
  };
  $("nav").innerHTML = Object.entries(items)
    .map(
      ([key, label]) =>
        `<a href="#${key}"${key === (view === "law" ? "home" : view) ? ' aria-current="page"' : ""}>${label}</a>`,
    )
    .join("");
  $("footer").innerHTML =
    `<span>${t("獨立研究專案 · 資料僅供研究，請核對正式公報。", "Estudo independente · Consulte o Boletim Oficial.")}</span><a href="../REPORT.md">${t("研究報告", "Relatório")} ↗</a><a href="../results/release.json">${t("核查紀錄", "Resultados")} ↗</a>`;
}
function tiles() {
  const counters = [
    [stats.catalogue_records, t("目錄紀錄", "Registos")],
    [stats.basic_articles, t("基本法條文", "Artigos da Lei Básica")],
    [stats.rules, t("形式化規則", "Regras formais")],
    [stats.nodes, t("結構項目", "Elementos estruturais")],
  ];
  return (
    '<div class="stats"><div class="frame">' +
    counters
      .map(([n, s], i) => {
        const label = `<b>${fmt(n)}</b><span>${s}${!i && info.coverage ? " ↗" : ""}</span>`;
        return `<div>${i || !info.coverage ? label : `<a href="#research/coverage">${label}</a>`}</div>`;
      })
      .join("") +
    "</div></div>"
  );
}
const kinds = [
  ["all", "全部類別", "Todos os tipos"],
  ["law", "法律", "Leis"],
  ["reg", "行政法規", "Regulamentos administrativos"],
  ["dl", "法令", "Decretos-leis"],
  ["order", "批示", "Despachos"],
  ["other", "其他文書", "Outros diplomas"],
];
function kind(r) {
  const name = (r[1]?.[0] || "") + " " + (r[2]?.[0] || "");
  return /號法律|\bLei n\./i.test(name) && !/法令|Decreto-Lei/i.test(name)
    ? "law"
    : /行政法規|Regulamento Administrativo/i.test(name)
      ? "reg"
      : /號法令|Decreto-Lei/i.test(name)
        ? "dl"
        : /批示|Despacho/i.test(name)
          ? "order"
          : "other";
}
const searchBar = (id, label, q) =>
  `<form class="bar" id="${id}"><input name="q" type="search" aria-label="${label}" placeholder="${label}" value="${e(q)}"><button class="primary">${t("搜尋", "Pesquisar")}</button></form>`;
let lastSearch = "home";
const groupsByState = {
  all: ["全部狀況", "Todos os estados"],
  in_force_label: ["標記生效", "Em vigor (rótulo)"],
  partial: ["部分生效", "Parcialmente em vigor"],
  repealed: ["廢止", "Revogado"],
  ceased: ["失效或不生效", "Cessado"],
  pending: ["待生效", "Pendente"],
  time_bound: ["具時效性", "Vigência limitada"],
  other: ["其他標記", "Outros"],
  unknown: ["未核實", "Sem verificação"],
};
const formats = {
  all: ["全部來源", "Todas as fontes"],
  reading: ["離線選讀", "Textos incluídos"],
  parallel: ["中葡網頁", "Páginas em chinês e português"],
  web: ["單語網頁", "Página numa língua"],
  pdf: ["文書 PDF", "Diploma em PDF"],
  scans: ["已核對原刊頁", "Páginas conferidas"],
  extract: ["批示摘錄", "Extractos"],
  volume: ["整期或副刊", "Edição ou suplemento"],
  empty: ["網頁未能抽取正文", "Páginas sem texto extraído"],
  listing: ["僅有目錄", "Só catálogo"],
};
function sourceFormat(row) {
  const editions = row.slice(1, 3).filter(Boolean);
  const available = editions.filter((entry) => entry[4] === "stored");
  const web = available.filter(
    (entry) => !entry[11]?.empty && !/\.pdf$/i.test(entry[3]),
  );
  if (web.length === 2) return "parallel";
  if (web.length === 1) return "web";
  if (available.some((entry) => entry[6] || /\.pdf$/i.test(entry[3])))
    return "pdf";
  if (available.length) return "empty";
  if (editions.some((entry) => entry[10]?.includes("#page="))) return "extract";
  return editions.some((entry) => entry[10]) ? "volume" : "listing";
}
function home(params) {
  const state = params.get("state") || "all",
    year = params.get("year") || "all";
  const years = Array.from(
    new Set(catalogue.map((r) => r.year).filter(Boolean)),
  )
    .sort()
    .reverse();
  const q = params.get("q") || "",
    type = params.get("type") || "all",
    format = params.get("format") || "all",
    full = params.get("text") === "1";
  const cur = Math.max(1, parseInt(params.get("p")) || 1);
  lastSearch = "home?" + params;
  main.innerHTML = `<div class="hero"><div class="frame"><div class="eyebrow">Macau Law in Lean &nbsp; / &nbsp; 4.36.0</div>
    <h1>${t("澳門法例形式化研究", "Direito de Macau em Lean")}</h1>
    <p>${t("對讀中葡法例，追查條文引用，用 Lean 4 驗證法律規則。", "Compare textos em chinês e português, siga remissões e teste regras jurídicas com Lean 4.")}</p></div></div>${tiles()}
    <div class="frame section">
    ${info.partial ? `<p class="note">${t("收集中 · 此頁只顯示已處理的部分目錄。", "Recolha em curso · Este catálogo ainda é parcial.")}</p>` : ""}
    <div class="flex features"><a href="#law/20250">${t("協定的第二條有第二款嗎？", "O artigo 2.º tem um n.º 2?")} ↗</a><a href="#law/34815">${t("九筆分期，為何相差一千元？", "Nove parcelas e mil patacas de diferença")} ↗</a></div>
    <div class="group"><h2>${t("法例目錄", "Catálogo de diplomas")}</h2><div class="flex searches">
    <label><input type="checkbox" id="full" ${full ? "checked" : ""}>${t("搜尋本機全文", "Texto integral local")}</label>
    <select id="format" aria-label="${t("原文來源", "Fonte do texto")}">${Object.entries(
      formats,
    )
      .map(([k, v]) => opt(k, v[+pt], format))
      .join("")}</select>
    <select id="year" aria-label="${t("公報年份", "Ano")}">${opt("all", t("全部年份", "Todos os anos"), year)}${years.map((y) => opt(y, y, year)).join("")}</select>
    <select id="state" aria-label="${t("搜法易狀況", "LegisMac")}">${Object.entries(
      groupsByState,
    )
      .filter(([k]) => k === "all" || stats["status_" + k])
      .map(([k, v]) => opt(k, v[+pt], state))
      .join("")}</select>
    <select id="type" aria-label="${t("法規類別", "Tipo")}">${kinds.map((a) => opt(a[0], a[pt ? 2 : 1], type)).join("")}</select></div></div>
    ${searchBar("search", t("輸入法規編號、中葡名稱或關鍵字", "Número, título ou palavra-chave"), q)}
    <div class="group"><span class="muted" id="count" role="status"></span>
    <div class="flex"><a href="#basic/1">${t("《基本法》中葡對讀", "Ler a Lei Básica")} →</a></div></div>
    <div id="matches"></div></div>`;
  const query = (p = 1) => {
    const a = new URLSearchParams();
    const value = $("#search input").value.trim();
    if (value) a.set("q", value);
    for (const x of ["year", "state", "format", "type"])
      if ($("#" + x).value !== "all") a.set(x, $("#" + x).value);
    if ($("#full").checked) a.set("text", 1);
    if (p !== 1) a.set("p", p);
    return "home?" + a;
  };
  const submit = (ev) => {
    ev?.preventDefault();
    location.hash = query();
  };
  $("#search").onsubmit = submit;
  for (const name of ["type", "format", "year", "state", "full"])
    $("#" + name).onchange = submit;
  const needle = Model.fold(q),
    seq = revision;
  const filtered = catalogue.filter(
    (r) =>
      (r[0] !== "BL" || !!needle) &&
      (type === "all" || r.kind === type) &&
      (format === "all" ||
        (format === "reading"
          ? !!info.readings?.[r[0]]
          : format === "scans"
            ? !!r.printMarks
            : r.format === format)) &&
      (state === "all" || r[5] === state) &&
      (year === "all" || r.year === year),
  );
  const render = (rows) => {
    if (seq !== revision) return;
    const pages = Math.max(1, Math.ceil(rows.length / 20)),
      n = Math.min(cur, pages);
    $("#count").textContent = t(
      `共 ${fmt(rows.length)} 項 · 按公報目錄次序`,
      `${fmt(rows.length)} registos · Ordem do catálogo`,
    );
    $("#matches").innerHTML = rows.length
      ? `<div class="list">${rows
          .slice(20 * n - 20, 20 * n)
          .map((r) => {
            const [title, summary, issue] = heading(r);
            const languages = r[1] && r[2] ? "中 / PT" : r[1] ? "中" : "PT";
            const sourceLabel = formats[r.format][+pt];
            const printed =
              format === "scans"
                ? " · " + r.printMarks.map(pageLabel).join(" / ")
                : "";
            const label = kinds.find((a) => a[0] === r.kind)[pt ? 2 : 1];
            const desc = summary.startsWith(title)
              ? summary.slice(title.length).replace(/^[\s,，:：-]+/, "")
              : summary;
            return `<a class="row" href="#law/${e(r[0])}"><span class="tag">${label}</span><span><strong>${e(title)}</strong>
      <span class="desc">${e(desc)}</span><span class="meta">${e(displayIssue(issue))} · ${r.format === "parallel" ? sourceLabel : languages + " · " + sourceLabel}${printed}</span></span><span class="arrow">→</span></a>`;
          })
          .join(
            "",
          )}</div><div class="pager"><button id="prev" ${n === 1 ? "disabled" : ""}>← ${t("上一頁", "Anterior")}</button>${n} / ${pages}<button id="next" ${n === pages ? "disabled" : ""}>${t("下一頁", "Seguinte")} →</button></div>`
      : `<p class="notice">${t("找不到紀錄，請更改關鍵字或類別。", "Sem resultados. Altere a pesquisa ou o tipo.")}</p>`;
    if (rows.length) {
      $("#prev").onclick = () => (location.hash = query(n - 1));
      $("#next").onclick = () => (location.hash = query(n + 1));
    }
  };
  if (
    full &&
    needle &&
    ["volume", "listing", "extract", "empty"].includes(format)
  ) {
    $("#count").textContent = t(
      "這類紀錄未抽取文書全文。取消全文搜尋可查標題及摘要。",
      "Estes registos não têm texto integral extraído. Desactive a pesquisa integral para pesquisar títulos e resumos.",
    );
    return;
  }
  if (!full || !needle)
    return render(
      filtered.filter(
        (r) =>
          r.search.includes(needle) ||
          (r[0] === "BL" && "澳門基本法".includes(needle)),
      ),
    );
  searchFull(filtered, needle, seq, render);
}
let previous = null;
async function searchFull(rows, needle, seq, render) {
  const key = JSON.stringify([
    needle,
    $("#type").value,
    $("#year").value,
    $("#state").value,
    $("#format").value,
  ]);
  if (previous?.key === key) return render(previous.rows);
  const results = [];
  const limited = $("#format").value === "reading";
  const groups = new Map();
  for (const r of rows) {
    if (!groups.has(r[3])) groups.set(r[3], []);
    groups.get(r[3]).push(r);
  }
  let n = 0;
  try {
    for (const [index, group] of groups) {
      if (seq !== revision) return;
      $("#count").textContent =
        t("搜尋中", "A pesquisar") + ` · ${++n} / ${groups.size}`;
      const texts = limited ? null : await chunk(index);
      for (const r of group) {
        const doc = limited ? await reading(r[0]) : texts[r[0]];
        if (
          Object.values(doc || {}).some(([lines]) =>
            Model.fold(lines.join("\n")).includes(needle),
          )
        )
          results.push(r);
      }
    }
    if (seq === revision) {
      previous = { key, rows: results };
      render(results);
    }
  } catch (error) {
    if (seq !== revision) return;
    const count = $("#count");
    if (limited || error.message !== "local") {
      count.textContent = t(
        "文字檔未能讀取或核對。請檢查本機版本。",
        "Não foi possível ler ou verificar os textos. Confira a versão local.",
      );
    } else {
      count.textContent = t(
        "本機全文檔不完整。可取消全文搜尋，或",
        "A colecção local está incompleta. Desactive a pesquisa integral ou ",
      );
      const url = new URLSearchParams(location.hash.split("?")[1]);
      url.set("format", "reading");
      url.delete("p");
      const link = document.createElement("a");
      link.href = "#home?" + url;
      link.textContent = t(
        "只搜尋隨附選讀",
        "pesquise só nos textos incluídos",
      );
      count.append(link);
    }
  }
}
const baseUrl = (l) =>
  "https://bo.dsaj.gov.mo/bo/i/1999/leibasica" + l + "/default.asp";
function basic(path) {
  const k = /^\d+$/.test(path) ? "a" + path : path || "a1";
  const row = BASIC.find((r) => r[0] === k);
  if (!row) return missing();
  const num = /^a\d+$/.test(k) ? Number(k.slice(1)) : null,
    idx = BASIC.indexOf(row);
  const links = BASIC.map((r) => opt(r[0], r[pt ? 4 : 3], k)).join("");
  const navi = (j, icon) =>
    BASIC[j]
      ? `<a class="action" href="#basic/${BASIC[j][0]}">${icon} ${e(BASIC[j][pt ? 4 : 3].slice(0, 22))}</a>`
      : "";
  const sections = BASIC.filter(
    (r, i) => r[0].match(/^a\d+$/) && r[1] !== BASIC[i - 1]?.[1],
  );
  const panes = ["cn", "pt"].map(
    (
      l,
      i,
    ) => `<article lang="${i ? "pt" : "zh-Hant"}" class="panel paper scroller"><div class="group"><h3>${e(row[3 + i])}</h3>
    ${anchor(baseUrl(l) + "#" + k, i ? "Fonte" : "原文")}</div>
    ${row[5 + i]
      .split("\n")
      .map((p) => `<p>${e(p)}</p>`)
      .join("")}
    <div class="flex">${row[7 + i].map((url, j) => anchor(url, "[" + (j + 1) + "]")).join("")}</div></article>`,
  );
  const selections = RULES.filter((r) => r[0] === num);
  main.innerHTML = page(
    t("澳門基本法", "Lei Básica de Macau"),
    `
    <div class="group"><select id="article" aria-label="${t("條文", "Artigo")}">${links}</select>
    <div class="flex">${navi(idx - 1, "←")}${navi(idx + 1, "→")}</div></div>
    <div class="flex"><span class="muted">${t("章", "Capítulo")}</span>${sections.map((r) => `<a class="tag" href="#basic/${r[0]}">${r[1]}</a>`).join("")}
    <a href="#basic/an1">${t("附件與修正案", "Anexos e alterações")}</a></div>
    <div class="columns">${(pt ? panes.reverse() : panes).join("")}</div>
    <div class="panel"><div class="group"><h2>${t("條文內的提述", "Remissões")}</h2>
    <div class="flex" id="ref"></div></div></div>
    ${
      selections.length
        ? `<div class="panel"><h2>${t("規則測試", "Testar regras")}</h2><p class="muted">${t("每項只測試所列條件。取消勾選表示該事實不成立。", "Só se testam os pressupostos indicados. Desmarque para negar o facto.")}</p>
    ${selections
      .map(
        (
          r,
          j,
        ) => `<fieldset class="rule" data-rule="${j}"><legend>${mode(r[1])} · ${e(r[pt ? 4 : 3])}</legend>
    ${r[2].map(([c, p, b]) => `<label><input type="checkbox" ${b ? "checked" : ""}>${e(t(c, p))}</label>`).join("")}
    <div class="outcome" aria-live="polite"></div></fieldset>`,
      )
      .join("")}</div>`
        : `<p class="note">${t("此處為文字摘錄。表格、圖案及修正沿革請對照官方版本。", "Excerto textual. Confira quadros, imagens e alterações na fonte oficial.")}</p>`
    }
    <p class="muted">${t("點閱章、條或附件可比對兩種文本。模型每條選取部分規則，並未涵蓋所有解釋。", "Cada modelo cobre regras seleccionadas. Consulte também as interpretações oficiais.")}</p>`,
  );
  $("#article").onchange = (ev) => (location.hash = "basic/" + ev.target.value);
  const references = INTERNAL;
  $("#ref").innerHTML =
    (references[num] || [])
      .map(
        (n) =>
          `<a class="tag" href="#basic/${n}">${t("第" + n + "條", "Artigo " + n)} →</a>`,
      )
      .join("") || t("未識別本法條號", "Sem remissão interna detectada");
  for (const fs of document.querySelectorAll("[data-rule]")) {
    const r = selections[+fs.dataset.rule];
    fs.onchange = () => {
      const ok = Model.applies(
        r[2],
        Array.from(fs.querySelectorAll("input"), (x) => x.checked),
      );
      const out = fs.querySelector(".outcome");
      out.classList.toggle("good", ok);
      out.textContent = ok
        ? "✓ " +
          t("條件滿足，推出", "Pressupostos verificados · ") +
          r[pt ? 4 : 3]
        : t(
            "條件未滿足，這條規則無法推出結論。",
            "Pressupostos insuficientes. A regra não permite concluir.",
          );
    };
    fs.onchange();
  }
}
function mop(cents) {
  const n = Math.abs(cents);
  const whole = Math.floor(n / 100).toLocaleString("en-US");
  return (
    (cents < 0 ? "−" : "") +
    (pt ? whole.replaceAll(",", " ") : whole) +
    (pt ? "," : ".") +
    String(n % 100).padStart(2, "0")
  );
}

function priceTable(key, rows) {
  const result = Model.instalments(rows);
  if (!result) return "";
  const [n, a, b, cn, por, changed] = result;
  const [declared, ...steps] = rows;
  const flag = changed || cn !== a || por !== b;
  const link = (lang, pos, value) =>
    `<a href="#law/${e(key)}?lang=${lang}&amp;pos=${pos}">${mop(value)}</a>`;
  const line = ([year, i, x, j, y]) =>
    `<tr class="${x !== y ? "distinct" : ""}"><th scope="row">${year || t("列明總額", "Total")}</th><td>${link("cn", i, x)}</td><td>${link("pt", j, y)}</td></tr>`;
  const amounts = (name, x, y) =>
    `<tr><th scope="row">${name}</th><td>${mop(x)}</td><td>${mop(y)}</td></tr>`;
  return `<details class="panel payments" ${flag ? "open" : ""}>
  <summary>${t("分期支付核算", "Verificação das prestações")} · ${n} ${t("筆", "verbas")} · MOP</summary>
  ${key === "34815" ? `<p>${t("第一家供應商的 2016 年一筆，兩個版本相差 1,000 澳門元。兩欄印出的總額相同，分期數字相加卻得到不同結果。", "A prestação de 2016 do primeiro fornecedor difere em mil patacas. O total declarado coincide, mas a soma das parcelas diverge.")} ${anchor("https://images.bo.dsaj.gov.mo/bo/i/2014/28/despce-200-2014.pdf", t("原刊第 452 頁", "Original, p. 452"))}</p>` : ""}
  <div class="tablebox" tabindex="0"><table>
  <thead><tr><th scope="col">${t("年度", "Ano")}</th><th scope="col">中文</th><th scope="col">Português</th></tr></thead>
  <tbody>${steps.map(line).join("")}</tbody>
  <tfoot>${amounts(t("加總", "Soma"), cn, por)}${line(declared)}${amounts(t("加總減總額", "Diferença"), cn - a, por - b)}</tfoot></table></div>
  ${key === "34815" ? `<p class="note">${t("若固定總額及其餘八筆，這一筆須為 432,233.30 才能吻合。這項計算未能證明實際支付了多少。", "Mantendo o total e as outras oito verbas, só 432 233,30 permite obter a soma declarada. O cálculo não estabelece quanto foi pago.")}</p>` : ""}
  <small>${t("依原文次序列出。相同年份可屬不同供應商。點擊數值查看本機原文。", "Ordem de publicação. Um ano pode repetir-se para fornecedores diferentes. Seleccione o valor para consultar o texto local.")}</small></details>`;
}

// Page numbers in the printed issue and the two PDF viewer destinations.
const adjoining = new Map([
  [
    "10118",
    [
      1991,
      "第八條第九條",
      "第八條及第九條",
      "artigos 8.º e 9.º",
      [268, 21],
      [251, 4],
    ],
  ],
  [
    "10849",
    [
      1992,
      "第二十三條第二十六條",
      "第二十三條至二十六條",
      "23.º a 26.º",
      [280, 10],
      [276, 6],
    ],
  ],
  [
    "17456",
    [
      1999,
      "第九條第一條ｂ項",
      "第九條第一款ｂ項",
      "alínea b) do n.º 1 do artigo 9.º",
      [3450, 5],
      [3450, 5],
    ],
  ],
  [
    "25576",
    [2006, "第五十條第五十條", "第五十條", "artigo 50.º", [4, 1], [4, 1]],
  ],
  [
    "41847",
    [
      2020,
      "第五十四條第四條",
      "第五十四條第四條",
      "n.º 4 do artigo 54.º",
      [4243, 1],
      [4243, 1],
    ],
  ],
]);
function adjacentCase(k) {
  const [, online, printed, por, cnPage, ptPage] = adjoining.get(k);
  const pdf = byID.get(k)[1][6];
  const source = ([page, no], lang) =>
    anchor(
      pdf + "#page=" + no,
      lang + t("原刊第 " + page + " 頁", " · p. " + page),
    );
  return `<section class="panel stack comparison">
 <h2>${t("相連條號在原刊也一樣嗎？", "A sequência também aparece no Boletim?")}</h2>
 <div class="columns">
 <div class="reference"><h3>${t("中文網頁", "Página em chinês")}</h3><p lang="zh-Hant">${online}</p></div>
 <div class="reference"><h3>${t("公報原刊", "Boletim Oficial")}</h3><p lang="zh-Hant">${printed}</p><p lang="pt">${por}</p>
 <div class="flex">${source(cnPage, "中文")} ${source(ptPage, "Português")}</div></div></div>
 ${
   k === "41847"
     ? `<p>${t("這份批示更改課程的教學場所總址。葡文引用《高等教育制度》第五十四條第四款。可分別打開兩條，核對各自內容。", "O despacho altera a sede do estabelecimento de ensino. A versão portuguesa remete para o n.º 4 do artigo 54.º do Regime do ensino superior. Compare os dois artigos.")}</p>
 <div class="group"><a href="#law/38914?article=54">${t("第五十四條 · 課程運作", "Artigo 54.º · Funcionamento de cursos")} ↗</a>
 <a href="#law/38914?article=4">${t("第四條 · 平等入學", "Artigo 4.º · Igualdade de acesso")} ↗</a></div>`
     : ""
 }
 <div class="flex">${Array.from(adjoining, ([id, [year]]) => (id === k ? `<strong>${year}</strong>` : `<a href="#law/${id}">${year}</a>`)).join("")}
 <a href="#research?kind=adjacent">${t("全部相連條號", "Todas as ocorrências")} →</a></div></section>`;
}
// Independent destinations for the main text, the citation, and appendix 4.
const navigationPages = new Map([
  [
    "reference",
    [
      [3035, 78],
      [2963, 6],
    ],
  ],
  [
    "11",
    [
      [3036, 79],
      [2964, 7],
    ],
  ],
  [
    "appendix",
    [
      [3055, 98],
      [2983, 26],
    ],
  ],
  [
    "73",
    [
      [3048, 91],
      [2977, 20],
    ],
  ],
]);
function navigationPassage(lines, lang, passage) {
  const phrases =
    passage === "reference"
      ? ["本規章第11條和附則4", "número 11 do Apêndice 4.º"]
      : passage === "appendix"
        ? [
            "11. 澳門民用航空局在重新認可",
            "11. Serão tidos em conta, no processo de revalidação",
          ]
        : null;
  if (!phrases) return 0;
  const needle = phrases[lang === "cn" ? 0 : 1];
  const hits = lines.flatMap((s, i) => (s.includes(needle) ? [i + 1] : []));
  return hits.length === 1 ? hits[0] : 0;
}
function navigationCase() {
  const pdf = "https://images.bo.dsaj.gov.mo/bo/i/99/33/ds-115-99.pdf";
  const pages = (k) =>
    navigationPages
      .get(k)
      .map(([p, n], i) =>
        anchor(pdf + "#page=" + n, (i ? "PT" : "中") + " · " + p),
      )
      .join(" · ");
  return `<section class="panel stack comparison">
 <h2>${t("同樣寫 11 和 4，指向哪裏？", "Os mesmos números, 11 e 4. Que locais indicam?")}</h2>
 <p>${t("《澳門空中航行規章》第 9 條第 3 款 a 項的兩種文字用相同數字，組合方式不同。點擊可對讀兩個位置。", "O n.º 9 (3) (a) do Regulamento de Navegação Aérea de Macau usa os mesmos números nas duas línguas. A relação entre eles é diferente.")}</p>
 <div class="columns">
 <div class="reference"><h3>中文</h3><a href="#law/17332?article=11">第11條和附則4 ↓</a><p>${t("正文第 11 條涉及執照的授予，並提及附則 4。", "O n.º 11 do corpo do regulamento trata da concessão de licenças e refere o apêndice 4.")}</p><small>${pages("11")}</small></div>
 <div class="reference"><h3>Português</h3><a href="#law/17332?passage=appendix">número 11 do Apêndice 4.º ↓</a><p>${t("附則 4 內的第 11 點涉及執照的重新認可。", "O n.º 11 dentro do apêndice 4 trata da revalidação de licenças.")}</p><small>${pages("appendix")}</small></div></div>
 <div class="group"><a href="#law/17332?passage=reference">${t("對讀第 9 條第 3 款 a 項", "Conferir o n.º 9 (3) (a)")} ↓</a><small>${pages("reference")}</small></div>
 <p class="note">${t("這是已標示廢止的歷史文本。中文網頁另把第 73 條排作「7.3」，兩份原刊都印「73」。索引用原刊號碼，內文照錄。", "Texto histórico assinalado como revogado. A página chinesa apresenta «7.3» onde ambas as versões impressas têm «73». O índice segue a numeração impressa e conserva a transcrição.")}</p>
 <div class="group"><a href="#law/17332?article=73">${t("查看第 73 條", "Ver o n.º 73")} ↓</a><small>${pages("73")}</small></div>
 </section>`;
}
function publicationIndex(record) {
  if (!record.items) return "";
  const lines = record.items.map((r) => {
    const slot = pt ? 2 : 1;
    const start = r[slot]?.[11]?.parent ? r[slot][11] : r[3 - slot][11];
    const language = r[slot]?.[11]?.parent ? "" : pt ? "中文 · " : "PT · ";
    return `<li><small>${language}${t("第 " + e(start.printed) + " 頁", "p. " + e(start.printed))}</small> <a href="#law/${e(r[0])}">${e(docTitle(r[0]))}</a></li>`;
  });
  return `<details class="panel publication-index"><summary>${t("同一原刊內的文書", "Textos na mesma publicação")} · ${lines.length}</summary><ul>${lines.join("")}</ul></details>`;
}
const teaching = [
  ["2854", "1977-06-25", 192, 782, 8],
  ["3455", "1978-12-30", 6, 1640, 2],
  ["3688", "1979-09-08", 4, 1241, 1],
  ["4499", "1981-09-19", 9, 1359, 1],
];
const teachingReviewed = info.lookup_reviews?.some(
  (r) =>
    r[0] === "3455" &&
    r[6] === "amendment" &&
    r[8] === "2854" &&
    r[10] === "192",
);
function teachingCase(k) {
  const facts = [
    t(
      "原刊第 143 條第 1 款提到特別考試。",
      "O concurso «ad hoc» consta do n.º 1 do artigo 143.º na publicação inicial.",
    ),
    t(
      "新訂第 136 條第 2 款引用第 143 條，沒有指明款號。",
      "O novo n.º 2 do artigo 136.º remete para o artigo 143.º sem indicar um número.",
    ),
    t(
      "法令明文廢止載有這項引用的第 136 條第 2 款。",
      "Revoga-se o n.º 2 do artigo 136.º que continha a remissão.",
    ),
    t(
      "第 143 條改寫，特別考試見第 3 款。",
      "A nova redacção do artigo 143.º trata do concurso «ad hoc» no n.º 3.",
    ),
  ];
  return `<section class="panel stack teaching">
  <h2>${t("第 143 條的考試在第幾款？", "Em que número do artigo 143.º se encontra o concurso?")}</h2>
  <p>${t("對讀《中葡小學教育章程》的四次刊登。公報網頁已載入 1981 年修訂，回查 1978 年的引用時，請先看 1977 年的原刊。", "Compare quatro publicações do Regulamento do Ensino Primário Luso-Chinês. A página do Boletim já incorpora a alteração de 1981. Para ler a remissão de 1978, consulte a impressão de 1977.")}</p>
  <ol>${teaching
    .map(
      ([id, date, pos, printed, page], i) =>
        `<li${k === id ? ' aria-current="step"' : ""}><a href="#law/${id}?lang=pt&amp;pos=${pos}">${date} · ${e(docTitle(id))}</a><p>${facts[i]} ${anchor(byID.get(id)?.[2]?.[6] + "#page=" + page, t("原刊第 " + printed + " 頁", "Boletim, p. " + printed))}</p></li>`,
    )
    .join("")}</ol>
  <small class="muted">${t("只按刊登日期排列，沒有推定生效日期或個案適用的版本。", "A ordem de publicação não determina a entrada em vigor nem a versão aplicável a um caso.")}</small></section>`;
}
const accountsReview = info.lookup_reviews?.some(
  (r) =>
    r[0] === "3220" &&
    r[1] === "cn" &&
    r[6] === "parallel" &&
    r[8] === "3220" &&
    r[10] === "14",
);
const voterReview = window.REVIEW?.some(
  ([key, lang, , type, result]) =>
    key === "2390" &&
    lang === "both" &&
    type === "paired_passage" &&
    result === "§20 · 34 / 33",
);
const voterPages = new Map([
  ["20", [415, 3]],
  ["33", [417, 5]],
  ["34", [417, 5]],
  ["front", [434, 22]],
  ["back", [435, 23]],
]);
function casePanel(k) {
  if (
    ["3574", "10652"].includes(k) &&
    byID.get("3574")?.[2]?.[11]?.review?.scan === "serial"
  ) {
    const volume = byID.get("3574")[2][10];
    return `<section class="panel stack comparison collision">
      <h2>${t("同一命令，55/78 還是 58/78？", "O mesmo decreto, 55/78 ou 58/78?")}</h2>
      <p>${t("1979 年澳門《公報》第 737 頁印着 55/78，葡文網頁標題是 58/78。兩者都涉及《國際海上避碰規則公約》。葡萄牙在 1978 年 7 月 19 日刊出更正。翌年命令在澳門刊登的批示明列 58/78 及該項更正。", "Na página 737 do Boletim de Macau de 1979 lê-se 55/78. A página portuguesa na Internet indica 58/78. Ambas tratam da convenção sobre o regulamento para evitar abalroamentos no mar. A rectificação foi publicada em Portugal em 19 de Julho de 1978. O despacho que ordenou a publicação em Macau identifica o n.º 58/78 e a rectificação.")}</p>
      <div class="flex"><a href="#law/3574?lang=pt&amp;pos=1">${t("葡文網頁標題", "Título na página portuguesa")} · 58/78</a>
      ${anchor(volume + "#page=3", t("原刊第 737 頁", "Boletim, p. 737") + " · 55/78")}</div>
      <div class="flex">
      <a target="_blank" rel="noopener noreferrer" href="https://diariodarepublica.pt/dr/analise-juridica/informacoes-gerais/declaracao/1978-297404">${t("1978 年更正紀錄", "Registo da rectificação de 1978")} ↗</a>
      <a target="_blank" rel="noopener noreferrer" href="https://diariodarepublica.pt/dr/detalhe/despacho-normativo/93-1979-382053">${t("第 93/79 號規範性批示", "Despacho Normativo n.º 93/79")} ↗</a>
      <a href="#law/10652">${t("1999 年中葡目錄摘要仍提到 55/78", "Os dois sumários de 1999 ainda indicam 55/78")}</a></div></section>`;
  }
  if (
    k === "13070" &&
    byID.get(k)[1]?.[6]?.endsWith("/ds-7-95-cn.pdf") &&
    byID.get(k)[2]?.[6]?.endsWith("/ds-7-95-pt.pdf")
  )
    return `<section class="panel stack comparison translated-order">
      <h2>${t("同一批示，分兩期刊登", "Um despacho em duas edições")}</h2>
      <p>${t("第 7/GM/95 號批示的葡文見於 2 月 20 日第 8 期。中文譯本刊於 3 月 6 日第 10 期，頁內另註葡文的出版資料。目錄日期沿用 2 月 20 日。", "O Despacho n.º 7/GM/95 foi publicado em português no n.º 8 de 20 de Fevereiro. A tradução chinesa apareceu no n.º 10 de 6 de Março, com referência expressa à publicação portuguesa. O catálogo indica 20 de Fevereiro.")}</p>
      <div class="flex">${anchor(byID.get(k)[2][6] + "#page=1", "Português · 308")} ${anchor(byID.get(k)[1][6] + "#page=1", "中文 · 384")}</div></section>`;
  if (
    ["10402", "10409"].includes(k) &&
    byID.get("10409")?.[2]?.[6]?.endsWith("/ds-108-91.pdf")
  ) {
    const pdf = byID.get("10409")[2][6];
    return `<section class="panel stack comparison running-head">
      <h2>${t("相鄰兩頁，月份不同", "Duas páginas seguidas, dois meses")}</h2>
      <p>${t("第 107/GM/91 及 108/GM/91 號批示的目錄日期是 1991 年 6 月 3 日。原刊第 2701 頁的頁眉卻寫 7 月 3 日。緊接的第 2702 頁寫 6 月 3 日。", "Os despachos n.os 107/GM/91 e 108/GM/91 constam do catálogo com data de 3 de Junho de 1991. O cabeçalho da página 2701 indica 3 de Julho. A página 2702 indica 3 de Junho.")}</p>
      <div class="flex">${anchor(pdf + "#page=1", "2701 · 3 de Julho")} ${anchor(pdf + "#page=2", "2702 · 3 de Junho")}<a href="#law/${k === "10402" ? "10409" : "10402"}">${k === "10402" ? "108/GM/91" : "107/GM/91"}</a></div></section>`;
  }
  if (
    ["485", "494", "495"].includes(k) &&
    byID.get("485")?.[1]?.[7]?.endsWith("/35/19/port8046_cn.asp") &&
    byID.get("485")?.[2]?.[7]?.endsWith("/35/19/port8046.asp")
  ) {
    const record = byID.get("485");
    return `<section class="panel stack comparison maritime">
    <h2>${t("1935 年第 19 期 · 5 月 11 日還是 15 日？", "Boletim n.º 19 de 1935 · 11 ou 15 de Maio?")}</h2>
    <p>${t("第 8046 號訓令在中葡目錄列作 5 月 15 日。兩個網頁的資料框和搜法易都寫 5 月 11 日，頁碼為 473。這裏保留兩邊的日期，未將該頁計作已配對的訓令正文。", "Os dois catálogos indicam 15 de Maio para a Portaria n.º 8046. As fichas nos dois idiomas e o LegisMac indicam 11 de Maio e a página 473. Conservam-se as duas datas. A página ficou fora do conjunto de textos associados à portaria.")}</p>
    <div class="flex"><a href="#law/485">${t("目錄 · 第 8046 號訓令", "Catálogo · Portaria n.º 8046")}</a>
    ${anchor(record[1][7], "公報 · 中文")} ${anchor(record[2][7], "Boletim · PT")}
    ${anchor("https://search.bo.dsaj.gov.mo/" + (pt ? "pt-mo" : "zh-mo") + "/legismac/type/PTM/number/8046", t("搜法易", "LegisMac"))}</div>
    <p>${t("同一期另外兩個目錄項目標題相同，葡文頁分別載有兩份公約。", "Duas entradas do mesmo número têm título idêntico. Cada página portuguesa contém uma convenção diferente.")}</p>
    <div class="flex"><a href="#law/495?lang=pt&pos=62">${t("船舶碰撞", "Abalroação")}</a> <a href="#law/494?lang=pt&pos=68">${t("海上救助", "Assistência e salvação marítima")}</a></div></section>`;
  }
  if (
    ["1665", "1908"].includes(k) &&
    byID.get(k)[2]?.[3]?.endsWith(k === "1908" ? "#22323" : "#19004")
  )
    return `<section class="panel stack comparison ordinances">
    <h2>${t("法令與訓令同頁刊登", "Um decreto e uma portaria na mesma página")}</h2>
    <p>${k === "1908" ? t("官方連結指定 #22323，葡文頁沒有這個定位點。按頁內唯一的「Portaria n.º 22 323」標題至下一道分隔線取文。", "A página portuguesa não contém a âncora #22323 da ligação oficial. A transcrição começa no título único «Portaria n.º 22 323» e termina no separador seguinte.") : t("葡文頁的定位點在「Portaria n.º 19004」標題內。這裏連同標題顯示，至法文公約前的分隔線為止。", "A âncora encontra-se dentro do título «Portaria n.º 19004». Inclui-se o título e termina-se a leitura no separador anterior à convenção em francês.")}</p>
    <div class="flex"><a href="#law/${k === "1908" ? "1909" : "1664"}">${t("同頁法令及公約", "Decreto e convenção na mesma página")}</a>
    <a href="#law/${k === "1908" ? "1665" : "1908"}">${t("比較另一份訓令", "Comparar com a outra portaria")}</a></div></section>`;
  if (k === "45918" && byID.get(k)[4]?.[0]?.endsWith("/type/PT/number/501/70"))
    return `<section class="panel stack comparison portaria">
    <h2>${t("同一訓令，兩個刊載日期", "Uma portaria, duas datas de publicação")}</h2>
    <p>${t("搜法易記錄這份訓令於 1970 年 10 月 24 日刊於澳門《公報》第 43 期第 1499 頁。未取得該頁。葡萄牙《政府日報》在 10 月 9 日已刊出訓令，可另行查閱。", "A ficha LegisMac indica a publicação no Boletim Oficial de Macau de 24 de Outubro de 1970, n.º 43, p. 1499. Não foi recuperada essa página. A publicação em Portugal, de 9 de Outubro, pode ser consultada em separado.")}</p>
    <div class="flex">${anchor(byID.get(k)[4][0].replace("/zh-mo/", pt ? "/pt-mo/" : "/zh-mo/"), t("澳門刊載紀錄", "Ficha de Macau"))}
    <a href="https://files.diariodarepublica.pt/1s/1970/10/23400/14601460.pdf#page=1" target="_blank" rel="noopener noreferrer">${t("葡萄牙《政府日報》第 1460 頁", "Diário do Governo, p. 1460")} ↗</a></div></section>`;
  if (voterReview && k === "2390") {
    const pdf = byID.get(k)[2]?.[6];
    const link = (key) => {
      const [number, page] = voterPages.get(key);
      return pdf
        ? anchor(
            pdf + "#page=" + page,
            t("原刊第 " + number + " 頁", "Boletim, p. " + number),
          )
        : "";
    };
    return `<section class="panel stack comparison voters">
    <h2>${t("簽名的是登記卡，還是登記冊？", "Assina-se o verbete ou o caderno?")}</h2>
    <p>${t("1976 年的選民登記規則中，第二十條第二款的中文網頁指向「第三四條」。葡文網頁和葡文原刊均指向第三十三條。兩個條號都存在。公報網頁註明這份法令已廢止。", "No n.º 2 do artigo 20.º, a página chinesa remete para o artigo 34.º. A página portuguesa e o original impresso em português remetem para o 33.º. Ambos os artigos existem. O Boletim assinala a revogação deste decreto-lei de 1976.")}</p>
    <div class="group"><a href="#law/2390?article=20">${t("第二十條 · 對讀引用", "Artigo 20.º · Comparar remissões")}</a> ${link("20")}</div>
    <div class="group"><a href="#law/2390?article=33">${t("第三十三條 · 報名卡簽署或印指模", "Artigo 33.º · Assinatura ou impressão digital no verbete")}</a> ${link("33")}</div>
    <div class="group"><a href="#law/2390?article=34">${t("第三十四條 · 選民登記冊", "Artigo 34.º · Cadernos de recenseamento")}</a> ${link("34")}</div>
    <div class="group" data-form="front">${t("登記卡樣本 · 正面", "Modelo de verbete · Frente")} ${link("front")}</div>
    <div class="group" data-form="back">${t("登記卡樣本 · 背面", "Modelo de verbete · Verso")} ${link("back")}</div></section>`;
  }
  if (accountsReview && k === "3220") {
    const order = "print-7545569d8437144b";
    const original = byID.get(k)[2][6];
    return `<section class="panel stack comparison accounts">
      <h2>${t("查不到第五條？", "Onde está o artigo 5.º?")}</h2>
      <p>${t("第十一條引用第五條的前三項。中文網頁將標題寫成「銷五條」，按條號查找時就會漏掉。葡文原刊第 662 頁左欄有第五條，右欄有這段提述。", "O artigo 11.º remete para as três primeiras alíneas do artigo 5.º. A grafia «銷五條» impede a identificação do número no texto chinês. Na página 662, o artigo 5.º aparece à esquerda e a remissão à direita.")}</p>
      <div class="flex"><a href="#law/3220?lang=cn&pos=31">${t("第十一條引文", "Remissão do artigo 11.º")}</a>
      <a href="#law/3220?lang=cn&pos=14">中 · 銷五條</a>
      <a href="#law/3220?lang=pt&pos=14">PT · Art. 5.º</a>
      ${original ? anchor(original + "#page=2", t("原刊第 662 頁", "Boletim, p. 662")) : ""}</div>
      ${byID.get(order)?.[1]?.[11]?.scan === "match" ? `<p><a href="#law/${order}">${t("1997 年委任批示", "Despacho de nomeação de 1997")}</a> → <a href="#law/3220?lang=pt&pos=56">${t("第十六條第一款 · 委員會", "Artigo 16.º, n.º 1 · Comissão")}</a></p>` : ""}
      </section>`;
  }
  if (teachingReviewed && teaching.some(([id]) => k === id))
    return teachingCase(k);
  if (k === "18364" && byID.get(k)[1]?.[11]?.parent === "18319")
    return `<section class="panel stack comparison">
    <h2>${t("第五份決定在哪裏？", "Onde começa o quinto texto?")}</h2>
    <p>${t("公報目錄的 #5 會打開第 5/1999 號行政長官公告的資料框。設立基本法委員會的決定在 #A5，中文從原刊第 390 頁開始，葡文從第 391 頁開始。", "A ligação #5 do catálogo abre a ficha do Aviso do Chefe do Executivo n.º 5/1999. A decisão sobre a Comissão da Lei Básica está em #A5. O texto chinês começa na página 390 e o português na página 391.")}</p>
    <div class="flex"><a href="#law/18362">← ${t("第四份 · 第一屆政府等的產生辦法", "Texto 4 · Formação do primeiro Governo e outros órgãos")}</a><a href="#law/18366">${t("第六份 · 基本法葡萄牙文本", "Texto 6 · Versão portuguesa da Lei Básica")} →</a></div></section>`;
  if (
    ["13219", "13216"].includes(k) &&
    byID.get(k)[2]?.[11]?.parent === "13217"
  )
    return `<section class="panel stack comparison">
    <h2>${t("兩份批示，一份刊登命令", "Dois despachos publicados em conjunto")}</h2>
    <p>${t("第 17/GM/95 號批示命令刊登這兩份批示。原刊的批示正文以葡文印行，中文目錄的頁內連結沒有相應段落。葡文網頁將 8-D/94 排成 8-D194，原刊第 561 頁可核對斜線。", "O Despacho n.º 17/GM/95 mandou publicar estes dois despachos. Os textos foram impressos em português. Os destinos indicados no catálogo chinês estão em falta. A página 561 permite conferir a grafia «8-D/94», transcrita como «8-D194» na página em português.")}</p>
    <p>${t("第 2-D/95 號批示也有兩個年份。澳門公報第 560 頁說是 1995 年 2 月 15 日，第 567 頁落款印作 15-2-94。葡萄牙《共和國日報》的落款是 15-2-95。", "O Despacho n.º 2-D/95 apresenta dois anos. A página 560 do Boletim de Macau indica 15 de Fevereiro de 1995. Junto à assinatura lê-se 15-2-94 na página 567 e 15-2-95 no Diário da República.")}</p>
    <div class="flex"><a href="#law/13219">8-D/94 · 561</a><a href="#law/13216">2-D/95 · 567</a>
    ${anchor(byID.get("13217")[2][6] + "#page=1", t("澳門公報第 560 頁", "Boletim de Macau, p. 560"))}
    <a href="https://files.dre.pt/gratuitos/2s/1995/03/2S058A0000S00.pdf#page=8" target="_blank" rel="noopener noreferrer">${t("葡萄牙《共和國日報》第 2648 頁", "Diário da República, p. 2648")} ↗</a></div></section>`;
  if (k === "17332") return navigationCase();
  if (adjoining.has(k)) return adjacentCase(k);
  if (["28713", "10253"].includes(k))
    return `<section class="panel stack comparison">
    <h2>${t("1990 年副刊與 1991 年更正重刊", "Suplemento de 1990 e republicação rectificada de 1991")}</h2>
    <p>${t("1990 年目錄列「13-A/90」。當年副刊首頁的目錄和正文都印「13/90」。網上目錄連結卻指向 1991 年的更正重刊。兩次刊登分開保留。", "O catálogo de 1990 indica 13-A/90. O sumário e o diploma na primeira página apresentam 13/90. A ligação do catálogo abre a publicação rectificada de 1991. Conservam-se as duas entradas em separado.")}</p>
    <div class="columns">
    <div class="reference"><a href="#law/28713">1990-05-15</a>${anchor("https://images.bo.dsaj.gov.mo/bo/i/90/20/bo-i-20-sup-90.pdf#page=1", t("第 20 期副刊首頁", "Suplemento ao n.º 20, primeira página"))}</div>
    <div class="reference"><a href="#law/10253">1991-03-12</a>${anchor("https://images.bo.dsaj.gov.mo/bo/i/91/10/leiar-13-90.pdf#page=1", t("第 10 期第二副刊首頁", "2.º suplemento ao n.º 10, primeira página"))}</div>
    </div></section>`;
  if (["17551", "17552"].includes(k)) {
    const pdf = "https://images.bo.dsaj.gov.mo/bo/i/99/40/dl-55-99.pdf";
    const point = (number, lang, description, printPage, scanPage) =>
      `<div class="reference"><h3>${lang}</h3><a href="#law/${k}?article=${number}">${t(`第 ${number} 條第 2 款`, `Artigo ${number}.º, n.º 2`)} ↓</a><p>${description}</p>${anchor(pdf + "#page=" + scanPage, t("引文原刊第 " + printPage + " 頁", "Remissão original, p. " + printPage))}</div>`;
    return `<section class="panel stack comparison">
    <h2>${t("兩個條號都存在，引用的是哪一款？", "As duas remissões existem. Que disposições indicam?")}</h2>
    <p>${t("第 986 條第 3 款涉及對財產目錄聲明異議的裁判。兩種文字都指向第二款，但所指條號不同。1999 年原刊也有同一差異。", "O artigo 986.º, n.º 3, trata da decisão das reclamações contra a relação de bens. Os dois textos indicam o n.º 2 de artigos diferentes. A diferença também se encontra no Boletim de 1999.")}</p>
    <div class="columns">
    ${point(982, "中文", t("債務分開羅列，另行編號。", "As dívidas são relacionadas em separado e têm numeração própria."), 4023, 354)}
    ${point(981, "Português", t("何時指明證據，及進行必要證明措施後如何處理。", "Indicação de provas e decisão após as diligências probatórias necessárias."), 3814, 145)}
    </div>
    <div class="group"><a href="#law/${k}?article=986">${t("對讀第 986 條", "Comparar o artigo 986.º")} ↓</a><small>${t("只比較引用位置，沒有判定適用哪一款。", "Comparam-se as remissões sem decidir qual se aplica.")}</small></div></section>`;
  }
  if (k === "17210")
    return `<section class="panel stack comparison">
    <h2>${t("為何第 1337 條單獨列出？", "Porque aparece o artigo 1337.º em separado?")}</h2>
    <p>${t("第 14/2017 號法律第七十二條列出第 1327 至 1336 條及第 1338 至 1372 條。網頁以三組註記顯示這 45 個號碼。第 1337 條另見第 18/2022 號法律第四十二條。選取號碼可對讀相應註記。", "O artigo 72.º da Lei n.º 14/2017 enumera os artigos 1327.º a 1336.º e 1338.º a 1372.º. A página agrupa esses 45 números em três notas. O artigo 1337.º é tratado separadamente no artigo 42.º da Lei n.º 18/2022. Escolha um número para comparar as notas.")}</p>
    <div class="group">${[1327, 1330, 1337, 1338].map((n, i) => `<a href="#law/17210?article=${n}">${["1327–1329", "1330–1336", "1337", "1338–1372"][i]} ↓</a>`).join("")}</div>
    <div class="group"><a href="#law/38949?article=72">${t("第 14/2017 號法律第七十二條", "Lei n.º 14/2017, artigo 72.º")}</a> ${anchor("https://images.bo.dsaj.gov.mo/bo/i/2017/34/lei-14-2017.pdf#page=35", t("原刊第 1136 頁", "Original, p. 1136"))}</div>
    <div class="group"><a href="#law/43791?article=42">${t("第 18/2022 號法律第四十二條", "Lei n.º 18/2022, artigo 42.º")}</a> ${anchor("https://images.bo.dsaj.gov.mo/bo/i/2022/52/lei-18-2022.pdf#page=18", t("原刊第 2244 頁", "Original, p. 2244"))}</div></section>`;
  if (k === "20126" && byID.get(k)?.[1]?.[3]?.includes("/i/2001/52/"))
    return `<section class="panel stack comparison">
    <h2>${t("同一期公報，組別有異", "Mesmo número, série diferente")}</h2>
    <p>${t("中葡目錄列為第二組，連結的頁面只收錄第 74/2001 號批示。第一組目錄的第 75/2001 號批示與摘要、日期及原刊第 2364 頁吻合。下方保留了目錄的組別。", "Ambos os registos remetem para a II Série, onde a página contém apenas o Despacho n.º 74/2001. O sumário da I Série confirma o número 75/2001, o assunto e a data da publicação na página 2364. Conserva-se abaixo a série indicada no catálogo.")}</p>
    <div class="group">${anchor("https://bo.dsaj.gov.mo/bo/i/2001/52/bo52_cn.asp", "第一組目錄")} ${anchor("https://bo.dsaj.gov.mo/bo/i/2001/52/bo52.asp", "Sumário da I Série")} ${anchor("https://images.bo.dsaj.gov.mo/bo/i/2001/52/despsef-75-2001.pdf", t("原刊第 2364 頁", "Original, p. 2364"))}</div></section>`;
  if (k === "28543")
    return `<section class="panel stack comparison">
    <h2>${t("兩種文字印出的金額相差 2,000 澳門元", "Uma diferença de 2 000 patacas na publicação")}</h2>
    <p>${t("第 355/2009 號行政長官批示第一款，中文列 1,284,400，葡文列 1,282,400。各欄的文字大寫與該欄的數字一致。單靠這份公報無法判定合同或實付金額。", "O n.º 1 do Despacho n.º 355/2009 indica 1 284 400 em chinês e 1 282 400 em português. Em cada versão, os valores por extenso e em algarismos coincidem. A publicação por si só não determina o valor contratado ou pago.")}</p>
    ${anchor("https://images.bo.dsaj.gov.mo/bo/i/2009/38/despce-355-2009.pdf#page=2", t("原刊第 1493 頁", "Original, p. 1493"))}</section>`;
  if (["29696", "29697"].includes(k))
    return `<section class="panel stack comparison">
    <h2>${t("相鄰兩份批示的葡文網頁內容互換", "Dois textos em português aparecem trocados na página")}</h2>
    <p>${t("原刊第 90/2010 號撥予澳門監獄 17,000 澳門元，第 91/2010 號撥予文化局 184,000 澳門元。原刊兩欄一致。網頁快照的葡文標題下出現另一份批示的機關及金額，請對照兩份原刊。", "Na publicação original, o n.º 90/2010 atribui 17 000 patacas ao Estabelecimento Prisional e o n.º 91/2010 atribui 184 000 ao Instituto Cultural. As duas colunas coincidem no papel. Na versão portuguesa em linha, a entidade e a verba sob cada título pertencem ao outro despacho.")}</p>
    <div class="flex">${[90, 91].map((n) => `<a href="#law/${29606 + n}">${n}/2010</a> ${anchor("https://images.bo.dsaj.gov.mo/bo/ii/2010/27/despsef-" + n + "-2010.pdf", "PDF · " + (7299 + n))}`).join(" · ")}</div>
    </section>`;

  if (k === "20250") {
    const pdf = "https://images.bo.dsaj.gov.mo/bo/i/2002/03/avce-2-2002.pdf";
    const point = (n, p, cn, other, pages) => `<div class="triad">
      <a href="#law/20250?article=${n}">${t(`第 ${n} 條第 ${p} 款`, `Artigo ${n}.º, n.º ${p}`)} ↘</a>
      ${[cn, other, other]
        .map(
          (
            value,
            i,
          ) => `<div><small>${["中文", "Português", "English"][i]}</small>
      <strong>${value}</strong>${anchor(pdf + "#page=" + (pages[i] - 48), t(`第 ${pages[i]} 頁`, `p. ${pages[i]}`))}</div>`,
        )
        .join("")}
      </div>`;
    return `<section class="panel stack comparison"><h2>${t("同一份協定，三種文本指向哪一條？", "Para onde apontam três textos do mesmo acordo?")}</h2>
      <p>${t("下表列出航班協定兩段文字所引的條號及款號。頁碼連至原刊。", "Os números indicam os artigos e números citados em duas passagens do acordo aéreo. As páginas abrem a publicação original.")}</p>
      ${point(4, 4, "2 (2)", "3 (2)", [51, 57, 65])}
      ${point(12, 3, "4", "6", [54, 61, 69])}
      <p>${t("第二條只有一段，未見編號第二款。第三條第二款列明航班權利。另一處的第四、六條都存在，單查條號未能發現差異。", "O artigo 2.º tem um parágrafo sem numeração. O n.º 2 do artigo 3.º trata dos direitos de exploração. Na outra passagem existem os artigos 4.º e 6.º, pelo que o teste de existência não detecta a diferença.")}</p>
      <div class="flex"><a href="#law/20250?article=2">${t("核對第二條", "Ver artigo 2.º")} ↘</a>
      <a href="#law/20250?article=3">${t("核對第三條", "Ver artigo 3.º")} ↘</a>
      ${anchor(pdf + "#page=23", t("文本解釋條款 · 第 71 頁", "Divergência de interpretação · p. 71"))}</div>
      <p class="muted">${t("協定末段列明四種文本同等作準，解釋分歧時以英文為準。這裏只比較中、葡、英三種文本，沒有修改原文。", "O acordo declara os quatro textos autênticos e prevê a prevalência do inglês em caso de divergência de interpretação. O estudo compara três deles e conserva a redacção publicada.")}</p></section>`;
  }
  return "";
}
function statusLabel(row) {
  const [, , , original] = row[4];
  const group = groupsByState[row[5]]?.[+pt];
  const rawLang = /[\u3400-\u9fff]/u.test(original) ? "zh-Hant" : "pt";
  const raw = `<span lang="${rawLang}">${e(original)}</span>`;
  if (!group || rawLang === t("zh-Hant", "pt")) return raw;
  return `${e(group)} <small class="muted">(${t("原標記", "Original")} · ${raw})</small>`;
}
const checkedPages = new Map([
  ...(teachingReviewed
    ? teaching.map(([id, , , p, n]) => [id + "/", [p, n]])
    : []),
  ["45420/5", [567, 80]],
  ["38946/93", [1073, 5]],
  ["38946/374", [1079, 11]],
  ["12301/", [2, 1]],
]);
const annexName = (n) =>
  t("附件" + "〇一二三四"[n], "Anexo " + ["", "I", "II", "III", "IV"][n]);
function citedInAnnex(k) {
  const rows = (window.CONFIRMATIONS || []).filter((r) => r[9] === k);
  return rows
    .map(
      ({
        0: law,
        1: a,
        2: n,
        13: result,
        14: label,
      }) => `<div class="panel stack confirmed-by">
  <strong>${t("確認默示廢止或失效的清單", "Lista de confirmação da revogação tácita ou caducidade")}</strong>
  <a href="#law/${law}?item=${n}">${e(docTitle(law))} · ${annexName(a)} · ${t("第 " + n + " 項", "N.º " + n)} ↗</a>
  ${result !== "aligned" ? `<span>${t("附件和目錄的資料有差異，請對讀兩種文本。", "Há uma divergência nos dados. Compare o anexo com o catálogo.")}</span>` : ""}
  ${label === "placeholder" ? `<p class="note">${t("搜法易標記用「xxx」代替法律編號。註記和葡文公報頁列明第 11/2017 號法律。", "No rótulo do LegisMac o número aparece como «xxx». A nota do registo e a página portuguesa do Boletim indicam a Lei n.º 11/2017.")}</p>` : ""}
  <small>${t("不能用確認當日推定原先的終止生效日期。", "A data de confirmação não determina a data original da cessação da vigência.")}</small>
  </div>`,
    )
    .join("");
}
function serialName(s) {
  if (s === "-") return "—";
  const [kind, number] = s.split("-");
  return t(
    "第" + number + "號" + (kind === "dl" ? "法令" : "法律"),
    (kind === "dl" ? "Decreto-Lei" : "Lei") + " n.º " + number,
  );
}
function confirmationPanel(k, rows, current, scan) {
  if (!rows.length) return "";
  const annex = annexName(rows[0][1]);
  const select = `<div class="group"><strong>${annex} · ${t("確認默示廢止或失效", "Confirmação de revogação tácita ou caducidade")}</strong>
  <select id="annex-row" aria-label="${t("附件項目", "Entrada do anexo")}">${opt("", t(`比較全部 ${rows.length} 項`, `Consultar ${rows.length} entradas`), current?.[2] || "")}
  ${rows.map((row) => opt(row[2], row[2] + " · " + serialName(row[4]), current?.[2])).join("")}</select></div>`;
  if (!current)
    return `<section class="panel stack confirmation">${select}</section>`;
  const [
    ,
    ,
    ordinal,
    ,
    cn,
    cnDay,
    ,
    ptKey,
    ptDay,
    target,
    left,
    right,
    day,
    result,
    label,
  ] = current;
  const listed =
    left === right
      ? serialName(left)
      : t("中", "ZH") +
        " " +
        left.split("-")[1] +
        " / PT " +
        right.split("-")[1];
  const note = {
    aligned: t(
      "附件兩欄與目錄的文書種類、完整編號和日期一致。",
      "Tipo, número completo e data coincidem nas duas versões do anexo e no catálogo.",
    ),
    date: t(
      "附件兩欄日期不同。請核對較早的原刊。",
      "As datas no anexo diferem. Consulte a publicação original.",
    ),
    serial: t("附件兩欄的文書編號不同。", "Os números no anexo diferem."),
    "catalogue-serial": t(
      "附件和目錄的文書編號有差異。保留各自寫法。",
      "O número no anexo difere do registado no catálogo. Mantêm-se as grafias originais.",
    ),
    "catalogue-date": t(
      "附件日期與目錄不同。",
      "A data no anexo diverge do catálogo.",
    ),
    missing: t("無法唯一配對目錄。", "Sem correspondência única no catálogo."),
  }[result];
  const cell = (name, s, stamp) =>
    `<div><small>${name}</small><strong>${e(stamp)}</strong><span>${e(s)}</span></div>`;
  const pageLink = (id, ref) =>
    ref
      ? anchor(
          byID.get(id)?.[1]?.[6] + "#page=" + ref[1],
          t(`原刊第 ${ref[0]} 頁`, `Boletim, p. ${ref[0]}`),
        )
      : "";
  const act = { 38946: 3, 41368: 3, 45419: 14, 45420: 22 }[k];
  return `<section class="panel stack confirmation">${select}
    <div class="annex-grid">
      ${cell(t("中文附件", "Anexo em chinês"), serialName(cn), cnDay)}
      ${cell(t("葡文附件", "Anexo em português"), serialName(ptKey), ptDay)}
      ${cell(t("公報目錄", "Catálogo"), listed, day)}
    </div>
    <p class="${result === "aligned" ? "muted" : "note"}">${note} ${k === "45420" && ordinal === "5" ? t("1994 年原刊中葡文均寫一月三日。", "As duas colunas de 1994 indicam 3 de Janeiro.") : ""}
    ${label === "placeholder" ? t("搜法易標記仍顯示「第xxx號法律」。", "O número da lei no rótulo original do LegisMac aparece como «xxx».") : ""}</p>
    <div class="flex">${pageLink(k, scan)}
      ${byID.has(target) ? `<a href="#law/${target}">${e(docTitle(target))} ↗</a>` : ""}
      ${pageLink(target, checkedPages.get(target + "/"))}
      ${target === "2365" ? anchor("https://images.bo.dsaj.gov.mo/bo/i/76/10/dl-1-76.pdf#page=1", t("1976 年副刊首頁", "Suplemento de 1976, primeira página")) : ""}
      <a href="#law/${k}?article=${act}">${t("確認的效力 · 第 " + act + " 條", "Efeitos · Artigo " + act + ".º")} ↘</a>
    </div></section>`;
}
const acceptedScan = (s) => ["match", "supplement"].includes(s?.scan);
function pageLabel(s) {
  return s.printed === "-"
    ? t(
        `PDF 第 ${s.page} 頁（無印刷頁碼）`,
        `PDF, pág. ${s.page} (sem numeração impressa)`,
      )
    : t(`原刊第 ${e(s.printed)} 頁`, `Boletim, p. ${e(s.printed)}`);
}

function scanNotice(entry, other) {
  const s = entry[11];
  if (s?.review) {
    const a = s.review;
    const note = {
      mismatch: t(
        "這個連結打開另一份文書，請查下方整期原刊。",
        "A ligação abre outro diploma. Consulte a edição integral abaixo.",
      ),
      partial: t(
        "這個檔案只收錄部分條文，請查下方整期原刊。",
        "O ficheiro contém apenas parte do diploma. Consulte a edição integral abaixo.",
      ),
      serial: t(
        "印刷編號與目錄有別。上方列出更正紀錄。",
        "O número impresso difere do catálogo. Veja a rectificação acima.",
      ),
      changed: t(
        "檔案已改變或未能取得，須重新核對。",
        "Ficheiro alterado ou indisponível. A localização precisa de nova conferência.",
      ),
    }[a.scan];
    return `<p class="note scan-note issue-scan">${anchor(a.url + (a.page ? "#page=" + a.page : ""), t("目錄的單篇 PDF", "PDF individual do sumário"))}
    ${a.heading ? e(a.heading) + " · " + pageLabel(a) : ""}<br>${note || ""}</p>`;
  }
  if (!s?.scan) return "";
  if (acceptedScan(s)) {
    const supplement =
      s.scan === "supplement"
        ? t(
            "目錄列正刊，這份掃描頁印有副刊標記。",
            "O registo indica a edição principal. A página digitalizada indica um suplemento.",
          )
        : "";
    return `<div class="scan-note"><b>${t("已核對印刷標題", "Título impresso conferido")}</b> · ${e(s.heading)}<br>${pageLabel(s)} · PDF ${s.page} ${supplement}</div>`;
  }
  if (s.scan === "changed") {
    return `<p class="note scan-note">${t("檔案已改變，須重新核對印刷頁。", "O ficheiro mudou. É necessário voltar a conferir a página.")} ${anchor(entry[7], t("原連結", "Ligação inicial"))}</p>`;
  }
  const alternative = other?.[11];
  const link = acceptedScan(alternative)
    ? anchor(
        other[6] + "#page=" + alternative.page,
        t("另一語文目錄的原刊", "Digitalização no outro sumário") +
          " · " +
          pageLabel(alternative),
      )
    : "";
  return `<p class="note scan-note">${anchor(entry[7] + "#page=" + s.page, t("原連結", "Ligação inicial") + " · " + pageLabel(s))}<br>${t("該頁印有", "Título visível")} <b>${e(s.heading)}</b>${t("。未能確認本篇標題，未採作單篇原文。", ". Não foi possível confirmar o título deste diploma. O ficheiro foi excluído como fonte individual.")}${link ? "<br>" + link : ""}</p>`;
}

async function law(k, params) {
  if (k === "BL") return basic("1");
  const r = byID.get(k);
  if (!r) return missing();
  const seq = revision;
  const annexRows = (window.CONFIRMATIONS || []).filter((r) => r[0] === k);
  const current = annexRows.find((r) => r[2] === params.get("item"));
  const printPage =
    k === "2390" && voterReview
      ? voterPages.get(params.get("article") || "20")
      : k === "3220" && accountsReview
        ? params.get("pos") === "56" || params.get("article") === "16"
          ? [663, 3]
          : [662, 2]
        : checkedPages.get(k + "/" + (current?.[2] || ""));
  const pages =
    info.lookup_reviews?.filter((row) => row[6] === "volume" && row[8] === k) ||
    [];
  const scan = pages.find((row) => row[11] === params.get("scan"));
  const printed = [...new Set(pages.map((row) => row[12]))].join(", ");
  const panes = ["cn", "pt"].map((l, i) => {
    const entry = r[1 + i];
    if (!entry)
      return (
        '<div class="notice">' + t("缺少目錄紀錄", "Sem registo") + "</div>"
      );
    const [
      title,
      summary,
      issue,
      url,
      state,
      issueUrl,
      pdf,
      listed,
      locations = [],
    ] = entry;
    const sourceRows = locations
      .map(([pageNo, line]) =>
        anchor(
          `https://www.bo.dsaj.gov.mo/${l}/legis/list/a/?p=${pageNo}`,
          t(
            `目錄第 ${pageNo} 頁 · 快照第 ${line} 行`,
            `Catálogo, pág. ${pageNo} · Linha ${line} na recolha`,
          ),
        ),
      )
      .join(" · ");
    const contents = entry[9]
      ? anchor(entry[9], t("法典目錄", "Índice do código"))
      : "";
    const approval = byID.get(r[8])?.[1 + i];
    const adopting = approval
      ? `<div class="adopting"><a href="#law/${e(r[8])}">${t("核准法規", "Diploma de aprovação")} · ${e(approval[0])}</a> <small>${e(displayIssue(approval[2]))}</small> ${anchor(approval[6], t("原刊 PDF", "PDF original"))}</div>`
      : "";
    const location = entry[11];
    const parent = byID.get(location?.parent)?.[1 + i];
    const shared = parent
      ? `<div class="shared"><a href="#law/${e(location.parent)}">${t("收錄於", "Publicado em")} · ${e(parent[0])}</a> ${anchor(parent[6] + "#page=" + location.page, t("原刊第 " + e(location.printed) + " 頁", "Boletim, p. " + e(location.printed)))}</div>`
      : "";
    const volume = entry[10];
    const start = location?.start;
    const point = scan ? { page: scan[11], printed: scan[12] } : start;
    const extract = volume?.includes("#page=");
    const official =
      anchor(
        state === "stored"
          ? acceptedScan(location)
            ? url + "#page=" + location.page
            : url
          : "",
        url === pdf
          ? "PDF"
          : entry[11]?.empty
            ? t("公報網頁", "Página oficial")
            : t("公報原文", "Original"),
      ) || anchor(issueUrl, t("公報目錄", "Sumário"));
    return `<article class="panel stack" lang="${i ? "pt" : "zh-Hant"}">
    <div class="group"><span class="tag">${i ? "Português" : "繁體中文"}</span>${official} ${contents} ${pdf && url !== pdf ? anchor(pdf, "PDF") : ""}</div><h2>${e(title)}</h2>
    ${scanNotice(entry, r[2 - i])}
    ${listed && !location?.scan ? `<p class="note">${t("目錄連結的標題、日期或定位需核對，請對照", "Divergência entre a ligação e o destino. Confirme no")} ${anchor(issueUrl, t("當期目錄", "sumário"))} · ${anchor(listed, t("原連結", "ligação inicial"))}</p>` : ""}
    <span class="muted">${e(displayIssue(issue))}</span><p>${e(summary)}</p>
    ${sourceRows ? `<small>${sourceRows}</small>` : k !== "BL" ? `<p class="note counterpart">${t("本次目錄未列此語文版本。經兩份公報目錄及共同原刊核對後補入。", "Esta versão não consta da lista recolhida. Foi recuperada pelos dois sumários e pela publicação original comum.")} ${anchor(issueUrl, t("核對公報目錄", "Ver sumário"))}</p>` : ""}
    ${adopting}${shared}
    ${entry[11]?.date ? `<p class="note approval-date">${t("法典目錄列正刊日期。正文資料框與核准法令的副刊日期相同", "O catálogo indica a data da edição principal. A ficha do código e o suplemento do diploma de aprovação indicam a mesma data")} · ${e(entry[11].date)}</p>` : ""}
    ${entry[11]?.empty === "no-version" ? `<p class="note no-version">${t("公報網頁註明沒有中文版，請參閱葡文。", "A página do Boletim indica que não há versão chinesa. Consulte o texto em português.")}</p>` : entry[11]?.empty === "pdf-notice" ? `<p class="note pdf-notice">${t("公報網頁以 PDF 提供正文。", "A página do Boletim disponibiliza o texto em PDF.")}</p>` : entry[11]?.empty ? `<p class="note no-text">${t("此頁未能抽取正文，未列入雙語對讀。", "Não foi possível extrair texto desta página. Ficou fora da comparação bilingue.")}</p>` : ""}
    ${volume ? `<p class="volume">${anchor(point ? volume + "#page=" + point.page : volume, point ? pageLabel(point) : extract ? t("批示摘錄，第 501 頁", "Extractos de despachos, p. 501") : t("整期公報或副刊 PDF", "PDF da edição ou suplemento"))}</p>` : ""}
    <div id="doc-${l}">${state === "stored" ? t("正在載入…", "A carregar…") : extract ? t("此頁合併刊載五份批示的摘錄，未收錄批示全文。", "A página reúne extractos de cinco despachos, sem o texto integral.") : k === "28713" && volume ? t("副刊首頁印有不同編號。未將更正重刊當作這筆紀錄的正文。", "O número impresso na primeira página diverge. O texto republicado não foi associado a este registo.") : start ? t(`已在整期公報核對標題「${e(start.heading)}」，未分拆文書全文。`, `Título «${e(start.heading)}» conferido na edição integral. O diploma não foi extraído separadamente.`) : printed ? t(`已核對本期第 ${printed} 頁的相關條號。未分拆文書全文。`, `Números de artigos verificados nas páginas ${printed} desta edição. O diploma integral não foi separado.`) : volume ? t("只定位到刊期，尚未核對文書所在頁。", "Só foi identificada a edição. A página do diploma não foi verificada.") : t("未能取得匹配原文", "Sem correspondência de texto")}</div></article>`;
  });
  main.innerHTML = page(
    e(docTitle(k)),
    `<p class="note">${t("公報網站文字可能已整合後續修訂。核對原刊請查看 PDF。現行效力須另行確認。", "O texto em linha pode incorporar alterações posteriores. Consulte o PDF para conferir a publicação original e verifique a vigência.")}</p>
    ${k.startsWith("print-") ? `<p class="muted">${r[1]?.[0]?.startsWith("Portaria Provincial (") ? t("兩份目錄均以葡文列出本項。期號、標題日期、刊登日期和完整摘要逐字相符，只有一組配對。", "Os dois catálogos apresentam esta entrada em português. Há uma única correspondência por número de edição, data do título, data de publicação e sumário integral.") : t("此本機配對根據兩份目錄中相同且唯一的公報期別、日期、文書種類及完整編號。未取得的原文不予推定。", "Associação local única por edição do Boletim, data, tipo e número completo. A correspondência não supre textos em falta.")}</p>` : ""}
    ${k.startsWith("pdf-") ? `<p class="muted">${t("兩份目錄以同一 PDF、文書編號及公布日期配對，使用本機識別碼。PDF 未按語文分拆。", "Associação local pelo mesmo PDF, número e data de publicação. O PDF não foi separado por língua.")}</p>` : ""}
    <div class="panel">${r[6] ? "<p>" + t("中葡文本同見的明示生效日期", "Data expressa coincidente nos dois textos") + " · <strong>" + e(r[6]) + "</strong></p>" : ""}${r[4] ? anchor(r[4][0], t("搜法易標記", "LegisMac")) + " · " + statusLabel(r) + " · " + t("公布日期 ", "Publicação ") + e(r[4][2]) : t("生效狀況未核實", "Vigência não verificada")}</div>
    ${Model.period(r[4]?.[3]) ? `<a class="check-period" href="#research/periods?range=${Model.position(Model.period(r[4][3]), info.comparison_day)}">${t("比較搜法易的起止日期", "Comparar os períodos do LegisMac")} ↗</a>` : ""}
    <p class="muted" id="reading-mode" hidden></p>
    ${confirmationPanel(k, annexRows, current, printPage)}
    ${citedInAnnex(k)}
    ${casePanel(k)}
    ${publicationIndex(r)}
    ${priceTable(k, r[7])}
    ${observations(k)}
    <div id="parallel" hidden></div>
    <div class="columns">${(pt ? panes.reverse() : panes).join("")}</div><p class="muted">${t("目錄編號", "Registo")} · ${e(k)}</p>`,
    e(lastSearch),
  );
  const rowChoice = $("#annex-row");
  if (rowChoice)
    rowChoice.onchange = () => {
      location.hash =
        "law/" + k + (rowChoice.value ? "?item=" + rowChoice.value : "");
    };
  let data;
  let message = textOnly
    ? t(
        "離線文字版 · 已收錄可抽取的文字。查閱公報原件及 PDF 需要網絡。",
        "Edição de texto offline. O acesso aos originais do Boletim e aos PDF requer Internet.",
      )
    : "";
  try {
    data = (await chunk(r[3]))[k];
  } catch (error) {
    const absent = error.message === "local";
    if (absent && info.readings?.[k]) {
      try {
        data = await reading(k);
        message = t(
          "離線選讀 · 已載入隨附的公報網頁文字。原刊 PDF 連結需要網絡。",
          "Texto do Boletim incluído nesta edição. As ligações ao PDF original requerem Internet.",
        );
      } catch {
        message = t(
          "未能讀取或核對選讀檔案。",
          "Não foi possível verificar o texto incluído.",
        );
      }
    } else if (!absent)
      message = t(
        "本機文字檔核對失敗，請重新生成。",
        "Falhou a verificação do texto local. Gere os ficheiros de novo.",
      );
  }
  if (seq !== revision) return;
  if (message) {
    $("#reading-mode").hidden = false;
    $("#reading-mode").textContent = message;
  }
  const controls = [];
  for (const lang of ["cn", "pt"]) {
    const pane = $("#doc-" + lang);
    const entry = r[lang === "cn" ? 1 : 2];
    if (!pane || !entry || (entry[4] !== "stored" && !data?.[lang]?.[3]))
      continue;
    if (!data?.[lang] && entry[11]?.empty) {
      pane.textContent = "";
      continue;
    }
    if (!data?.[lang]) {
      pane.textContent = t(
        "沒有可讀文字。請查看官方原文或生成本機全文。",
        "Texto local indisponível. Consulte a fonte oficial ou gere os textos locais.",
      );
      continue;
    }
    const [lines, refs, nodes, token] = data[lang];
    if (!textOnly && /^[a-f0-9]{64}$/.test(token)) {
      const link = document.createElement("a");
      link.className = "localPdf";
      link.href = "local/pdf/" + token.slice(0, 2) + "/" + token + ".pdf";
      if (entry[10]?.includes("#page=")) link.hash = entry[10].split("#")[1];
      link.target = "_blank";
      link.rel = "noopener";
      link.textContent =
        (entry[10]?.includes("#page=")
          ? t("本機摘錄 PDF", "Extractos locais em PDF")
          : entry[10]
            ? t("本機整期 PDF", "Edição local em PDF")
            : t("本機 PDF", "PDF local")) + " ↗";
      if (k === "2390" && lang === "pt" && voterReview) {
        for (const row of main.querySelectorAll(".voters [data-form]")) {
          const [printed, page] = voterPages.get(row.dataset.form);
          const form = link.cloneNode(false);
          form.hash = "page=" + page;
          form.textContent =
            t("本機第 " + printed + " 頁", "Local, p. " + printed) + " ↗";
          row.append(form);
        }
      }
      const publication = entry[11];
      if (publication?.parent || acceptedScan(publication)) {
        link.hash = "page=" + publication.page;
        link.textContent =
          t("本機", "Local · ") + pageLabel(publication) + " ↗";
      }
      pane.parentElement
        .querySelector(
          r[8]
            ? ".adopting"
            : publication?.parent
              ? ".shared"
              : entry[10]
                ? ".volume"
                : ".group",
        )
        .append(" ", link);
      const pages =
        r[8] === "17571"
          ? [
              [4023, 354],
              [3814, 145],
            ]
          : k === "17332"
            ? navigationPages.get(
                params.get("passage") || params.get("article"),
              ) || navigationPages.get("reference")
            : printPage
              ? [printPage, printPage]
              : adjoining.get(k)?.slice(4);
      if (pages) {
        const [printed, pdfPage] = pages[lang === "cn" ? 0 : 1];
        link.hash = "page=" + pdfPage;
        link.textContent =
          t(`本機原刊第 ${printed} 頁`, `PDF local, p. ${printed}`) + " ↗";
      }
      if (entry[10]) {
        if (scan || publication?.start) {
          const point = scan
            ? { page: scan[11], printed: scan[12] }
            : publication.start;
          link.hash = "page=" + point.page;
          link.textContent = t("本機", "Local · ") + pageLabel(point) + " ↗";
        }
      }
    }
    // Keep the issue description unless there is a separate HTML body to show.
    if (entry[10] && !lines.length) continue;
    if (entry[11]?.empty) {
      pane.textContent = "";
      continue;
    }
    if (!lines.length) {
      pane.textContent = t(
        "未抽取到可讀文字，請查看 PDF 原件。",
        "Não foi possível extrair texto. Consulte o PDF original.",
      );
      continue;
    }
    const jumps = new Map();
    for (const [i, scope, value, pos] of refs) {
      let target, title;
      if (
        scope === "self" &&
        Number.isInteger(pos) &&
        pos > 0 &&
        pos <= lines.length
      ) {
        target =
          "#law/" + encodeURIComponent(k) + "?lang=" + lang + "&pos=" + pos;
        title = t(
          "本法第 " + value + " 條",
          "Artigo " + value + " deste diploma",
        );
      } else if (
        scope === "BL" &&
        /^\d+$/.test(value) &&
        +value >= 1 &&
        +value <= 145
      ) {
        target = "#basic/" + value;
        title = t("基本法 ", "Lei Básica ") + value;
      } else if (scope === "D") {
        target = lookup.get(value);
        if (target) title = docTitle(target.slice(5));
      }
      if (!target) continue;
      if (!jumps.has(i)) jumps.set(i, []);
      jumps.get(i).push(`<a class="tag" href="${e(target)}">↗ ${e(title)}</a>`);
    }
    pane.innerHTML = `<div class="stack">${
      nodes.length
        ? `<select aria-label="${t("跳至條文", "Ir para artigo")}">${opt("", "— " + t("條文", "Artigo") + " —")}${nodes
            .map(([n, v]) => {
              const label = lines[n - 1];
              const prefix =
                k === "17332" && v === "73" && label.startsWith("7.3（")
                  ? "73 · "
                  : "";
              return opt(
                n,
                prefix +
                  (label.length > 80
                    ? Array.from(label).slice(0, 78).join("") + "…"
                    : label),
              );
            })
            .join("")}</select>`
        : ""
    }
    <div class="scroller paper" tabindex="0">${lines.map((s, i) => `<p>${e(s)} ${(jumps.get(i + 1) || []).join(" ")}</p>`).join("")}</div></div>`;
    const scroll = pane.querySelector(".scroller");
    const go = (n) => {
      scroll.querySelector(".highlight")?.classList.remove("highlight");
      const p = scroll.children[n - 1];
      if (p) {
        p.classList.add("highlight");
        scroll.scrollTop +=
          p.getBoundingClientRect().top - scroll.getBoundingClientRect().top;
      } else scroll.scrollTop = 0;
    };
    const select = pane.querySelector("select");
    controls.push({ lang, nodes, select, go, scroll });
  }
  const together = $("#parallel");
  let sync;
  if (
    controls.length === 2 &&
    r[1][3] !== r[2][3] &&
    ![r[1][3], r[2][3]].some((url) => /\.pdf$/i.test(url)) &&
    Model.parallel(controls[0].nodes, controls[1].nodes)
  ) {
    const groups = controls[0].nodes.filter(([, v]) => v.includes("..")).length;
    const count = fmt(controls[0].nodes.length - groups);
    const notes = groups
      ? t(`、${groups} 組廢止註記`, `, ${groups} notas de revogação`)
      : "";
    together.hidden = false;
    together.innerHTML = `<label><input type="checkbox" checked> ${t(`兩欄同步跳至同號條文（${count} 條${notes}）`, `Ir para o mesmo número nas duas colunas (${count} artigos${notes})`)}</label>`;
    sync = together.querySelector("input");
  }
  let focusedArticle = false;
  for (const ctrl of controls) {
    const { lang, nodes, select, go, scroll } = ctrl;
    const jump = (pos) => {
      go(pos);
      const n = nodes.findIndex(([block]) => block === pos);
      if (select) select.selectedIndex = n + 1;
      if (!sync?.checked || (n < 0 && pos)) return;
      const peer = controls.find((x) => x !== ctrl);
      peer.select.selectedIndex = n + 1;
      peer.go(n < 0 ? 0 : peer.nodes[n][0]);
    };
    if (select) select.onchange = () => jump(+select.value);
    const article = params.get("article");
    // A direct article link also works when only one edition has text.
    // Unaligned columns can each have a unique hit, without synchronising.
    if (article && (!sync || lang === "cn")) {
      const matches = nodes.filter(([, number]) =>
        Model.covers(number, article),
      );
      const entry = matches.length === 1 ? matches[0] : null;
      if (entry) {
        jump(entry[0]);
        if (!focusedArticle) {
          (sync ? together : scroll).scrollIntoView({ block: "start" });
          focusedArticle = true;
        }
      }
    }
    if (k === "17332" && params.has("passage")) {
      const pos = navigationPassage(data[lang][0], lang, params.get("passage"));
      if (pos) {
        jump(pos);
        if (!focusedArticle && lang === (pt ? "pt" : "cn")) {
          scroll.scrollIntoView({ block: "start" });
          focusedArticle = true;
        }
      }
    }
    if (current) jump(+current[lang === "cn" ? 3 : 6]);
    if (params.get("lang") === lang && +params.get("pos") > 0) {
      jump(+params.get("pos"));
      scroll.scrollIntoView({ block: "nearest" });
    }
  }
}
function lab() {
  const field = (k, label, initial) =>
    `<label>${label}<input name="${k}" type="number" required min="0" max="10000" value="${initial}"></label>`;
  const yes = (k, label, initial = false) =>
    `<label><input name="${k}" type="checkbox" ${initial ? "checked" : ""}>${label}</label>`;
  main.innerHTML = page(
    t("規則實驗", "Simulador de regras"),
    `
    <p>${t("改動一項事實，看哪些法律條件隨之改變。計算在本機進行，毋須提交個人資料。", "Altere um facto para testar as condições legais. Os cálculos são locais.")}</p>
    <div class="columns"><div class="panel stack"><h2>${t("立法會表決", "Votação na Assembleia")}</h2>
    <p>${t("如果剛好一半議員出席，全票贊成足夠嗎？", "Se estiver presente exactamente metade dos deputados, basta a unanimidade dos presentes?")}</p>
    <form id="votes">${field("total", t("全體議員", "Total de deputados"), 32)}${field("present", t("出席", "Presentes"), 16)}${field("yes", t("贊成", "Votos a favor"), 16)}
    <div aria-live="polite"></div></form>
    <p class="muted">${t("假設席位及投票均有效。一般通過須超過全體一半，發回原案重議須至少全體三分之二。", "Pressupõem-se mandatos e votos válidos. Maioria de todos os deputados na regra geral e pelo menos dois terços na reapreciação do texto original.")}</p></div>
    <div class="panel stack"><h2>${t("身分與任職條件", "Residência e cargos")}</h2>
    <p>${t("年滿四十歲，連續通常居澳十九年，能通過哪幾項條件？", "Com quarenta anos de idade e dezanove de residência habitual, que condições se verificam?")}</p>
    <form id="person">${field("age", t("周歲", "Idade"), 40)}${field("years", t("連續通常居澳年數", "Anos consecutivos de residência habitual em Macau"), 19)}
    <label>${t("國籍", "Nacionalidade")} <select name="citizen">${opt("cn", t("中國", "Chinesa"))}${opt("pt", t("葡萄牙", "Portuguesa"))}</select></label>
    ${yes("born", t("在澳門出生", "Nascimento em Macau"))}${yes("domicile", t("以澳門為永久居住地", "Domicílio permanente em Macau"))}
    <div aria-live="polite"></div></form><p class="muted">${t("限定中國或葡萄牙公民，假設不循父母身分取得資格。只測試所列條件，未處理選任程序或其他居留權法規。", "Só para cidadãos chineses ou portugueses, sem aquisição por filiação. Não abrange o procedimento de nomeação nem outros diplomas sobre residência.")}</p></div></div>`,
  );
  function bind(id, labels, fn) {
    const f = $("#" + id);
    f.onsubmit = (ev) => ev.preventDefault();
    f.oninput = () => {
      const values = f.checkValidity() && fn(f.elements);
      f.querySelector("div").innerHTML = values
        ? values
            .map(
              (v, i) =>
                `<div class="outcome group ${v ? "good" : ""}"><a href="#basic/${labels[i][0]}">${labels[i][1]} ↗</a><strong>${v ? t("✓ 滿足", "✓ Sim") : t("不滿足", "Não")}</strong></div>`,
            )
            .join("")
        : `<p class="note">${t("請確認數值範圍及相互關係。", "Verifique os valores e a sua relação.")}</p>`;
    };
    f.oninput();
  }
  bind(
    "votes",
    [
      [77, t("開會法定人數", "Quórum")],
      [77, t("一般通過門檻", "Maioria geral")],
      [51, t("原案重議門檻", "Reapreciação")],
    ],
    (f) => {
      const a = +f.total.value,
        b = +f.present.value,
        c = +f.yes.value;
      return a > 0 && c <= b && b <= a && Model.votes(a, b, c);
    },
  );
  bind(
    "person",
    [
      [24, t("第 24 條所選條件", "Condições do artigo 24.º")],
      [63, t("主要官員條件", "Principais cargos")],
      [46, t("行政長官條件", "Chefe do Executivo")],
    ],
    (f) =>
      +f.age.value <= 130 &&
      +f.years.value <= +f.age.value &&
      Model.person(
        +f.age.value,
        +f.years.value,
        f.citizen.value === "cn",
        f.born.checked,
        f.domicile.checked,
      ),
  );
}
function wageLab(jump) {
  const months = [];
  for (let year = 2020; year <= 2026; year++)
    for (let m = 1; m <= 12; m++) {
      const ym = year * 100 + m;
      if (Model.schedule(ym))
        months.push(opt(ym, year + "-" + String(m).padStart(2, "0"), 202607));
    }
  const month = (name, text, pay, hours) => `<fieldset><legend>${text}</legend>
    <label>${t("基本報酬（澳門元）", "Remuneração de base (MOP)")}<input name="pay${name}" type="number" required min="0" max="1000000" step="1" value="${pay}"></label>
    <label>${t("實際工時", "Horas trabalhadas")}<input name="hours${name}" type="number" required min="1" max="744" step="1" value="${hours}"></label></fieldset>`;
  main.querySelector(".frame").insertAdjacentHTML(
    "beforeend",
    `
    <section id="wage" class="panel stack">
    <div class="group"><h2>${t("計件工資的三個月測試", "Três meses de trabalho à peça")}</h2>
    <a href="#law/41812">${t("第 5/2020 號法律第四條", "Artigo 4.º da Lei n.º 5/2020")} ↗</a></div>
    <p>${t("當月未達每小時標準時，試將當月和前兩個月的基本報酬相加，再除以三個月的總工時。若直接平均三個時薪，會得到相同結果嗎？", "Se o valor por hora no mês em causa ficar abaixo do limiar, some as remunerações de base desse mês e dos dois anteriores e divida pelo total de horas. O que acontece se der o mesmo peso aos três valores horários?")}</p>
    <form id="wage-form">
    <div class="group"><label>${t("當月", "Mês em causa")} <select name="ym">${months.join("")}</select></label>
    <div class="flex"><button type="button" id="example-a">${t("例一 · 當月工時較少", "Exemplo A · Menos horas")}</button><button type="button" id="example-b">${t("例二 · 當月工時較多", "Exemplo B · Mais horas")}</button></div></div>
    <div class="wage-grid">
    ${month(0, t("上上月", "Dois meses antes"), 5760, 160)}
    ${month(1, t("上月", "Mês anterior"), 5760, 160)}
    ${month(2, t("當月", "Mês em causa"), 2560, 80)}
    </div>
    <div id="wage-result" aria-live="polite"></div></form>
    <p class="muted">${t("假設屬第二條範圍，只按實際生產結果計酬。請輸入按第三條計算的整數澳門元及整數工時。未處理組合計薪、調薪過渡或其他補償。僅用所列版本測試，並非個案裁定。", "Pressupõe o âmbito do artigo 2.º e remuneração exclusivamente pelo resultado produzido. Use patacas inteiras nos termos do artigo 3.º e horas inteiras. Sem regimes mistos, transição entre valores ou outras compensações. Trata-se de uma simulação.")}</p>
    <div class="flex">${t("核對修訂", "Alterações")} <a href="#law/44594">${t("第 19/2023 號法律", "Lei n.º 19/2023")} ↗</a><a href="#law/46278">${t("第 14/2025 號法律", "Lei n.º 14/2025")} ↗</a></div></section>`,
  );
  const form = $("#wage-form");
  const out = $("#wage-result");
  form.onsubmit = (ev) => ev.preventDefault();
  function calculate() {
    if (!form.checkValidity()) {
      out.innerHTML = `<p class="note">${t("請輸入整數報酬及正整數工時。", "Introduza remunerações inteiras e horas inteiras positivas.")}</p>`;
      return;
    }
    const f = form.elements;
    const values = [0, 1, 2].flatMap((i) => [
      +f["pay" + i].value,
      +f["hours" + i].value,
    ]);
    const { result, pay, hours, rate, equal } = Model.wage(
      +f.ym.value,
      ...values,
    );
    const statements = {
      month: t(
        "當月已達標，毋須引用三個月規則。",
        "O mês satisfaz o limiar sem recorrer aos três meses.",
      ),
      three: t(
        "當月較低，合計三個月後達標。",
        "O mês fica abaixo, mas o conjunto dos três meses satisfaz o limiar.",
      ),
      below: t(
        "當月及三個月合計均未達標。",
        "Nem o mês nem o conjunto dos três meses satisfazem o limiar.",
      ),
      review: t(
        "三個月涉及不同標準或超出範圍，須另行覆核。",
        "Os três meses abrangem versões diferentes ou excedem o período estudado. É necessária revisão.",
      ),
    };
    const money = (v) =>
      v.toLocaleString(pt ? "pt-PT" : "zh-Hant-MO", {
        maximumFractionDigits: 3,
      });
    const mean =
      (values[0] / values[1] + values[2] / values[3] + values[4] / values[5]) /
      3;
    const qualified = result === "month" || result === "three";
    const compare = result === "below" || result === "three";
    out.innerHTML = `<div class="outcome ${qualified ? "good" : ""}" data-result="${result}">
      <strong>${statements[result]}</strong>
      <p>${t("當月時薪門檻", "Limiar por hora")} · ${rate} MOP &nbsp; ${t("當月實際平均", "Média do mês")} · ${money(values[4] / values[5])} MOP</p>
      ${
        compare
          ? `<p>${t("按總工時", "Total de horas")} · ${money(pay)} ÷ ${money(hours)} ≈ <b>${money(pay / hours)} MOP</b></p>
        <p>${t("若每月比重相同", "Com pesos iguais")} · ${money(mean)} MOP · ${equal === qualified ? t("結論相同", "Conclusão idêntica") : t("結論相反", "Conclusão oposta")}</p>
        <small>${t("顯示最多三位小數。門檻以整數交叉相乘核對。", "Mostram-se até três casas decimais. O teste usa produtos de inteiros.")}</small>`
          : ""
      }</div>`;
  }
  function setExample(a, b, c, d) {
    form.elements.ym.value = "202607";
    for (const i of [0, 1, 2]) {
      form.elements["pay" + i].value = i < 2 ? a : c;
      form.elements["hours" + i].value = i < 2 ? b : d;
    }
    calculate();
  }
  $("#example-a").onclick = () => setExample(5760, 160, 2560, 80);
  $("#example-b").onclick = () => setExample(2960, 80, 5120, 160);
  form.oninput = calculate;
  calculate();
  if (jump) $("#wage").scrollIntoView();
}

const labels = {
  adjacent: ["相連條號", "Remissões contíguas"],
  gap: ["條號跳號", "Salto de numeração"],
  duplicate: ["同號條文", "Numeração repetida"],
  link: ["文字與連結", "Texto e ligação"],
  "basic-absent": ["基本法條號", "Artigo da Lei Básica"],
  paired_date: ["生效日期", "Início de vigência"],
  historical: ["失效或廢止標記", "Referência histórica"],
  inactive: ["廢止標記", "Marca de revogação"],
  absent: ["本篇查無條號", "Artigo não localizado no texto principal"],
  ambiguous: ["同號多個位置", "Vários destinos para o mesmo número"],
  cycle: ["定義互引", "Definições recíprocas"],
  paired_basic: ["基本法連結", "Ligações à Lei Básica"],
  paired_passage: ["逐條比對引用", "Remissões por artigo"],
  paired_self: ["同法條號", "Artigos internos"],
  paired_diploma: ["文書連結", "Ligações a diplomas"],
  paired_time: ["時間", "Tempo"],
  paired_rate: ["百分比", "Percentagens"],
  paired_instalment: ["分期加總", "Soma das prestações"],
  paired_money: ["金額", "Montantes"],
};
function scopeLinks(key, lang, pos, obs) {
  const row = info.lookup_reviews?.find(
    ([id, l, p, n]) =>
      id === key && l === lang && +p === pos && n === String(obs),
  );
  if (!row || row[6] === "unreviewed") return "";
  const [
    ,
    ,
    ,
    ,
    ,
    blocks,
    relation,
    context,
    dst,
    other,
    position,
    page,
    printed,
  ] = row;
  const jump = (id, l, p, title) =>
    `<a href="#law/${e(id)}?lang=${l}&amp;pos=${p}">${title} · ${t("位置", "Bloco")} ${p} ↘</a>`;
  const wrap = (links) =>
    `<div class="flex scope-links">${links.join(" ")}</div>`;
  if (relation === "multiple")
    return wrap(
      blocks
        .split(",")
        .map((p) => jump(key, lang, p, lang === "cn" ? "中" : "PT")),
    );
  const origin = jump(key, lang, context, t("引用依據", "Contexto"));
  if (relation === "volume") {
    const scan = byID.get(dst)?.[other === "pt" ? 2 : 1]?.[10];
    return wrap([
      origin,
      anchor(
        scan + "#page=" + page,
        t(`原刊第 ${printed} 頁`, `Boletim, p. ${printed}`),
      ),
      `<a href="#law/${e(dst)}?scan=${page}">${t("本機刊期", "Edição local")} · ${e(docTitle(dst))} ↗</a>`,
    ]);
  }
  const name = {
    amendment: t("被修改的文書", "Diploma alterado"),
    adoption: t("獲核准的文本", "Texto aprovado"),
    annex: t("附件", "Anexo"),
    point: t("編號項目", "Ponto numerado"),
    repeal: t("廢止註記", "Nota de revogação"),
    parallel: t("另一語文", "Outra língua"),
  }[relation];
  return wrap([
    origin,
    jump(
      dst,
      other,
      position,
      `${name} · ${e(docTitle(dst))} (${other === "cn" ? "中" : "PT"})`,
    ),
  ]);
}
function noteLinks(key, lang, pos, kind, obs) {
  if (kind === "absent" || kind === "ambiguous")
    return scopeLinks(key, lang, pos, obs);
  const article = kind === "paired_passage" && /^§([0-9A-Z-]+) · /.exec(obs);
  if (article)
    return `<a href="#law/${e(key)}?article=${article[1]}">${t("對讀", "Comparar")} ↘</a>`;
  const marker = kind === "link" && /^(\d+)→(\d+)$/.exec(obs);
  if (marker)
    return `<div class="flex"><a href="#basic/${marker[1]}">${t("文字所指", "Texto")} · ${marker[1]} ↗</a>
   <a href="#basic/${marker[2]}">${t("連結目標", "Ligação")} · ${marker[2]} ↗</a></div>`;
  const dst = kind === "historical" && /→ (\d+)$/.exec(obs);
  if (dst && byID.has(dst[1]))
    return `<a href="#law/${dst[1]}">${e(docTitle(dst[1]))} ↗</a>`;
  return "";
}
function observations(key) {
  const rows = REVIEW.filter((x) => x[0] === key);
  if (!rows.length) return "";
  const high = rows.some((x) =>
    ["link", "paired_passage", "adjacent", "ambiguous", "absent"].includes(
      x[3],
    ),
  );
  return `<details class="panel findings" ${high ? "open" : ""}><summary>${t("待覆核線索", "Indícios para revisão")} · ${fmt(rows.length)}</summary>
    <p class="muted">${t("機器抽取結果，請核對來源。雙語差異依次為中文及葡文各自獨有的值。", "Confira a fonte. As diferenças bilingues mostram os valores exclusivos em chinês e em português, respectivamente.")}</p>
    ${rows.some((x) => x[3] === "absent" || x[3] === "ambiguous") ? `<p class="note">${t("以下保留本篇的查找結果。連結供查閱上下文和可能的位置，不判定引用是否正確或條文是否生效。", "Mantém-se o resultado da pesquisa no texto principal. As ligações permitem consultar o contexto e possíveis destinos, sem decidir sobre a remissão ou a vigência.")}</p>` : ""}
    ${rows
      .map(
        ([k, lang, pos, kind, obs]) => `<div class="finding">
      <strong>${e(labels[kind]?.[+pt] || kind)}</strong>
      ${pos ? `<a class="tag" href="#law/${e(key)}?lang=${lang}&amp;pos=${pos}">${lang === "cn" ? "中" : "PT"} · ${pos} ↘</a>` : ""}
      <span>${e(obs)}</span> ${noteLinks(k, lang, pos, kind, obs)}</div>`,
      )
      .join("")}</details>`;
}
function showPeriods(params) {
  const day = Model.validDay(params.get("day"))
    ? params.get("day")
    : info.comparison_day;
  const names = {
    before: t("未到起日", "Antes do início"),
    inside: t("在區間內", "Dentro do intervalo"),
    after: t("已過末日", "Após o fim"),
  };
  const group = Object.hasOwn(names, params.get("range"))
    ? params.get("range")
    : "before";
  const buckets = { before: [], inside: [], after: [] };
  for (const r of catalogue) {
    const bounds = Model.period(r[4]?.[3]);
    if (bounds) buckets[Model.position(bounds, day)].push([r, ...bounds]);
  }
  const rows = buckets[group];
  const pages = Math.max(1, Math.ceil(rows.length / 20));
  const n = Math.max(1, Math.min(pages, parseInt(params.get("p"), 10) || 1));
  const link = (part, p = 1, at = day) =>
    `#research/periods?day=${at}&amp;range=${part}&amp;p=${p}`;
  const button = (p, label) =>
    p >= 1 && p <= pages
      ? `<a class="action" href="${link(group, p)}">${label}</a>`
      : "";
  main.innerHTML = page(
    t("「生效」標記列出哪段日期？", "Que período consta do LegisMac?"),
    `<p>${t(`搜法易有 ${fmt(stats.period_rows)} 個標記同時列出起日與末日。選一天，看看它落在各段日期的哪個位置。`, `Há ${fmt(stats.period_rows)} registos do LegisMac com data inicial e final no rótulo. Escolha um dia e compare-o com cada intervalo.`)}</p>
    <section class="panel stack">
    <form id="periodForm" class="flex">
     <label for="day">${t("比較日", "Dia de comparação")}</label>
     <input id="day" type="date" required min="0001-01-01" max="9999-12-31" value="${day}">
     <button class="primary">${t("比較", "Comparar")}</button>
     <a href="#research/periods">${t("重設為", "Repor")} ${info.comparison_day}</a>
    </form>
    <div class="period-groups">${Object.entries(names)
      .map(
        ([k, label]) =>
          `<a href="${link(k)}" ${group === k ? 'aria-current="true"' : ""}><strong>${fmt(buckets[k].length)}</strong>${label}</a>`,
      )
      .join("")}</div>
    <p class="muted">${t("包含起日和末日。只比較標記內的日期，未判定當日法律效力。部分生效的標記亦計入。", "Incluem-se os dois extremos e os rótulos de vigência parcial. Comparam-se apenas datas, sem determinar a vigência do diploma.")}</p>
    </section>
    <div class="group"><h2>${names[group]} · ${fmt(rows.length)}</h2><span class="tag">${day}</span></div>
    ${
      rows.length
        ? `<div class="list" id="period-list">${rows
            .slice((n - 1) * 20, n * 20)
            .map(
              ([r, a, b]) =>
                `<a class="row" href="#law/${e(r[0])}"><span class="tag">${e(groupsByState[r[5]][+pt])}</span><span><strong>${e(docTitle(r[0]))}</strong><span class="desc">${a} → ${b}</span></span><span class="arrow">↗</span></a>`,
            )
            .join("")}</div>`
        : `<p class="muted">${t("這一組沒有紀錄。", "Sem registos neste grupo.")}</p>`
    }
    ${pages > 1 ? `<div class="pager">${button(n - 1, t("← 上一頁", "← Anterior"))} ${n} / ${pages} ${button(n + 1, t("下一頁 →", "Seguinte →"))}</div>` : ""}`,
    "research",
  );
  $("#periodForm").onsubmit = (event) => {
    event.preventDefault();
    const value = $("#day").value;
    if (Model.validDay(value))
      location.hash = `research/periods?day=${value}&range=${group}`;
  };
}
function showCoverage(params) {
  const years = Object.keys(info.coverage).sort().reverse();
  const wanted = params.get("year");
  const year = years.includes(wanted) ? wanted : "";
  const selected = year
    ? info.coverage[year]
    : Object.values(info.coverage).reduce((total, r) => {
        for (const [key, n] of Object.entries(r))
          total[key] = (total[key] || 0) + n;
        return total;
      }, {});
  const types = [
    "parallel",
    "web",
    "pdf",
    "extract",
    "volume",
    "empty",
    "listing",
  ];
  const pairs = {
    official: t("同一官方編號", "Identificador oficial comum"),
    counterpart: t("從同期目錄補回", "Versão recuperada no sumário"),
    common_pdf: t("同一檔案及編號", "Mesmo PDF e número"),
    printed: t("按刊期及編號配對", "Edição e numeração"),
    cn_only: t("僅有中文紀錄", "Só registo chinês"),
    pt_only: t("僅有葡文紀錄", "Só registo português"),
  };
  const link = (format) =>
    "#home?" +
    new URLSearchParams({
      ...(year ? { year } : {}),
      ...(format ? { format } : {}),
    });
  const fraction = (key) => ((selected[key] || 0) * 100) / selected.records;
  const share = (key) => {
    const n = fraction(key);
    return n > 0 && n < 0.1
      ? t("&lt;0.1%", "&lt;0,1%")
      : n.toLocaleString(t("zh-Hant", "pt-PT"), { maximumFractionDigits: 1 }) +
          "%";
  };
  const paired = selected.records - selected.cn_only - selected.pt_only;
  const label = (y) =>
    y === "unknown" ? t("年份不詳", "Ano desconhecido") : y;
  main.innerHTML = page(
    t("目錄收錄範圍", "Cobertura do catálogo"),
    `
  <div class="group coverage-controls"><label for="coverage-year">${t("公報年份", "Ano do Boletim")}</label>
  <select id="coverage-year">${opt("", t("全部年份", "Todos os anos"), year)}${years.map((y) => opt(y, label(y), year)).join("")}</select>
  <a href="#research">${t("研究發現", "Estudos")} →</a></div>
  <div class="coverage">
  <section class="panel stack">
  <div class="group"><h2>${t("可查閱的來源", "Fontes disponíveis")}</h2>
  <a class="coverage-total" href="${link("")}">${t(`共 ${fmt(selected.records)} 項`, `${fmt(selected.records)} registos`)} ↗</a></div>
  <svg class="coverage-bar" viewBox="0 0 ${selected.records} 1" preserveAspectRatio="none" aria-hidden="true">${types.map((key, i) => `<rect data-source="${key}" x="${types.slice(0, i).reduce((sum, k) => sum + selected[k], 0)}" width="${selected[key]}" height="1" />`).join("")}</svg>
  <div class="coverage-list">${types
    .map((key) => {
      const cells = `<span class="dot" data-source="${key}"></span><span>${formats[key][+pt]}</span><strong>${fmt(selected[key])}</strong><small>${share(key)}</small>`;
      return selected[key]
        ? `<a href="${link(key)}" data-format="${key}">${cells}</a>`
        : `<div class="muted">${cells}</div>`;
    })
    .join("")}</div>
  <small>${t("每項只計一次。先看有沒有可抽取正文的網頁，再看文書 PDF、摘錄或整期連結。按來源查看清單。", "Cada registo conta uma vez. Dá-se prioridade às páginas com texto extraído, seguidas dos PDF individuais, extractos e edições completas. Escolha uma fonte para ver os registos.")}</small>
  </section>
  <section class="panel stack">
  <h2>${t("中葡目錄配對", "Correspondência entre catálogos")}</h2>
  <p class="coverage-summary">${t(`有 <strong>${fmt(paired)}</strong> 項可對照兩種語文的紀錄。`, `Há <strong>${fmt(paired)}</strong> registos associados nas duas línguas.`)}</p>
  <dl class="coverage-pairs">${Object.entries(pairs)
    .map(([key, s]) => `<div><dt>${s}</dt><dd>${fmt(selected[key])}</dd></div>`)
    .join("")}</dl>
  <small>${t("配對只表示可對照兩份紀錄。兩邊可能連到同一份葡文掃描。這裏不計另行收錄的《基本法》。", "A associação refere-se às fichas. Ambas podem apontar para uma só digitalização em português. A Lei Básica, recolhida separadamente, fica fora desta contagem.")}</small>
  <a href="../results/coverage.tsv" download>${t("下載各年份統計", "Descarregar dados por ano")} · TSV ↓</a>
  </section></div>`,
  );
  $("#coverage-year").onchange = (ev) => {
    location.hash =
      "research/coverage" + (ev.target.value ? "?year=" + ev.target.value : "");
  };
}

function research(params) {
  const studies = [
    [
      "law/34815",
      t(
        "九筆分期，為何相差一千元？",
        "Nove parcelas e mil patacas de diferença",
      ),
      t(
        "原刊中葡總額相同。用整數逐筆相加，對照兩欄的 2016 年分期。",
        "O total declarado coincide nas duas línguas. Some cada coluna e compare os valores de 2016.",
      ),
    ],
    [
      "law/45420?item=5",
      t("一月一日，還是一月三日？", "Um ou três de Janeiro?"),
      t(
        "同一行兩個日期。由第 27/2024 號法律附件四第 5 項，追溯至 1994 年的中葡公報。",
        "A linha 5 do anexo IV à Lei n.º 27/2024 contém duas datas. Compare as duas colunas com o Boletim de 1994.",
      ),
    ],
    [
      "law/3574?lang=pt&pos=1",
      t("同一命令，55/78 還是 58/78？", "O mesmo decreto, 55/78 ou 58/78?"),
      t(
        "原刊、網頁標題及後來的目錄摘要有兩種編號。追查更正紀錄及命令刊登的批示。",
        "Dois números no Boletim, na página electrónica e num sumário posterior. Consulte a rectificação e a ordem de publicação.",
      ),
    ],
    [
      "law/2390?article=20",
      t("簽名的是登記卡，還是登記冊？", "Assina-se o verbete ou o caderno?"),
      t(
        "1976 年的選民登記法令指向兩個不同條號。對讀條文，再看公報附載的卡片樣本。",
        "Duas remissões diferentes em 1976. Compare os artigos e consulte o modelo de verbete publicado no Boletim.",
      ),
    ],
    [
      "law/3220?lang=cn&pos=31",
      t("查不到第五條？", "Onde está o artigo 5.º?"),
      t(
        "中文網頁有一行以「銷五條」開頭。對照葡文原刊第 662 頁的兩欄，看看第十一條引用了哪三項。",
        "A epígrafe chinesa começa por «銷五條». Compare as duas colunas da página 662 e as três alíneas citadas no artigo 11.º.",
      ),
    ],
    [
      "law/3455",
      t(
        "1978 年的引用，可以用 1981 年的條文核對嗎？",
        "Pode ler-se uma remissão de 1978 com o texto de 1981?",
      ),
      t(
        "四份公報記錄了第 136 條與第 143 條先後的變化。",
        "Quatro edições do Boletim mostram as alterações aos artigos 136.º e 143.º.",
      ),
    ],
    [
      "law/18364",
      t(
        "為甚麼第五份決定的連結打開了公告首頁？",
        "Porque é que o quinto texto abre a ficha do aviso?",
      ),
      t(
        "從 #5 追到 #A5，核對公告、前後兩份決定和中葡兩個起始頁。",
        "Siga a ligação de #5 a #A5 e compare as decisões vizinhas e as páginas iniciais nas duas línguas.",
      ),
    ],
    [
      "law/13219",
      t("8-D194 裏的 1 是斜線嗎？", "8-D194 ou 8-D/94?"),
      t(
        "對照葡文網頁和 1995 年原刊第 561 頁，查看同次刊登的兩份批示。",
        "Compare a página em português com a página 561 do Boletim de 1995 e leia os dois despachos publicados em conjunto.",
      ),
    ],
    [
      "law/5770",
      t("「第xxx號法律」指哪一份？", "Que lei está por trás de «xxx»?"),
      t(
        "從搜法易的標記和註記，找到第 11/2017 號法律附件一第 374 項及其原刊。",
        "Siga a nota do LegisMac até ao n.º 374 do anexo I à Lei n.º 11/2017 e à página impressa.",
      ),
    ],
    [
      "law/28543",
      t(
        "數字和大寫都吻合，金額仍有差異",
        "Algarismos e palavras coincidem em cada coluna",
      ),
      t(
        "同一款的中文及葡文金額相差 2,000 澳門元。看原刊兩種文字。",
        "O montante varia em 2 000 patacas entre as duas línguas. Confira a página original.",
      ),
    ],
    [
      "law/29696",
      t("互換的兩筆常設基金", "Duas verbas trocadas na página"),
      t(
        "兩份批示的網頁出現差異。原刊的機關及金額可用來查明原因。",
        "Duas divergências na página em linha. Compare os destinatários e os montantes com a publicação original.",
      ),
    ],
    [
      "law/20250",
      t("第二條有第二款嗎？", "O artigo 2.º tem um n.º 2?"),
      t(
        "澳門與柬埔寨的航班協定有兩處引用的條號不同。逐條對照原刊的中文、葡文和英文。",
        "Duas remissões diferem no acordo aéreo com o Camboja. Confira os textos chinês, português e inglês no Boletim.",
      ),
    ],
    [
      "law/17332",
      t(
        "第 11 條和附則 4，還是附則 4 第 11 點？",
        "N.º 11 e apêndice 4 ou n.º 11 do apêndice 4?",
      ),
      t(
        "兩種文字的數字和次序都相同。對照 1999 年空中航行規章，看兩個位置分別談甚麼。",
        "A ordem dos números coincide nas duas línguas. Compare os destinos no regulamento de navegação aérea de 1999.",
      ),
    ],
    [
      "law/41847",
      t(
        "兩個「條」字連在一起，原刊怎樣寫？",
        "Duas referências seguidas. Que diz o original?",
      ),
      t(
        "五份文書逐頁對照。網頁可能少了一個字，原刊也可能已經印了兩個「條」字。",
        "Compare cinco diplomas. Em alguns falta um carácter em linha. Noutro a sequência já aparece no Boletim.",
      ),
    ],
    [
      "research?kind=absent",
      t(
        "本篇查無條號，可以到哪裏覆核？",
        "Onde procurar um artigo que não consta do texto principal?",
      ),
      t(
        "由修訂條文回到被修改的文書，或沿引用找到附件、廢止註記和原刊頁碼。",
        "Siga as remissões para o diploma alterado, os anexos, as notas de revogação e as páginas do Boletim.",
      ),
    ],
    [
      "law/19401",
      t("同一頁有兩個第四條", "Dois artigos 4.º na mesma página"),
      t(
        "第 3/2001 號法律及其核准的選舉法各有第四條。比較「不得兼任」和「無投票資格」兩個標題。",
        "A Lei n.º 3/2001 e a lei eleitoral por ela aprovada têm ambas um artigo 4.º. Compare os dois títulos.",
      ),
    ],
    [
      "law/17551",
      t("證明措施，還是債務編號？", "Provas ou numeração de dívidas?"),
      t(
        "《民事訴訟法典》第 986 條兩個版本引用了不同的第二款。兩個條號都能找到，看看原刊寫了甚麼。",
        "No artigo 986.º do Código de Processo Civil, as duas versões indicam o n.º 2 de artigos diferentes. Veja as páginas originais.",
      ),
    ],
    [
      "law/17210",
      t("第 1337 條去了哪裏？", "O que aconteceu ao artigo 1337.º?"),
      t(
        "三組廢止註記共列 45 個號碼。為何中間單獨列出一條？對照 2017 及 2022 年兩份法律。",
        "As três notas de revogação abrangem 45 números. Um artigo intermédio está separado. Compare as leis de 2017 e 2022.",
      ),
    ],
    [
      "law/20126",
      t("第 75 號批示在公報哪一組？", "Em que série foi publicado o n.º 75?"),
      t(
        "中葡目錄同指向第二組，目的地只見第 74 號。核對兩組目錄及第 2364 頁。",
        "Os registos apontam para a II Série e a página contém só o n.º 74. Consulte os dois sumários e a página 2364.",
      ),
    ],
    [
      "law/28258",
      t("寫着 64，連結卻指向 65", "O texto diz 64, a ligação aponta para 65"),
      t(
        "2009 年第 26 期的四份批示有同一處連結差異。兩個條號都存在，單查目標存在與否無法辨識。",
        "Em quatro despachos de 2009, os dois destinos existem. Só o confronto com o texto revela a diferença.",
      ),
    ],
    [
      "law/32628",
      t("上市公司與交易所的定義", "Duas definições que se cruzam"),
      t(
        "兩個定義互相提到對方，其中一處是為了防範冒充。圖中的環路有甚麼意義？",
        "As duas definições remetem uma para a outra. Uma das menções serve para evitar falsas identificações.",
      ),
    ],
    [
      "law/45419",
      t("日期相差十五年？", "Datas com quinze anos de diferença?"),
      t(
        "第 26/2024 號法律的附件收錄多份舊法。要比對日期，先辨認每一條屬於哪份法規。",
        "A Lei n.º 26/2024 reproduz diplomas anteriores. Antes de comparar datas, identifique o diploma de cada artigo.",
      ),
    ],
    [
      "lab/wage",
      t(
        "工時不同，平均方法會改變結果嗎？",
        "Que diferença faz o peso de cada mês?",
      ),
      t(
        "按實際生產結果計薪時，三個月的總報酬除以總工時，與直接平均三個月的時薪可得相反結論。",
        "Na remuneração à peça, a média ponderada pelas horas e a média simples podem dar conclusões opostas.",
      ),
    ],
    [
      "law/print-8f5ce124dceadfa1",
      t("第 15 號批示在哪一頁？", "Em que página começa o despacho n.º 15?"),
      t(
        "1999 年第 33 期葡文目錄有三個連結都指向第 14 號批示。中文目錄連到下一頁，可見三份批示的標題。",
        "Três ligações do sumário em português do n.º 33 de 1999 levam ao despacho n.º 14. O sumário em chinês permite ver os três títulos na página seguinte.",
      ),
    ],
    [
      "law/31274",
      t("第 327 號連到第 326 號", "O número 327 aponta para o 326"),
      t(
        "2011 年第 43 期葡文公報目錄的連結指向上一份批示。點入對照目錄、原連結與頁內標題。",
        "O sumário em português do Boletim n.º 43 de 2011 aponta para o despacho anterior. Compare o sumário com o título na página.",
      ),
    ],
    [
      "law/36600",
      t("同名的更正，怎樣分辨？", "Duas rectificações com o mesmo título"),
      t(
        "第 36 期葡文目錄連到第 28 期的更正。對照刊登日期、原刊頁碼和所更正的批示編號。",
        "O sumário do n.º 36 remete para a rectificação do n.º 28. Compare as datas, as páginas e os números dos despachos rectificados.",
      ),
    ],
    [
      "research/periods",
      t(
        "寫着生效，就包含今天嗎？",
        "O período marcado abrange o dia escolhido?",
      ),
      t(
        "選一日，比較它與搜法易標記的起止日期。查看哪些未到起日，哪些已過末日。",
        "Escolha um dia e compare-o com os intervalos indicados no LegisMac. Consulte os registos de cada grupo.",
      ),
    ],
    [
      "law/47225",
      t("公布當日就生效？", "Em vigor logo na publicação?"),
      t(
        "第 17/2026 號法律於 2026 年 11 月公布。第 64 條中葡文本均列出 2027 年 6 月 1 日為生效日期。",
        "A Lei n.º 17/2026 foi publicada em Novembro de 2026. O artigo 64.º em ambas as línguas indica 1 de Junho de 2027.",
      ),
    ],
    [
      "basic/c10",
      t("人數增加，比例下降", "Mais assinaturas, menor proporção"),
      t(
        "附件一原文的 50／300，改為 2012 年修正案的 66／400。每名委員只提名一人，兩個版本按人數計都最多容納六組達標提名。",
        "O mínimo passou de 50 em 300 para 66 em 400 na alteração de 2012. Com uma única nomeação por membro, há um máximo aritmético de seis candidaturas em ambos os textos.",
      ),
    ],
    [
      "basic/c11",
      t("剛好 17 人出席", "Exactamente 17 presentes"),
      t(
        "按附件二修正案的 33 席計，剛達法定人數時，少一票便未達一般通過門檻。",
        "Para os 33 lugares da alteração ao Anexo II, no quórum mínimo são precisos todos os 17 votos favoráveis.",
      ),
    ],
    [
      "basic/81",
      t("第五次缺席就自動失去資格？", "Perda automática do mandato?"),
      t(
        "第 81 條第（三）項的次數只是部分條件，還要考慮主席同意、合理解釋及立法會決定。",
        "O número de faltas não basta. Importam a anuência do presidente, a justificação e a decisão da Assembleia.",
      ),
    ],
    [
      "basic/77",
      t("一半出席，全票仍不足？", "Unanimidade sem maioria?"),
      t(
        "假設共有 32 人，16 人出席，全體出席者贊成仍未超過全體議員的一半。",
        "Num exemplo hipotético com 16 de 32 deputados presentes, 16 votos não excedem metade do total.",
      ),
    ],
    [
      "law/45888",
      t("相同提述，不同連結", "Mesmas remissões, ligações distintas"),
      t(
        "第 7/2025 號法律重公布的文本同時提及基本法第 50、64 條。中、葡頁面分別連到其中一條。",
        "No texto republicado pela Lei n.º 7/2025, as duas línguas mencionam os artigos 50.º e 64.º, mas ligam a artigos diferentes.",
      ),
    ],
    [
      "law/24098",
      t("第二條在哪一份文書？", "Onde está o artigo 2.º?"),
      t(
        "第 73/2005 號批示只重列兩條。其餘四個條號可在第 55/2004 號批示核准的規章中找到。",
        "O Despacho n.º 73/2005 reproduz dois artigos. Quatro outros números citados encontram-se no regulamento aprovado pelo Despacho n.º 55/2004.",
      ),
    ],
    [
      "law/46531",
      t("第 130 條藏在哪裏？", "Onde está o artigo 130.º?"),
      t(
        "第 5/2026 號法律只有 50 條。第 46 條內的第 130 條屬於正在修改的第 8/2021 號法律。",
        "A Lei n.º 5/2026 tem 50 artigos. O artigo 130.º citado no artigo 46.º pertence à Lei n.º 8/2021.",
      ),
    ],
  ];
  main.innerHTML = page(
    t("研究發現", "Estudos"),
    `
  <div class="cards">${studies.map(([href, title, p], i) => `<a class="panel" href="#${href}"><small>${String(i + 1).padStart(2, "0")}</small><h3>${title} ↗</h3><p>${p}</p></a>`).join("")}</div>
  <h2>${t("核查範圍", "Âmbito da análise")}</h2>
  <div class="flex">${info.coverage ? `<a href="#research/coverage">${t("按年份查看收錄範圍", "Ver cobertura por ano")} →</a>` : ""}<a href="#home?format=scans">${t("按已核對的原刊頁碼查找", "Pesquisar por página impressa conferida")} →</a>
  <a href="#home?format=reading">${t(`離線選讀 · ${fmt(stats.reading_records || 0)} 份文書`, `Textos incluídos · ${fmt(stats.reading_records || 0)} diplomas`)} →</a></div>
  <div class="panel stack"><p>${t(`中、葡目錄分別有 ${fmt(info.lists.cn)} 及 ${fmt(info.lists.pt)} 筆，另收錄基本法。已取得 ${fmt(stats.stored)} 筆版本的原始文件，當中 ${fmt(stats.with_blocks)} 筆抽取到文字。共識別 ${fmt(stats.mentions)} 次條號提述和 ${fmt(stats.explicit)} 個指定類型連結。`, `Listas com ${fmt(info.lists.cn)} e ${fmt(info.lists.pt)} registos, mais a Lei Básica. ${fmt(stats.stored)} versões com ficheiro e ${fmt(stats.with_blocks)} com blocos de texto. ${fmt(stats.mentions)} remissões textuais e ${fmt(stats.explicit)} ligações seleccionadas.`)}</p>
  <p>${t(`逐一查找 ${fmt(stats.lookups_self || 0)} 次明示本法提述和 ${fmt(stats.lookups_BL || 0)} 條基本法連結。兩種語文都能唯一定位的文書與目標條號組合有 ${fmt(stats.paired_addresses || 0)} 組。找到位置無法單獨確認法律效力。`, `Foram procuradas ${fmt(stats.lookups_self || 0)} remissões explícitas dentro do diploma e ${fmt(stats.lookups_BL || 0)} ligações à Lei Básica. Em ${fmt(stats.paired_addresses || 0)} combinações de diploma, âmbito e artigo, há um único destino nas duas línguas. A localização não confirma a vigência.`)}</p>
  ${stats.paired_counterpart ? `<p>${t(`另從同期公報補回 ${fmt(stats.paired_counterpart)} 個缺少目錄行的語文版本。這些版本計入原文核查，沒有加入原始目錄行數。`, `Dos mesmos números do Boletim recuperaram-se ${fmt(stats.paired_counterpart)} versões ausentes das listas. Entram na análise dos textos e ficam fora da contagem de linhas das listas.`)}</p>` : ""}
  ${stats.overlap_cn || stats.overlap_pt ? `<p>${t(`相鄰分頁重覆列出相同編號及摘要的紀錄，中文 ${fmt(stats.overlap_cn || 0)} 行、葡文 ${fmt(stats.overlap_pt || 0)} 行。原行已保存，閱讀器只顯示一次。`, `Linhas repetidas na passagem de página com o mesmo número e resumo. Foram registadas ${fmt(stats.overlap_cn || 0)} em chinês e ${fmt(stats.overlap_pt || 0)} em português. As linhas foram preservadas. O leitor mostra cada registo uma vez.`)}</p>` : ""}
  <p>${info.roundtrip ? t(`Lean 已逐一還原並核對 ${fmt(info.roundtrip.files)} 份檔案，包含目錄及公報索引頁。`, `O Lean reconstituiu ${fmt(info.roundtrip.files)} ficheiros, incluindo índices e sumários.`) : t("全文還原核查尚未完成。", "Verificação integral pendente.")}</p></div>
  <div class="group"><h2>${t("待覆核線索", "Indícios para revisão")}</h2><select id="filter" aria-label="${t("類別", "Categoria")}">${Object.keys(
    labels,
  )
    .filter((k) => info.indicators[k])
    .map((k) =>
      opt(
        k,
        labels[k][+pt] + " · " + fmt(info.indicators[k]),
        params.get("kind"),
      ),
    )
    .join("")}</select></div>
  <p class="note">${t("這些是機器比對線索，可能來自翻譯、排版、修訂引文或抽取限制。雙語欄按中文 / 葡文列出各自獨有的值。", "Indícios automáticos sujeitos a diferenças de redacção, alterações e limites de extracção. Valores exclusivos na ordem chinês / português.")}</p>
  <div class="list" id="leads"></div><div class="pager" id="reviewPager"></div>`,
  );
  const filter = $("#filter");
  filter.onchange = () => (location.hash = "research?kind=" + filter.value);
  const data = REVIEW.filter((x) => x[3] === filter.value);
  const pages = Math.max(1, Math.ceil(data.length / 20));
  const num = Math.min(pages, Math.max(1, parseInt(params.get("p")) || 1));
  $("#leads").innerHTML = data
    .slice((num - 1) * 20, num * 20)
    .map(
      ([key, lang, pos, kind, obs]) =>
        `<a class="row" href="#law/${e(key)}?lang=${lang}&amp;pos=${pos}"><span class="tag">${e(key)}</span><span><strong>${e(docTitle(key))}</strong><span class="desc">${lang === "both" ? "中 / PT" : lang === "cn" ? "中" : "PT"} · ${e(obs)}</span></span><span class="arrow">→</span></a>`,
    )
    .join("");
  const button = (n, label) =>
    n > 0 && n <= pages
      ? `<a class="action" href="#research?kind=${filter.value}&amp;p=${n}">${label}</a>`
      : "";
  $("#reviewPager").innerHTML =
    button(num - 1, t("← 上一頁", "← Anterior")) +
    num +
    " / " +
    pages +
    button(num + 1, t("下一頁 →", "Seguinte →"));
}
function missing() {
  main.innerHTML = page(t("找不到紀錄", "Registo não encontrado"), "");
}
const lookup = new Map();
function route() {
  revision++;
  const [hash, query] = location.hash.slice(1).split("?");
  const [view = "home", id] = hash.split("/");
  if (view === "content") return main.focus();
  nav(view || "home");
  const params = new URLSearchParams(query);
  if (view === "basic") basic(id);
  else if (view === "lab") lab();
  else if (view === "law") law(id, params);
  else if (view === "research" && id === "coverage" && info.coverage)
    showCoverage(params);
  else if (view === "research" && id === "periods") showPeriods(params);
  else if (view === "research") research(params);
  else home(params);
  document.title =
    ($("h1")?.textContent || "澳門法例") + " · Macau Law in Lean";
  main.focus({ preventScroll: true });
  window.scrollTo(0, 0);
  if (view === "lab") wageLab(id === "wage");
  if (view === "research" && !id && params.has("kind"))
    $("#filter").scrollIntoView({ block: "start" });
}
async function start() {
  catalogue = await unpack(CATALOGUE);
  const order = (r) => {
    const [n, line] = (r[1] || r[2])?.[8]?.[0] || [Number.MAX_SAFE_INTEGER, 0];
    return n * 100 + line;
  };
  catalogue.sort((a, b) => order(a) - order(b));
  byID = new Map(catalogue.map((r) => [r[0], r]));
  const codes = {
    法律: "lei",
    法令: "dl",
    行政法規: "rega",
    行政命令: "orde",
    行政長官批示: "despce",
    行政長官公告: "avce",
  };
  for (const r of catalogue) {
    const host = byID.get(r[1]?.[11]?.parent || r[2]?.[11]?.parent);
    if (host) (host.items ??= []).push(r);
    r.kind = kind(r);
    r.format = sourceFormat(r);
    r.year =
      (r[1]?.[2] + " " + r[2]?.[2]).match(
        /(?:18|19|20)\d{2}(?=\/\d{2}\/\d{2})/,
      )?.[0] ||
      r[4]?.[2]?.slice(0, 4) ||
      (r[0] === "BL" ? "" : "unknown");
    const locations = [r[1], r[2]].flatMap((entry, i) =>
      (entry?.[8] || []).map(
        ([n, line]) => `${i === 0 ? "cn" : "pt"}${n}-${line}`,
      ),
    );
    const terms = [r[0], r[1]?.[1], r[2]?.[1], ...locations];
    for (const entry of [r[1], r[2]]) {
      const s = entry?.[11];
      const mark = s?.parent || acceptedScan(s) ? s : s?.start;
      if (!mark) continue;
      terms.push(mark.heading, mark.printed);
      r.printMarks ??= [];
      if (
        !r.printMarks.some(
          (m) =>
            m.printed === mark.printed &&
            (mark.printed !== "-" || mark.page === m.page),
        )
      )
        r.printMarks.push(mark);
    }
    r.search = Model.fold(terms.join("|"));
    const m = r[1]?.[0].match(/^第(\d+)\/(\d+)(?:\/M)?號(.+)$/);
    if (m && Object.hasOwn(codes, m[3])) {
      const key = codes[m[3]] + "-" + Number(m[1]) + "-" + m[2];
      lookup.set(key, lookup.has(key) ? null : "#law/" + r[0]);
    }
  }
  // Items can share a printed page. Use the source order to break ties.
  for (const host of catalogue) {
    host.items?.sort(
      (a, b) =>
        (a[1]?.[11]?.page || a[2][11].page) -
          (b[1]?.[11]?.page || b[2][11].page) || Number(a[0]) - Number(b[0]),
    );
  }
  $("#lang").onclick = () => {
    pt = !pt;
    route();
  };
  window.addEventListener("hashchange", route);
  route();
}
start().catch((err) => {
  main.textContent =
    "無法載入離線索引 · Erro ao carregar o índice · " + err.message;
  console.error(err);
});
