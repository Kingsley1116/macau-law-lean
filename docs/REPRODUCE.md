# 從公報到 Lean

[主頁](../README.md) · [報告](../REPORT.md) · [執行摘要](../results/release.json)

## 快速核對

從專案根目錄執行。Python 3.12、Node.js 22 以上、curl、zstd、tar、shasum，以及 Python 依賴須可用。選配 Poppler 的 pdftotext 供直接以 PDF 為正文的紀錄抽字。PDF 位元組驗證不需要 OCR。

```sh
python3 -m venv .cache/env
.cache/env/bin/python -m pip install -r requirements.txt
scripts/check.sh --offline
scripts/bootstrap-lean.sh
scripts/check.sh --proofs
scripts/check.sh
```

第一項離線核查讀取 Git 保存的證據，重算版本數量、規則和結構統計，檢查網站與資料表一致性及測試例。Lean 安裝器依作業系統和 CPU 選取 4.36.0 官方壓縮檔，以固定 SHA-256 核對後解壓至 `.cache/lean`。專案沒有額外 Lean 套件。完整核查另把每份版本及條文樹串流交給 `mocheck`，以 `moexport` 逐筆比對 JavaScript 測試結果。檢查已保存證據不會重新下載公報，亦不會重新執行所有全文還原。

## 從同一份快照獨立重算

如已保存原始快照和同次生成的 `texts` 模組，可用以下指令離線核對。使用專案所附的執行環境及相同的 Python、壓縮和 PDF 抽字工具版本，以減少工具版本導致的差異。

```sh
.cache/env/bin/python scripts/replay.py .cache
```

這個指令在暫存目錄重建目錄、網頁資料和研究結果，逐一核對所有原檔與 Lean 模組的 SHA-256、統計、全文分塊及證據檔案雜湊。它不下載資料，不改寫現有網站，也不重新編譯每個文字模組。請先以 `scripts/check.sh` 建置 `mocheck`。若只作 Python 重算，可附加 `--offline`。如只保留了原始快照的五個資料夾，則可用下節的匯入指令重新生成 Lean 模組。

## 取得原文及重建證據

```sh
scripts/current.sh --roundtrip
scripts/current.sh --roundtrip --recheck
scripts/current.sh --refresh --roundtrip
scripts/current.sh --from /path/to/snapshot --roundtrip
```

四行是不同選項。第一行接續本機快取。第二行強制重新執行 Lean 還原。第三行將舊的五個來源目錄移入 `.cache/snapshots/`，另取新快照，請預留額外空間。第四行匯入已有快照，來源必須包含 `list`、`files`、`resolved`、`pdf` 及 `status`，並與目前使用中的快取分開。已安裝工具鏈及 Python 依賴時，匯入不需連線。省略 `--roundtrip` 會生成目錄並核查結構，不記錄本次已還原所有原檔。

執行會重建網站資料及結果，先用 Git 保存自行修改。可用 `git diff --stat` 查看差異。完整下載以小時計，原文、PDF、Lean 字串模組及全文網站均佔用本機儲存空間。Lean 模組內每個位元組佔兩個 UTF-8 位元組，請預留至少來源總量的三倍，另加工具鏈及工作空間。沒有把大型原文提交至 Git。

若程序中斷，可重新運行第一行。若上次非正常終止，先確認沒有工作仍在使用快取，再清理遺留的空目錄 `.cache/current.lock`。個別來源未能取得時保留原因。資料源更新後請用新快照核對，不要把舊檔與新清單拼接。新下載的網站導覽、附註或格式可能改動，重現同一原始雜湊需使用同一組快照。

## 收集和拆解

1. 從[中](https://www.bo.dsaj.gov.mo/cn/legis/list/a/)及[葡](https://www.bo.dsaj.gov.mo/pt/legis/list/a/)兩份分頁目錄讀取總數、頁數、標題、摘要及公報期號。遵守目錄的抓取間隔。核對頁號、頁長及總數。有共同官方 ID 時配對，沒有 ID 的紀錄保存語文、頁次及行序。兩份歷史紀錄如有唯一共用的文書 PDF、相同刊登日期和完整編號，以 `pdf-` 鍵配對。另按同一期公報網址、增刊錨點、日期、已對照的文書類型和完整編號尋找一對一匹配。早期目錄若沒有期刊網址，只接受可完整拆分為期號和刊登日期的欄位，以相同期號代替期刊網址，以 `print-` 鍵表示。不同 PDF 或多個可能目標不以這個方法合併。兩種本機配對均保留原目錄鍵，未能配對的紀錄分開保存。
2. 同期文書按正規化後的標題在該期公報目錄尋找唯一目標。遇到同名文書時，先尋找唯一對應的整段摘要。檢查目標標題、語文、錨點及資料框內的刊登日期，若目錄連結誤指另一節，僅接受同頁唯一標題或有明確根據的其他官方來源。找到配對語文的入口時也可循官方語文切換連結核實。未解決的個案再檢查官方目錄轉址。兩種語文均完成後再核對一次。同日同名的文書若有一方憑完整摘要定位，另一方可由語文切換連結、同期候選網址、標題、刊登日期及相同原刊 PDF 共同核對（`paired-pdf`）。以部門為標題而日期衝突的中文佈告，另要求副刊序號、該節刊登日期、部門、整段摘要、該項連結與葡文版所指的中文頁面及錨點相符（`supplement-link`）。記住片段錨點，按無片段網址共用原檔。同一文書出現多個版本或沒有提供該語文，均不自行翻譯填補。
3. 若法典的連結通往目錄，先找同一語文及法典目錄下唯一明示的正文檔，核對標題和第一條後使用，另存目錄網址及雜湊。若一個語文目錄未能取回，只循另一版本正文的明示語文連結尋找對應正文。要求同一法典的同名檔案、雙向連結、標題和條號序列均吻合，另記錄未能讀取的網址。兩個官方編號即使共用同一正文仍保留。按每份文書的公報資料框尋找原始 PDF，另保留搜法易可識別的文書狀況。狀況採同一識別碼的一份官方紀錄，中文無法取得時嘗試葡文，存下來源及原標籤。日期或編號不合、來源衝突均不採用。分類只是原標籤的摘要，查詢特定日期仍須核對備註及法律。主 PDF 以外的單獨附件、影像、未列於目錄的文書及所有歷史整合版本均不保證齊備。
   若個別文書未能定位，另核對公報目錄明示的「全文版本 PDF」或「Versão integral PDF」。只採用與公報目錄同一組別、年份、期號、期刊檔名和副刊序號相符的唯一官方連結。副刊還要求目錄有相應且不重複的錨點。整期檔案另行統計，只供翻閱，不作單篇文書的文字、條文或匹配證據。
4. 原始位元組不轉碼。解析時按頁面宣告解讀 Big5、Windows-1252 或 UTF-8。共享網頁以原錨點切分。找不到唯一錨點會標示失敗。從標題、段落及表格提取文字，讀取章、節、條、款、項等標記。網頁格式、跨頁法典、嵌套引文及附件可能令層級不完整。
5. 每個明確提述記下文書、語文、文字區塊和目標。`self` 表示本法提述，`quoted` 表示修訂引文，`mention` 尚未確定所屬法規。`BL`、`D` 是特定連結標記。雙語比較只列兩邊均抽得值且集合不同的項目。不同語序、引文位置、重複次數、列舉方式和時間表達都可能影響結果。不推定兩邊其他文字語義相同。
6. 在 `.cache/texts/` 按內容 SHA-256 生成 Lean 模組。把位元組 b 映射到 Unicode 碼位 256+b，避免控制碼及引號影響 Lean 語法。按不多於 64 份、合共 4 MiB 原始資料分批，特大檔逐段處理。Lean 驗證字元範圍、長度，逐段還原。Python 核對每個位元組、完整 SHA-256 和有無多餘輸出。[編碼定理](../MacauLaw/Encoding.lean)直接對 `SourceText.restore` 證明任意位元組分段經偏移編碼後可逐一還原，長度錯誤則回傳失敗。此定理沒有涵蓋 Python 產生器或 SHA-256 實作，因此仍須逐檔核對。只重用工具版本、原始雜湊和模組雜湊符合的成功紀錄。快取不能替代獨立簽章。

## 證據對照

| 檔案 | 內容 |
|---|---|
| `data/rules.psv` | 條號、法律效果類別、中葡條件、中葡結論。加號連接合取條件，驚嘆號代表該原子事實須為假。未知道事實時不推論。 |
| `data/editions.tsv.gz` | 每個語文版本的標題、摘要、來源、狀態、長度、SHA-256、文字抽取情況。BL 是額外收錄的《基本法》。 |
| `results/listing.tsv.gz` | 原始語文、頁次、行序、原始鍵、配對後的鍵、是否跨頁重複。只合併一頁最後一行和下一頁第一行中標題、摘要、期刊、網址相同的具編號文書，有官方編號時必須相同。其他同名或重號紀錄保留。 |
| `results/indexes.tsv.gz` | 目錄頁和公報目錄來源、快取及雜湊。 |
| `results/targets.tsv.gz` | 來源選取方法、目標標題檢查、原目錄連結及其雜湊、所見標題或錯誤日期、最終頁面的刊登日期、法典目錄及其雜湊，以及未能讀取的原網址。沒有讀到日期不代表沒有刊登。 |
| `results/volumes.tsv.gz` | 未能定位單篇原文的目錄紀錄及官方整期或整份副刊的網址、位元組數及雜湊。未下載的整期連結也保留，長度為零。 |
| `results/comparisons.tsv.gz`、`definitions.tsv.gz` | 雙語比較輸入集合和定義提述的有向邊。Lean 從這兩份檔案重算差集及雙向提述，逐項對照覆核表。 |
| `results/trees.tsv.gz` | 無表頭，依次為 ID、語文、狀態、位元組、雜湊和結構節點。每個節點依次為類型、標記、父節點序號、文字區塊序號，冒號分隔。X 是附件，B、T、C、S、U 分別指卷、編、章、節、分節，A、P、I 指條、款、項。父序號 0 表示根。 |
| `results/passages.tsv.gz` | 無表頭，依次為文書、主文條號、中文及葡文提述。每次提述保存區塊序號及條號，以冒號分隔。只比較兩邊主文條號序列相同且不重複、編碼可讀的網頁。同條的明示條號提述數量相同且大於零才加入。排除辨識到的引文、附件及標題。Lean 逐次抵銷相同號碼，各剩一個不同號碼時輸出 `paired_passage`。未判定各次提述是否屬於同一法規。 |
| `results/instalments.tsv.gz` | 無表頭。每份批示一行，第一欄為文書編號，隨後各欄依次記下年份、中文位置、中文金額、葡文位置、葡文金額，以冒號分隔。年份 0 表示列明總額。位置為文字區塊序號，金額以百分之一澳門元計。 |
| `results/balances.tsv.gz` | 逐份文書的分期筆數、兩個列明總額、兩個加總及金額不同的行數。由 Python、Lean 及 JavaScript 各自重算。只比較同一順序的年度表，排除資料不足的版本。 |
| `results/citations.tsv.gz` | 各次提述及指向的識別碼，同一文字可能既有提述又有連結。 |
| `results/addresses.tsv.gz` | 逐次核對明示本法提述及基本法連結。包括來源區塊、目的文書、條號、該語文的全部命中位置與狀態。 |
| `results/review.tsv.gz`、`paired.tsv.gz` | 單一版本及雙語的待覆核線索。 |
| `results/pdf.tsv.gz`、`status.tsv.gz`、`dates.tsv.gz` | PDF、搜法易標記及獨立明示的生效日期。日期表以 host 及 annex 區分主文和附件，只有主文的單一明示日期用於配對，不推算相對期限。 |
| `results/roundtrip.tsv` | 完整還原後每一快取路徑、原始 SHA-256、長度、Lean 模組 SHA-256。包含目錄和輔助檔，同一內容可能有多個路徑。 |
| `results/release.json` | 以上檔案和網站資料的雜湊、核查範圍及統計。沒有 roundtrip 欄時不可聲稱完整還原。 |

```sh
python3 scripts/lookup.py 45888 --lang pt --article 32 --text
python3 scripts/lookup.py BL --lang cn --article 46 --text
python3 scripts/lookup.py cn261-1
python3 scripts/lookup.py 45888 --files
python3 scripts/lookup.py 45888 --verify
python3 scripts/lookup.py 'Lei n.º 5/2026'
gzip -dc results/citations.tsv.gz | grep '^BL'
```

`--lang cn` 或 `--lang pt` 只列一種語文。`--text` 顯示有編號的文字區塊；指定條號時，列出所有同號位置，至下一個條、節、章、編或附件標題之前為止。這是機器辨認的範圍。《基本法》正文可以直接從儲存庫讀取，其他文書須先生成本機全文。

`--files` 列出原始網頁或 PDF、附連的公報原刊及對應的 Lean 模組路徑，方便從審查結果追溯至檔案。只有完成還原的快照才列模組。可在沒有本機快取的儲存庫查路徑。`--verify` 另讀取實際檔案，核對記錄長度和原檔及模組的 SHA-256。缺檔、沒有還原證據或雜湊不同均失敗。需要重跑 Lean 的位元組還原時使用 `--roundtrip --recheck`。

## 逐次追查條號

`addresses.tsv.gz` 和逐檔比較表回答不同問題。前者保留每次出現的來源區塊及命中位置，後者只比較去重後的集合。對於本法提述，主文的編號範圍截至第一個可辨認的附件標題。對於基本法連結，查找對應語文的基本法正文。列舉的條號共用「本法律」或 *da presente lei* 等限定語。以範圍表示的條文只記實際印出的端點。

`mocheck --addresses` 在 Lean 直接讀取結構表，重建每一個目標並逐行與 Python 結果比對。`uncertain` 表示位置唯一，尚未推論法律效力。`ambiguous` 保留所有同號位置。`outside` 表示在這個索引範圍內未命中。「雙語均唯一」按來源文書、引用範圍和目標條號去重，兩個語文都要實際提述並各自唯一命中。它並不表示每次提述都對應同一句。

```sh
gzip -dc results/addresses.tsv.gz | awk -F '\t' '$1 == "31840" && $4 == "self"'
```

## 為指定條號生成 Lean 例子

以下命令以本機核對過的 Lean 工具鏈，檢查《基本法》第四十六條在兩個版本中的文字區塊。

```sh
export PATH="$PWD/.cache/lean/bin:$PATH"
python3 scripts/lookup.py BL --article 46 --lean > .cache/Witness.lean
lake env lean .cache/Witness.lean
lake env leanchecker --fresh --verbose MacauLaw
```

`--lean` 接受同一編號的一對紀錄。生成的例子核對兩個版本的目錄鍵、語文、位元組及摘要格式，並列出所有命中該條號的區塊。正文和附件可能重用條號。多於一項以 `ambiguous` 表示，沒有命中以 `outside` 表示，只有一項仍以 `uncertain` 表示其法律效力未知。這個例子使用已保存的索引，不能單靠它證明條文內容、現行效力或雜湊的來源。完整核查以 `--fresh` 從空白 Lean 內核環境重驗 `MacauLaw` 及其全部依賴的宣告。這也避免了 macOS 上平行載入多個模組時偶發的檢查器退出。

本機另外可執行 `.cache/env/bin/python tests/replay.py`，用現有《基本法》來源和合成目錄在隔離資料夾重建，測試資料遭改動後是否會拒絕通過。安裝 Google Chrome 及 Python 的 playwright 後可用 `.cache/env/bin/python tests/browser.py` 在無網絡模式測試畫面。這兩項需要本機原文，未列入只使用儲存庫檔案的 CI。
