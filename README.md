# 澳門法例形式化研究 · Macau Law in Lean

[Português](README.pt.md) · [公眾網頁版](web/README.md) · [研究報告](REPORT.md) · [離線閱讀器](site/index.html) · [核查紀錄](results/release.json) · [重現方法](docs/REPRODUCE.md)

[公眾網頁版](web/README.md)以繁體中文和葡文介紹 31 個研究發現。讀者可以逐筆核對分期款項、試算時薪和提名比例，再跳到《基本法》或公報文書對讀。網頁可在本機預覽，也可部署到 Cloudflare Workers。

**第二條只有一段，第四條為甚麼引用它的第二款？**

[澳門與柬埔寨的航班協定](site/index.html#law/20250)第四條第四款，中文引用第二條第二款，葡文和英文則引用第三條第二款。翻看[公報原刊](https://images.bo.dsaj.gov.mo/bo/i/2002/03/avce-2-2002.pdf#page=3)，第三條確有編號第二款。同一協定還有另一處，兩個被引用的條號都存在，單靠查找缺號就會漏掉。[對讀六段原文及協定的解釋條款](REPORT.md#air)。

**債務編號，還是提出證據？** 《民事訴訟法典》第 986 條第 3 款，在中文指向第 982 條，在葡文指向第 981 條。兩條都有第二款。[對照網頁和 1999 年原刊](REPORT.md#procedure)。

**九筆分期，為甚麼相差一千元？** 第 200/2014 號行政長官批示列明相同總額，但兩欄加總不同。[打開逐筆對照表](site/index.html#law/34815)或[查看算術證明的假設](REPORT.md#payments)。

**提名人數由 50 增加至 66，比例為甚麼反而下降？**

《澳門基本法》附件一原文以 300 人組成選舉委員會，2012 年修正案列出 400 人。比較兩個版本，50/300 大於 66/400。假設每位委員只提名一人，兩個版本在算術上均最多容納六組達標提名。可查看[原文和修正案](https://bo.dsaj.gov.mo/bo/i/1999/leibasicacn/default.asp#an1)及 [Lean 證明](MacauLaw/Annex.lean)。

本專案參考 [Hong Kong Law in Lean](https://github.com/reowszer/hong-kong-law-lean) 的核查方法，獨立實作澳門公報的中葡文處理器和法律模型。目錄涵蓋回歸前後文書，包括法律、法令、行政法規、批示、公告和歷史紀錄。每項紀錄的現行效力須另行核實。

## 2026 年 12 月核查結果

兩份官方目錄各有 46,121 行，最早刊登日期為 1872 年 4 月 15 日，最晚為 2026 年 12 月 9 日。以下數字描述這份快照。按語文、年份及取得方式拆分，見[收錄範圍](site/index.html#research/coverage)。

| 核查項目 | 結果 | 依據 |
|---|---:|---|
| 公報目錄紀錄 | **46,206** | [原目錄行與去重對照](results/listing.tsv.gz) |
| 有中、葡兩邊目錄資料的紀錄 | 46,033 | [按年及配對方法](results/coverage.tsv) |
| 中葡網頁均有可讀正文 | **30,351** | [逐筆來源及抽取方式](data/editions.tsv.gz) |
| 由 Lean 還原並逐位元組比對的快照檔案 | **123,009 / 123,009** | [原檔、長度、原檔與模組 SHA-256](results/roundtrip.tsv) |
| 按內容去重的檔案及位元組 | 122,991 份，32,720,644,894 位元組 | [核查紀錄](results/release.json) |
| Lean 核查的結構節點 | 787,203 | [條文樹](results/trees.tsv.gz) |
| 明示本法提述及《基本法》連結查找 | 52,450 次 | [逐次結果](results/addresses.tsv.gz) |
| 中葡兩邊均可唯一定位的文書與目標條號組合 | 25,764 組 | [查不到或有多個位置的 53 次查找](results/lookup-review.tsv) |

**哪些可以讀到原文？** 另有 1,179 筆只有一種語文的網頁正文、10,797 筆以單篇 PDF 查閱、5 筆有摘錄、1,805 筆可翻閱整期公報、2,069 筆只有目錄資料。目錄配對不保證有兩份譯文。百分之百還原只適用於已保存的檔案，包含目錄頁及搜法易資料卡。公報網站未能取得的原件不在分母內。

《基本法》另計一筆，全文及其 145 條、220 條選定規則隨專案保存。連同《基本法》，可雙語對讀的網頁文字共 30,352 筆。沒有完整快照也可離線搜尋 [140 筆選讀](site/index.html#home?format=reading)，包括[選民登記卡的兩個條號](REPORT.md#verbete)、[55/78 與 58/78 的更正](REPORT.md#collision)及[連結錯頁的公報](REPORT.md#issue-scans)。

## 本機使用

直接開啟 [site/index.html](site/index.html)。無需啟動伺服器。建議使用支援 DecompressionStream 的近期瀏覽器。

**離線文字版 ZIP** 請先解壓整個資料夾。開啟同一個入口，勾選「搜尋本機全文」即可搜尋所有已抽取文字，毋須安裝 Lean。只有掃描圖片或目錄的紀錄仍可按標題及摘要查找。PDF 留在原機，文字版的原刊連結需要網絡。[製作文字版](docs/REPRODUCE.md#reader-zip)。

- 在法例目錄以編號、中葡名稱或關鍵字搜尋，按年份、文書類型、來源及搜法易狀況篩選。選[中葡網頁](site/index.html#home?format=parallel)可只看兩種語文都能抽取網頁文字的紀錄。只有 PDF 提示或註明沒有中文版的空頁不列入。[文書 PDF](site/index.html#home?format=pdf)、[批示摘錄](site/index.html#home?format=extract)、[整份公報或副刊](site/index.html#home?format=volume)及[僅有目錄](site/index.html#home?format=listing)另列。
- [逐年查看收錄範圍](site/index.html#research/coverage)，按來源數字回到該年清單。也可[按印刷頁碼查找](site/index.html#home?format=scans&q=4208)經核對的原刊位置。
- [逐條對讀《基本法》](site/index.html#basic/46)，切換規則的事實前提。未推出結論時，仍可能有其他適用規則。
- [測試表決及任職條件](site/index.html#lab)，或[查閱研究樣本](site/index.html#research)。
- 在[離線選讀](site/index.html#home?format=reading)勾選「搜尋本機全文」，可以在 Git 隨附的研究案例中搜尋。點進文書可對讀兩種語文及跳到引用位置。搜尋其餘文書的文字需要文字版 ZIP 或自行生成的 `site/local/`。只有完整本機快照包含原刊 PDF。

## 三種不同的核查

1. **檔案完整性**　以 [Lean 證明](MacauLaw/Encoding.lean)任意分段的位元組經指定編碼後可還原。將快照產生為 Lean 模組，由 Lean 輸出後逐段比對，核對長度和 SHA-256。雜湊一致只證明所存檔案可還原，不認證官方數碼簽名。
2. **結構及提述**　以官方紀錄編號為主，另標明歷史文書的本機配對。Lean 檢查索引和條文父子層級，逐一查找明示的本法條號及基本法連結。Python 對照引用、標記及部分數值，輸出可覆核的候選紀錄。
3. **法律模型**　《基本法》145 條正文各選取至少一項法律效果，共 220 項明示規則。另用具型別的函數和定理研究居民資格、選舉、期限、法案表決、任期及法律效力。模型限於列明的條件，沒有逐句涵蓋全部法例。

[最新核查數據](results/release.json)由實際執行生成。目錄紀錄、中葡版本、獨立檔案、條號、規則、定理各有不同計數單位。缺少原文和缺少可解析文字亦分開記錄。

## 重現

完整流程使用 Python 3.12、Lean 4.36.0、Node.js 22 或以上版本、curl、zstd 和 tar。先安裝 Python 依賴及在專案內核對、解壓 Lean。

```sh
python3 -m venv .cache/env
.cache/env/bin/python -m pip install -r requirements.txt
scripts/bootstrap-lean.sh
scripts/check.sh --offline
scripts/check.sh --proofs
scripts/check.sh
python3 scripts/lookup.py BL --article 46
```

要從政府網站生成本機全文及全部還原證據，使用 `scripts/current.sh --roundtrip`。macOS 亦可使用 [Run-MacauLaw.command](Run-MacauLaw.command)。此操作涉及大量檔案，耗時數小時，請先閱讀[來源、儲存空間、快取與重跑說明](docs/REPRODUCE.md)。

## 資料來源和限制

原始資料來自法務局[中文目錄](https://www.bo.dsaj.gov.mo/cn/legis/list/a/)、[葡文目錄](https://www.bo.dsaj.gov.mo/pt/legis/list/a/)、[搜法易](https://search.bo.dsaj.gov.mo/)及《基本法》[中文](https://bo.dsaj.gov.mo/bo/i/1999/leibasicacn/default.asp)、[葡文](https://bo.dsaj.gov.mo/bo/i/1999/leibasicapt/default.asp)頁面。權利及使用條件以原發布者規定為準。這是獨立研究，未獲政府認證。查明具法律效力的文本請參閱[法務局使用須知](https://www.bo.dsaj.gov.mo/cn/bo/cat/nota)，並核對適用日期、修訂、過渡安排、正式解釋與判例。本專案不提供個案法律意見。
