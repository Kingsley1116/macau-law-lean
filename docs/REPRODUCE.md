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

這個指令在暫存目錄重建目錄、網頁資料和研究結果，比對整份原檔清單和各檔案的順序，再逐一核對所有原檔與 Lean 模組的 SHA-256、統計、全文分塊及證據檔案雜湊。最後另比對瀏覽器使用的 `site/release.js`。即使沒有被文書引用，快取中多出的原件也會令清單比對失敗。它不下載資料，不改寫現有網站，也不重新編譯每個文字模組。請先以 `scripts/check.sh` 建置 `mocheck`。若只作 Python 重算，可附加 `--offline`。如只保留了原始快照的五個資料夾，則可用下節的匯入指令重新生成 Lean 模組。

## 取得原文及重建證據

```sh
scripts/current.sh --roundtrip
scripts/current.sh --roundtrip --recheck
scripts/current.sh --refresh --roundtrip
scripts/current.sh --from /path/to/snapshot --roundtrip
```

四行是不同選項。第一行接續本機快取。第二行強制重新執行 Lean 還原。第三行將舊的五個來源目錄移入 `.cache/snapshots/`，另取新快照，請預留額外空間。第四行匯入已有快照，來源必須包含 `list`、`files`、`resolved`、`pdf` 及 `status`，並與目前使用中的快取分開。離線匯入前請先依上節在專案內建好 `.cache/env`、安裝 Python 依賴，並以 `scripts/bootstrap-lean.sh` 準備 `.cache/lean`。缺少這些本機環境時，匯入腳本會嘗試連線安裝。省略 `--roundtrip` 會生成目錄並核查結構，不記錄本次已還原所有原檔。

執行會重建網站資料及結果，先用 Git 保存自行修改。可用 `git diff --stat` 查看差異。完整下載以小時計，原文、PDF、Lean 字串模組及全文網站均佔用本機儲存空間。Lean 模組內每個位元組佔兩個 UTF-8 位元組，請預留至少來源總量的三倍，另加工具鏈及工作空間。本次目錄及原件約 31 GiB，生成的 Lean 文字模組約 61 GiB，另有工具鏈、暫存檔及本機搜尋資料。沒有把大型原文提交至 Git。

若程序中斷，可重新運行第一行。若上次非正常終止，先確認沒有工作仍在使用快取，再清理遺留的空目錄 `.cache/current.lock`。個別來源未能取得時保留原因。資料源更新後請用新快照核對，不要把舊檔與新清單拼接。新下載的網站導覽、附註或格式可能改動，重現同一原始雜湊需使用同一組快照。

## 收集和拆解

1. 從[中](https://www.bo.dsaj.gov.mo/cn/legis/list/a/)及[葡](https://www.bo.dsaj.gov.mo/pt/legis/list/a/)兩份分頁目錄讀取總數、頁數、標題、摘要及公報期號。遵守目錄的抓取間隔。核對頁號、頁長及總數。有共同官方 ID 時配對，沒有 ID 的紀錄保存語文、頁次及行序。兩份歷史紀錄如有唯一共用的文書 PDF、相同刊登日期和完整編號，以 `pdf-` 鍵配對。另按同一期公報網址、增刊錨點、日期、已對照的文書類型和完整編號尋找一對一匹配。早期目錄若沒有期刊網址，只接受可完整拆分為期號和刊登日期的欄位，以相同期號代替期刊網址，以 `print-` 鍵表示。1872 和 1892 年的兩則 `Portaria Provincial` 沒有序號，兩份目錄都用葡文。須期號和日期相符，標題內日期與刊登日一致，且標題和完整非空摘要逐字相同並且唯一才配對。若兩份 PDF 不同，還須兩份掃描均經逐頁核對，印刷標題、頁碼相同且雜湊與覆核紀錄一致。多個可能目標不合併。兩種本機配對均保留原目錄鍵，未能配對的紀錄分開保存。
2. 同期文書按正規化後的標題在該期公報目錄尋找唯一目標。遇到同名文書時，先尋找唯一對應的整段摘要。檢查目標標題、語文、錨點及資料框內的刊登日期，若目錄連結誤指另一節，僅接受同頁唯一標題或有明確根據的其他官方來源。找到配對語文的入口時也可循官方語文切換連結核實。未解決的個案再檢查官方目錄轉址。兩種語文均完成後再核對一次。同日同名的文書若有一方憑完整摘要定位，另一方可由語文切換連結、同期候選網址、標題、刊登日期及相同原刊 PDF 共同核對（`paired-pdf`）。以部門為標題而日期衝突的中文佈告，另要求副刊序號、該節刊登日期、部門、整段摘要、該項連結與葡文版所指的中文頁面及錨點相符（`supplement-link`）。記住片段錨點，按無片段網址共用原檔。同一文書出現多個版本或沒有提供該語文，均不自行翻譯填補。
   對只有立即轉頁指示的短 HTML，保留過渡頁並核實官方頁面明示的目的地。只循同一公報網站內的單一步驟，核對標題、日期及是否有可讀文字。若目的頁明示沒有中文版，須另有相符的標題、刊登日期及指向葡文頁的唯一連結，才保存該告示。例如 [1998 年的聯合批示](../site/index.html#law/15967)，中文頁不計入可讀正文。政府機關通告同頁刊登的具名標題按段切分。批示摘錄頁另以段落內的具名錨點識別個別摘錄，保留錨點之前同一段的引言。部門連結之下若有多個分節，只有唯一標作更正且含目錄所列批示號碼的分節才可代替原連結。遇到資料框和緊接的短標題重用同一數字錨點時，兩個標題的完整編號必須一致。其餘重複錨點視為未能定位。
   舊目錄的圖示有時單獨放在粗體標籤內，或在段落以外。補讀這些標題時只接受圖示在標題前、標題和摘要有清楚分界的結構。若文書標題另有網頁連結、只有摘要中提及另一個編號，或同一標題對應多個 PDF，不會用新增規則挑選。對照 [HTML 測試](../tests/test_icons.py)。
   [逐項覆核的歷史位置](../scripts/locations.py)包括第 75/2001 號批示的組別差異、廉政公署更正通告的部門錨點，以及五份保安司司長批示共用的摘錄頁。摘錄要求編號、日期、來源網頁內嵌 PDF、檔案雜湊及已核實的印刷頁碼均吻合。換檔時須重新覆核，詳見[實例](../REPORT.md#series)。
3. 若法典的連結通往目錄，先找同一語文及法典目錄下唯一明示的正文檔，核對標題和第一條後使用，另存目錄網址及雜湊。若一個語文目錄未能取回，只循另一版本正文的明示語文連結尋找對應正文。要求同一法典的同名檔案、雙向連結、標題和條號序列均吻合，另記錄未能讀取的網址。兩個官方編號即使共用同一正文仍保留。先按文書的公報資料框尋找原始 PDF。若沒有連結或取不到檔案，只在網頁標題和資料框日期已核實時，沿同一期公報目錄該項唯一的 PDF 圖示再查。保留原先失效的連結。另保留搜法易可識別的文書狀況。狀況採同一識別碼的一份官方紀錄，中文無法取得時嘗試葡文，存下來源及原標籤。日期或編號不合、來源衝突均不採用。第 501/70 號訓令未取得澳門原文，另核對搜法易的類別、編號、刊登日和文書識別碼後只收錄資料卡。分類只是原標籤的摘要，查詢特定日期仍須核對備註及法律。主 PDF 以外的單獨附件、影像、未列於目錄的文書及所有歷史整合版本均不保證齊備。
   [較早的目錄](https://bo.dsaj.gov.mo/bo/i/92/06/bo06_cn.asp)有時只用粗體和空格把文書標題與摘要分開。只取同一列開首的完整編號標題，排除摘要後續提述的批示。例如第 12/GM/92 號批示提到第 146/GM/91 號，PDF 圖示屬前者。若粗體在年份中途結束，仍讀至標題分隔符號。
   若個別文書未能定位，另核對公報目錄明示的「全文版本 PDF」或「Versão integral PDF」。只採用與公報目錄同一組別、年份、期號、期刊檔名和副刊序號相符的唯一官方連結。副刊還要求目錄有相應且不重複的錨點。整期檔案另行統計，只供翻閱，不作單篇文書的文字、條文或匹配證據。
4. 原始位元組不轉碼。解析時按頁面宣告解讀 Big5、Windows-1252 或 UTF-8。共享網頁以原錨點切分。找不到唯一錨點會標示失敗。例外是經過逐頁核實的[第 22323 號訓令](../site/index.html#law/1908)，官方定位點缺失。此文與[第 19004 號訓令](../site/index.html#law/1665)均須原始檔案雜湊、唯一標題及法文公約前的分隔線吻合。從標題、段落及表格提取文字，讀取章、節、條、款、項等標記。在「第」和「條」之間逐位書寫的數字內，識別「○」「Ｏ」「O」為零，例如[第一○條](../site/index.html#law/6137?article=10)。首位須是非零中文數字，空位或未填的條號不補數字。原文及區塊位置不變。舊式條題可與正文同段，例如「第二條——」或「Art. 2.º - 1.」。註腳的括號和星號只在識別標題時去除。兩個連續條號以「及」或「e」連接且下一段明示廢止時，可共用一個範圍註記。非連續的兩個號碼不作範圍處理。網頁格式、跨頁法典、嵌套引文及附件可能令層級不完整。
   網頁只有標題、日期、PDF 提示和內嵌文件等導覽內容時，抽取結果為 `pdf-notice`。這類頁面保留 HTML 原檔及可取得的 PDF，排除於雙語文字統計。網頁在內嵌 PDF 前後仍有段落時另作解析。政府明示沒有中文版、只附葡文連結的頁面記作 `no-version`。這個標記只描述所見網頁，不推論其他地方是否另有翻譯。兩份 1996 年法院裁判另核對[兩個目錄中法院名下的連結](../scripts/judgments.py)、葡文起首文字和原刊雜湊。中文網頁沒有正文，保留為 `empty`，不另製譯文。原刊可查[第 2101 頁](https://images.bo.dsaj.gov.mo/bo/i/96/39/out-1-39-1-96.pdf)及[第 2461 頁](https://images.bo.dsaj.gov.mo/bo/i/96/50/out-1-50-1-96.pdf)。
5. 每個明確提述記下文書、語文、文字區塊和目標。`self` 表示本法提述，`quoted` 表示修訂引文，`mention` 尚未確定所屬法規。`BL`、`D` 是特定連結標記。對於 `go.asp?d=` 的文書連結，只採用由英數字起首並只含英數字、點、斜線、底線或連字符的識別碼。例如第 67/96/M 號法令的其中一個連結多了一個引號。檔案保留原貌，該連結不產生推定的文書編號。雙語比較只列兩邊均抽得值且集合不同的項目。不同語序、引文位置、重複次數、列舉方式和時間表達都可能影響結果。不推定兩邊其他文字語義相同。
6. 在 `.cache/texts/` 按內容 SHA-256 生成 Lean 模組。把位元組 b 映射到 Unicode 碼位 256+b，避免控制碼及引號影響 Lean 語法。按不多於 64 份、合共 4 MiB 原始資料分批，特大檔逐段處理。Lean 驗證字元範圍、長度，逐段還原。Python 核對每個位元組、完整 SHA-256 和有無多餘輸出。[編碼定理](../MacauLaw/Encoding.lean)直接對 `SourceText.restore` 證明任意位元組分段經偏移編碼後可逐一還原，長度錯誤則回傳失敗。此定理沒有涵蓋 Python 產生器或 SHA-256 實作，因此仍須逐檔核對。只重用工具版本、原始雜湊和模組雜湊符合的成功紀錄。快取不能替代獨立簽章。

## 證據對照

| 檔案 | 內容 |
|---|---|
| `results/coverage.tsv` | 每年一行，`records` 不含額外的《基本法》。`parallel` 至 `listing` 七欄按可查閱的來源分組。`official` 至 `pt_only` 六欄按中葡配對方法或未成對語文分組。兩組各自相加均等於該年紀錄數。 |
| `data/rules.psv` | 條號、法律效果類別、中葡條件、中葡結論。加號連接合取條件，驚嘆號代表該原子事實須為假。未知道事實時不推論。 |
| `data/editions.tsv.gz` | 每個語文版本的標題、摘要、來源、狀態、長度、SHA-256、文字抽取情況。BL 是額外收錄的《基本法》。`listing_id` 空白表示從同期公報補回的另一語文版本，沒有對應的原始清單行。 |
| `results/listing.tsv.gz` | 原始語文、頁次、行序、原始鍵、配對後的鍵、是否跨頁重複。只合併一頁最後一行和下一頁第一行中標題、摘要、期刊、網址相同的具編號文書，有官方編號時必須相同。其他同名或重號紀錄保留。[補回另一語文](../scripts/counterparts.py)時先查遍兩份原始清單。只接受一邊缺行、另一邊有官方編號的紀錄，對照兩份公報目錄與正文的相互語文連結、標題、完整序號、刊登日期及同一原刊 PDF 連結。補回的版本另記 `issue-counterpart`，不計入兩份原始清單的配對數。 |
| `results/indexes.tsv.gz` | 目錄頁和公報目錄來源、快取及雜湊。 |
| `results/targets.tsv.gz` | 來源選取方法、目標標題檢查、原目錄連結及其雜湊、所見標題或錯誤日期、最終頁面的刊登日期、法典目錄及其雜湊，未能讀取的原網址，另存 HTML 自動轉頁來源和雜湊。`missing-issue-pdf` 記錄歷史目錄有唯一單篇 PDF 連結而本次未存到檔案的情況。`unavailable_url` 保留連結，不據此判斷永久失效。沒有讀到日期不代表沒有刊登。`approval-date` 要求法典正文標題吻合、目錄摘要明列核准法規、兩種文字能確認同一核准法規及掃描檔，且正文資料框日期與同一期副刊的核准法規目錄及資料框日期相同。 |
| `results/adoptions.tsv.gz` | 法典及核准法規的兩個識別碼，另列核准法規原刊的網址、大小和雜湊。只接受法典自身目錄內的明示連結，核對法規摘要所列的法典名稱，並要求兩種語文各自唯一指向同一份法規和 PDF。這份原刊不算作法典整合網頁的另一份副本。 |
| `results/shared.tsv.gz` | 共用原刊的文書識別碼、語文、收錄文書的主紀錄、HTML 定位、原刊網址、長度、SHA-256、PDF 頁序及印刷頁碼。[逐頁定位表](../scripts/print_pages.py)綁定 9 份 HTML 及 5 份 PDF。重新收集後只有同刊、同語文、網頁和 PDF 雜湊都相同，且子項沒有獨立 PDF 時才會沿用。 |
| `data/scan-checks.tsv` | [歷史單篇連結抽查](../REPORT.md#scans)。以語文、當期目錄網址、完整刊期、標題和原連結為鍵。`match` 確認標題，`supplement` 確認標題但正副刊標記不同，`mismatch` 或 `uncertain` 表示標題不符或存疑。正文來自單篇掃描時，原連結留在 `targets` 待查。若獨立的網頁可讀，只隔離補取的 PDF，另以 `partial` 標示只含部分內文的檔案、`serial` 標示印刷編號差異。見[實例](../REPORT.md#issue-scans)。SHA-256 不同時只標 `changed`。已覆核的印刷頁碼缺號時記作 `-`，PDF 頁序從 1 起。 |
| `data/issue-pages.tsv` | 整期掃描中人工核對的標題位置。須同時符合識別碼、官方網址與 SHA-256。`print-` 為本機配對，數字識別碼後的 `:cn` 或 `:pt` 指明語文，以區分起始頁。`volume_starts` 依語文紀錄計數，同一篇可出現兩次。 |
| `results/volumes.tsv.gz` | 未能定位單篇全文的目錄紀錄及官方掃描檔的網址、位元組數和雜湊。`issue` 是整期或整份副刊，未下載的連結長度為零。`extract` 是經人工核對的摘錄。`printed_page` 和 `page` 分別是經核對的印刷頁碼和 PDF 頁序，僅定位到刊期時留空。兩者分開統計。 |
| `results/comparisons.tsv.gz`、`definitions.tsv.gz` | 雙語比較輸入集合和定義提述的有向邊。Lean 從這兩份檔案重算差集及雙向提述，逐項對照覆核表。 |
| `results/trees.tsv.gz` | 無表頭，依次為 ID、語文、狀態、位元組、雜湊和結構節點。每個節點依次為類型、標記、父節點序號、文字區塊序號，冒號分隔。X 是附件，B、T、C、S、U 分別指卷、編、章、節、分節，A、P、I 指條、款、項。R 是網頁以一個標題合併顯示的廢止註記，記下首末整數（例如 `1330..1336`）。須有緊隨其後的明示廢止說明，單一組別只計作一個節點，不計入個別條號。數字查詢會返回該組位置，字母後綴不能省略或假定包含在內。父序號 0 表示根。 |
| `results/passages.tsv.gz` | 無表頭，依次為文書、主文條號、中文及葡文提述。每次提述保存區塊序號及條號，以冒號分隔。只比較兩邊主文條號序列相同且不重複、編碼可讀的網頁。同條的明示條號提述數量相同且大於零才加入。排除辨識到的引文、附件及標題。Lean 逐次抵銷相同號碼，各剩一個不同號碼時輸出 `paired_passage`。未判定各次提述是否屬於同一法規。 |
| `results/instalments.tsv.gz` | 無表頭。每份批示一行，第一欄為文書編號，隨後各欄依次記下年份、中文位置、中文金額、葡文位置、葡文金額，以冒號分隔。年份 0 表示列明總額。位置為文字區塊序號，金額以百分之一澳門元計。 |
| `results/balances.tsv.gz` | 逐份文書的分期筆數、兩個列明總額、兩個加總及金額不同的行數。由 Python、Lean 及 JavaScript 各自重算。只比較同一順序的年度表，排除資料不足的版本。 |
| `results/citations.tsv.gz` | 各次提述及指向的識別碼，同一文字可能既有提述又有連結。 |
| `results/addresses.tsv.gz` | 逐次核對明示本法提述及基本法連結。包括來源區塊、目的文書、條號、該語文的全部命中位置與狀態。 |
| `results/review.tsv.gz`、`paired.tsv.gz` | 單一版本及雙語的待覆核線索。 |
| `results/pdf.tsv.gz`、`status.tsv.gz`、`dates.tsv.gz` | PDF、搜法易標記及獨立明示的生效日期。PDF 表的 `via` 欄以 `metadata` 表示資料框、`document` 表示原文即 PDF、`issue` 表示補自目錄的個別文書項目。日期表以 host 及 annex 區分主文和附件，只有主文的單一明示日期用於配對，不推算相對期限。 |
| `results/periods.tsv.gz` | [搜法易的完整日期區間](../scripts/periods.py)，列出標記分類、兩端日期、比較日及相對位置。按兩個端點都計入的約定，以日曆日序號把末日加一作為 [Lean 時間模型](../MacauLaw/Transitions.lean)的排他上限。逐筆核對比較日、起日、末日、起日前一天和末日後一天。 |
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

`--lang cn` 或 `--lang pt` 只列一種語文。`--text` 顯示有編號的文字區塊；指定條號時，列出所有同號位置，至下一個條、節、章、編或附件標題之前為止。這是機器辨認的範圍。《基本法》和[離線選讀](../site/index.html#home?format=reading)中的公報網頁文字可以直接從儲存庫讀取。其餘文書須先生成本機全文。

```sh
python3 scripts/lookup.py 20250 --article 4 --text
python3 scripts/lookup.py 17551 --article 986 --text
```

[選讀產生器](../scripts/readings.py)收錄研究樣本、未命中或有多個位置的引用來源及人工標記的查閱對象。只保留可抽取的 HTML 文字、條號與引用，排除 PDF 和本機路徑。`site/readings.js` 按文件壓縮及去重，`results/release.json` 的 `readings` 將目錄鍵對應至壓縮字串的 SHA-256。離線核查比較清單、每份文字指紋、條題及位置。本機完整核查再與全文資料逐一對照。命令列只在沒有本機分塊時才讀選讀，分塊損壞會報錯。瀏覽器在支援 Web Crypto 的環境會在解壓前比對指紋。全庫搜尋遇到缺檔會停止，須明確切換至選讀才會搜尋部分資料。

`--files` 列出原始網頁或 PDF、附連的公報原刊及對應的 Lean 模組路徑，方便從審查結果追溯至檔案。只有完成還原的快照才列模組。可在沒有本機快取的儲存庫查路徑。`--verify` 另讀取實際檔案，核對記錄長度和原檔及模組的 SHA-256。缺檔、沒有還原證據或雜湊不同均失敗。需要重跑 Lean 的位元組還原時使用 `--roundtrip --recheck`。

例如 `python3 scripts/lookup.py 18364 --files` 會列出修正後的頁內位置和同一 PDF 的兩個起始頁。`python3 scripts/lookup.py 13216 --lang pt --text` 可核對葡文原有落款。另供人手對讀的[葡萄牙《共和國日報》](https://files.dre.pt/gratuitos/2s/1995/03/2S058A0000S00.pdf#page=8)不會自動下載。對讀時整份檔案的 SHA-256 為 `c5d3b4436e4ec1439471a043853263b22888240353a2a2baa82fed25b30e02df`，詳見[第二十六節](../REPORT.md#shared)。

## Cotejo das confirmações · 逐項核對確認清單

[`scripts/confirmations.py`](../scripts/confirmations.py)按兩個相鄰的附件標題圈定[四份清單](../REPORT.md#confirmation)。每一語文分別讀取連續項次、法規類別及完整編號、月日和文字區塊。這四份清單中的兩位年份均在 1976 至 1999 年內。用日曆驗證日期，保留 `/M`，必須區分 `lei` 與 `dl`。兩欄的編號相同時，找出兩份目錄中符合該種類及完整編號的識別碼聯集。候選文書要有兩份可辨識編號的目錄紀錄及相同公布日期，聯集必須只剩一個識別碼。

`results/confirmations.tsv.gz` 保留附件兩欄的日期、目錄兩個編號及共同日期。`mocheck --confirmations` 重算項次順序、兩邊文字區塊的遞增次序和比對結果。`comparison` 按以下先後報告第一個差異。`serial`、`date` 比較附件兩欄，`missing` 表示沒有唯一候選，`catalogue-serial`、`catalogue-date` 比較目錄，`aligned` 表示全部符合。`label_check` 另比較搜法易標記是否明示同一部確認法律，`same`、`different`、`placeholder`、`other`、`unknown` 分別代表相同、不同、佔位文字、其他標記和未核實。`scripts/evidence.py --local` 還會重讀中葡正文，對照每一項的原始文字位置。

```sh
gzip -dc results/confirmations.tsv.gz | awk -F '\t' '$14 != "aligned" || $15 == "placeholder"'
```

## 目錄紀錄與語文版本

[年份查詢](../site/index.html#research/coverage)可按非零的來源數字開啟相應清單。選取的年份來自刊登資料，不代表施行年份。沒有收錄的年份不作零項處理。以 `cn` 或 `pt` 表示目錄語文，不假設該版本正文存在或一份掃描必定有兩種文字。

[分年表](../results/coverage.tsv)的 `parallel`、`web` 分別要求兩邊或只有一邊有可抽取文字的網頁。否則按文書 PDF、空白或提示網頁、批示摘錄、整期連結、只有目錄依次分類。`volume` 只表示找到整期或副刊連結，是否已保存檔案另查 `volumes.tsv.gz`。`extract` 指已核對的合併摘錄。若某文書同時有網頁和原刊 PDF，仍只算一項。閱讀器另有「離線選讀」和「已核對原刊頁」篩選，兩者可與上述分類重疊。

第二組依次計有共同官方編號的目錄配對、從當期目錄補回另一語文、共用單篇 PDF 的本機配對、按刊載資料核對的本機配對，以及只有中文或葡文目錄一邊的紀錄。`scripts/evidence.py` 核對兩組總數及分項。`tests/browser.py` 在離線瀏覽器逐年、逐來源比較篩選結果。

## 逐次追查條號

`addresses.tsv.gz` 和逐檔比較表回答不同問題。前者保留每次出現的來源區塊及命中位置，後者只比較去重後的集合。對於本法提述，主文的編號範圍截至第一個可辨認的附件標題。對於基本法連結，查找對應語文的基本法正文。列舉的條號共用「本法律」或 *da presente lei* 等限定語。以範圍表示的條文只記實際印出的端點。中文舊式編號「第十五條A」可在獨立條題及列舉等明確位置對應 `15-A`，但「第三條C及D項」仍只指條號 3。另以 `adjacent` 記錄同一中文區塊內直接相連的兩個或以上「第⋯條」，連續一串只列一項。這項檢查不推定連詞、範圍或款號，也不更改原文。

`mocheck --addresses` 在 Lean 直接讀取結構表，重建每一個目標並逐行與 Python 結果比對。`uncertain` 表示位置唯一，尚未推論法律效力。`ambiguous` 保留所有同號位置。`outside` 表示在這個索引範圍內未命中。「雙語均唯一」按來源文書、引用範圍和目標條號去重，兩個語文都要實際提述並各自唯一命中。它並不表示每次提述都對應同一句。

```sh
gzip -dc results/addresses.tsv.gz | awk -F '\t' '$1 == "31840" && $4 == "self"'
```

[覆核表](../results/lookup-review.tsv)逐次複製 `outside` 及 `ambiguous` 的原始查找欄位，保留多次出現的同一條號。`multiple` 列出全部候選位置。`unreviewed` 表示尚無可用的人工標註。其餘連結由 [scripts/scopes.py](../scripts/scopes.py) 根據 [data/scope-checks.tsv](../data/scope-checks.tsv) 產生。以來源文書、語文、區塊和目標條號作鍵，原件和候選檔案的 SHA-256 都必須相符。`context` 是用來判讀範圍的另一個區塊，`candidate` 和 `candidate_lang` 指覆核對象。`position` 為其文字區塊，按 1 開始編號。整期公報另用 `page` 記 PDF 頁序，`printed_page` 記印刷頁碼。

`amendment`、`adoption`、`parallel` 分別對照被修改文書、核准文本及另一語文。這三種須在候選文本的首個附件前有唯一相符的條號。`annex` 要求在附件內，`repeal` 只接受明列範圍的註記。`point` 指同一文本的編號項目。`volume` 是人工核對的原刊頁碼。`scripts/evidence.py --local` 另讀本機文字，核對上下文的關鍵字及編號項目。頁碼和語義判讀沒有交給 Lean 推斷。[研究報告第二十四節](../REPORT.md#lookup)列出具體例子。

```sh
awk -F '\t' '$1 == "19401" || $1 == "9367"' results/lookup-review.tsv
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

本機另外可執行 `.cache/env/bin/python tests/replay.py`，用現有《基本法》來源和合成目錄在隔離資料夾重建，測試資料遭改動後是否會拒絕通過。安裝 Google Chrome 及 Python 的 playwright 後可用 `.cache/env/bin/python tests/browser.py` 在無網絡模式測試畫面。這兩項需要本機原文，未列入只使用儲存庫檔案的 CI。另可執行 `python3 tests/portable.py`，用 Chrome 和 Playwright 在隔離目錄只讀 Git 隨附的資料，測試選讀、全文搜尋、條文跳轉、命令列查詢和損壞檔案的處理。

可在同一個 Python 環境安裝 Playwright 的 Firefox 和 WebKit，重跑離線選讀測試。兩者都會切換語言、即時重新載入頁面，並確認閱讀器會拒絕已損壞的文字。WebKit 的模擬離線模式也會阻止開啟本機檔案，因此測試改為攔截所有 HTTP 及 HTTPS 請求。三種瀏覽器的測試均檢查頁面所發出的請求只使用 `file:`。

```sh
python3 -m playwright install firefox webkit
python3 tests/portable.py --engine firefox
python3 tests/portable.py --engine webkit
```

<a id="reader-zip"></a>
### 匯出離線文字版

完整生成 `site/local/` 並將核查結果提交 Git 後，在儲存庫執行 `python3 scripts/pack_reader.py`。輸出為 `.cache/macau-law-reader-<短提交碼>.zip` 及同名的 `.sha256` 檔案。打包器使用目前 Git 提交的檔案、核查紀錄及校驗碼。它逐份驗證指定的文字分段，並在 ZIP 的 `site/index.html` 加上 `data-text-only` 標記，隱藏未隨附的本機 PDF 連結。未列入清單的快取、原始 PDF 和還原模組不會打包。

解壓整個 ZIP，開啟 `site/index.html`。例如在「全部來源」勾選「搜尋本機全文」，搜尋「故現宜訂定權限」，便可在離線選讀範圍以外找到[第 545/99/M 號訓令](../site/index.html#law/18081)。要核對原件可使用頁內的官方連結。若要重新收集原件、生成本機 PDF 連結，請在原始 Git 儲存庫執行完整流程。

### 正文與附則同號

`python3 scripts/lookup.py 17332 --article 11 --text` 定位到正文。要查看附則內的第 11 點，可從[這個位置](../site/index.html#law/17332?passage=appendix)開始。這份規章的編號規則只適用於指定標題，並要求在附則前依次出現 1 至 89，另有 16 個有序附則。只索引兩層各自的標題，排除文末重複目錄。中文第 73 條的例外還需原段落的 SHA-256 相符。葡文只把「número … deste Regulamento」這種明示正文編號加入同法查找。[核查說明](../REPORT.md#navigation)另有原刊頁碼。

### 合併標題與條號後綴

```sh
python3 scripts/lookup.py 17210 --article 1335 --text
python3 scripts/lookup.py 17551 --article 652-C --text
```

第一項定位到涵蓋第 1335 條的合併標題及其廢止註記。第二項定位到第 652-C 條，與第 652 條及其他字母後綴分開。取文需要本機快照。遇到標題內額外的空格、控制字元或註腳時，只有條號索引會正規化，原始位元組保持不變。
