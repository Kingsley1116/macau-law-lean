# 澳門法例研究 · 公眾網頁版

[Português](#português) · [研究報告](../REPORT.md) · [原始資料的核查方法](../docs/REPRODUCE.md)

網站提供繁體中文及葡文。31 篇個案可按分類或關鍵字搜尋，其中 3 篇設有互動試算。每篇都交代原文、核對方法和推論限制。這是獨立研究，歷史文書和數學例子不代表對個案的法律意見。

## 在本機開啟

從完整 Git 專案的根目錄開始，使用 [`.node-version`](.node-version) 指定的 Node.js 24.24.0 或 [`package.json`](package.json) 支援的版本。已收錄建置所需的研究資料，毋須重新下載公報、安裝 Lean 或登入 Cloudflare。

```sh
cd web
npm ci
npm run verify
npm run preview -- --host 127.0.0.1 --port 4182 --strictPort
```

打開 [繁中首頁](http://127.0.0.1:4182/) 或 [葡文首頁](http://127.0.0.1:4182/pt/)。`npm run verify` 會執行型別檢查、建置、測試及 `cf deploy --prebuilt --dry-run`，不會發佈。只需預覽時，可用 `npm run build` 代替 `npm run verify`。

如果系統版本偏舊，亦可在 `web/` 暫時開啟指定版本的命令列環境，然後由 `npm ci` 一步繼續。輸入 `exit` 即可退出。

```sh
npm exec --yes --package=node@24.24.0 -- sh
```

如 npm 的預設快取不可寫，可先執行 `export npm_config_cache="$PWD/../.cache/web-npm"`。編輯前端時可用 `npm run dev`，修改內容或產生頁面的程式後重新啟動即可。正式預覽使用建置好的 Worker。

## 發佈至 Cloudflare Workers

在 `web/` 操作。請先檢查 [`cloudflare.config.ts`](cloudflare.config.ts) 內的 Worker 名稱 `macau-law-lean` 和要使用的帳戶。如帳戶有同名 Worker，正式部署會更新該服務。

```sh
npx cf auth login
npm run deploy
```

已登入時可省略第一行。`npm run deploy` 會重新建置並正式發佈。設定只用 Workers Static Assets 的 `ASSETS` 綁定，無需資料庫、機密變數或預先填入域名。Worker 按請求的 origin 產生 canonical、替代語言、分享圖和網站地圖網址。網站應掛在域名根目錄。GitHub 的檢查流程只做模擬部署。

### 已建置的 ZIP

如手上已有 `macau-law-worker-*.zip`，解壓後進入含有 `DEPLOY.md` 和隱藏目錄 `.cloudflare/output/v1/` 的資料夾，跟隨 [發佈說明](DEPLOY.md)。要自行打包，可在 `npm run verify` 通過後於 `web/` 執行 `python3 scripts/package_worker.py`，壓縮檔會寫入專案的 `.cache/`。

## 內容和導覽

| 路徑 | 內容 |
| --- | --- |
| `/`、`/pt/` | 中葡首頁及研究規模 |
| `/findings/` | 31 篇研究發現，搜尋和分類可透過網址分享 |
| `/findings/thousand-patacas/` | 核對九筆分期，按整數分計算 |
| `/findings/hourly-pay/` | 2026 年 7 月的兩個計件報酬例子，按未經四捨五入的數值比較 |
| `/findings/nominations/` | 對照附件一原文和 2012 年修正案的提名人數 |
| `/basic-law/` | 145 條正文、序言、附件及修正案，共 151 項 |
| `/sources/` | 140 筆附正文的選讀及 4 筆額外公報資料 |
| `/sources/17551/?article=986` | 直接定位《民事訴訟法典》兩種語文的第 986 條 |
| `/methodology/` | 資料範圍、Lean 核查的含義、報告及重現方法 |
| `/sitemap.xml`、`/robots.txt` | 供搜尋引擎使用 |

上述內容路徑都可加上 `/pt` 前綴。沒有 JavaScript 時仍可閱讀全部研究文章、《基本法》和公報連結。長篇選讀先顯示前 40 段，啟用 JavaScript 後才按文書載入全文，每次顯示 60 段。試算只在瀏覽器內進行。搜尋及原文位置會記錄在網址中，分享前可先清除搜尋。

## 資料及測試

- [`content/`](content/) 的繁中、葡文內容按個案編號配對。更新時保留已分享的網址代號，並核對原刊頁碼、定位及限制。分享圖字型為子集，新標題需確認所用字形齊備。
- [`scripts/data.ts`](scripts/data.ts) 依 [`results/release.json`](../results/release.json) 核對基本法、目錄、選讀及確認表的雜湊，解析精確定位，並讀取 [Lean 模型](../MacauLaw) 和 [運算規則](../site/model.js)。正式建置不使用 `site/local/` 或研究快取。
- `npm test` 會建置並測試文書定位、試算邊界、頁內連結、64 張分享圖、首頁大小及本機 Workers 路由。`npm run dry-run` 只建置及模擬部署。
- 使用 Python Playwright 和已安裝的 Chrome，可在預覽啟動後另開終端，於 `web/` 執行 `python3 tests/browser.py`。若另外安裝了 Playwright 的 WebKit 和 Firefox，可加上 `--engines chrome,webkit,firefox`。預設檢查 1360、390、320 像素、停用 JavaScript、載入失敗後重試等情況。
- 字型來自 Noto Serif TC 和 Newsreader，授權文件隨 [`art/`](art/) 一併提供。澳門地標和專題插畫為本版生成，作為說明用途。

## Português

O portal apresenta 31 estudos, três experiências interactivas, 151 secções da Lei Básica e 144 registos do Boletim, dos quais 140 incluem texto. A investigação é independente. Para um caso concreto, confirme a versão aplicável na fonte oficial e procure aconselhamento profissional.

Na raiz do repositório completo, use Node.js 24.24.0 e execute os comandos seguintes.

```sh
cd web
npm ci
npm run verify
npm run preview -- --host 127.0.0.1 --port 4182 --strictPort
```

Abra a [página em português](http://127.0.0.1:4182/pt/), os [estudos](http://127.0.0.1:4182/pt/findings/) ou a [Lei Básica](http://127.0.0.1:4182/pt/basic-law/). A verificação simula a publicação sem alterar o serviço. Os cálculos são locais. As palavras pesquisadas e as posições de leitura podem constar do endereço partilhado.

Para publicar, confirme a conta e o nome do Worker em [`cloudflare.config.ts`](cloudflare.config.ts). Em `web/`, execute `npx cf auth login` se necessário, seguido de `npm run deploy`. Este último comando publica o sítio e substitui uma versão anterior com o mesmo nome. Se já tiver o pacote compilado, consulte [DEPLOY.md](DEPLOY.md).
