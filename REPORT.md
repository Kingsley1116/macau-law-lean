# 澳門法例核查報告

[返回專案](README.md) · [研究頁面](site/index.html#research) · [機器可讀數據](results/release.json)

本報告區分原文觀察、法律解讀與條件推論。計數以同一版本的核查紀錄為準。跨語文比對可能反映引文範圍、排版或抽取方式，同一文書亦可觸發多項提示，不能把提示加總成法律錯誤數量。

## 一、最低提名人數上升，佔比反而下降

[《基本法》附件一原文](https://bo.dsaj.gov.mo/bo/i/1999/leibasicacn/default.asp#an1)與[葡文修正案](https://bo.dsaj.gov.mo/bo/i/1999/leibasicapt/default.asp#c10)分別提供兩組數字。原文第二、四條與 2012 年修正案第一、二條的比較如下。

| 文本 | 委員人數 | 聯合提名下限 | 所佔比例 | 六組剛達標後餘額 |
|---|---:|---:|---:|---:|
| 原文 | 300 | 50 | 16⅔% | 0 |
| 2012 年修正案 | 400 | 66 | 16½% | 4 |

每名委員只可提名一人。若提名人均有效且互不重疊，七組在任一版本都需要超過委員總數。六組在算術上可行。修正案的 66 人少於 400 的六分之一，若程式直接把門檻寫成「至少六分之一」，便會錯誤地排除 66 人。這項比較沒有判定候選人資格或個別選舉結果。

[Lean 定理](MacauLaw/Annex.lean)以交叉相乘證明比例，避免小數近似，並對任意自然數組數證明上限。

## 二、開會、通過及重新通過的分母

[《基本法》第七十七條](https://bo.dsaj.gov.mo/bo/i/1999/leibasicacn/default.asp#a77)使用兩種不同的比較。開會法定人數包括全體的一半，一般通過要求超過全體的一半。[第五十一條](https://bo.dsaj.gov.mo/bo/i/1999/leibasicapt/default.asp#a51)的原案重議另有規定。

按[附件二的修正案](https://bo.dsaj.gov.mo/bo/i/1999/leibasicacn/default.asp#c11)取 33 席，假設全部席位、出席及表決均有效。

| 出席 | 贊成 | 開會 | 一般過半 | 再次通過原案所需的三分之二 |
|---:|---:|:---:|:---:|:---:|
| 16 | 16 | 否 | 否 | 否 |
| 17 | 16 | 是 | 否 | 否 |
| 17 | 17 | 是 | 是 | 否 |
| 33 | 21 | 是 | 是 | 否 |
| 33 | 22 | 是 | 是 | 是 |

恰有 17 人出席時，一人不投贊成票就不足一般多數。若換成假設的偶數總席位，即使剛達開會法定人數的出席者全數贊成，仍然不足一般多數。這是一項抽象規則測試，沒有就空缺席位應否計入分母作法律判斷。

[修改測試條件](site/index.html#lab) · [一般命題](MacauLaw/Constitution.lean) · [33 席的結論](MacauLaw/Annex.lean)

## 三、點擊位置不同，兩種文字可以相同

第 7/2025 號法律所重新公布的第 3/2000 號法律文本，第三十二條第一款涉及公共實體的合作。對讀[中文](https://bo.dsaj.gov.mo/bo/i/2025/28/lei07_cn.asp)及[葡文](https://bo.dsaj.gov.mo/bo/i/2025/28/lei07.asp)，兩份文字都提及《基本法》第五十條第（十五）項及第六十四條第（六）項。

中文 HTML 在第一個條號設連結，指向 `#a50`。葡文把連結放在第二個條號，指向 `#a64`。只對比網址會看見差異。覆核兩邊可見的條號後，這個例子只支持「兩種語文的導覽覆蓋不同」。沒有理由據此更改法律文字。

可在[目錄紀錄 45888](site/index.html#law/45888)查閱。整份文件還有其他引用，逐檔集合和單一段落的觀察須分開。

## 四、只有五十條的法例為何出現第一百三十條？

[第 5/2026 號法律中文本](https://bo.dsaj.gov.mo/bo/i/2026/13/lei05_cn.asp)第四十六條修訂第 8/2021 號法律。引號內的第一百二十四條、第一百三十條屬於被改動的文本。[葡文版](https://bo.dsaj.gov.mo/bo/i/2026/13/lei05.asp)也把這兩條置於修改條文的引號內。

若把引文中的「本法律」解作最外層文件，程式便會在只有五十條的修法文件內尋找過百的條號。解析器會對可辨識的修訂引文記錄 `quoted`，暫不加入主文件的缺號判定。應沿[被修訂法規的版本紀錄](https://search.bo.dsaj.gov.mo/zh-mo/legismac/type/LEI/number/8/2021)繼續核查。

[目錄紀錄 46531](site/index.html#law/46531) · [解析器](scripts/parse.py) · [測試](tests/test_pipeline.py)

## 五、公布日期與開始施行的日期

[第 17/2026 號法律](https://bo.dsaj.gov.mo/bo/i/2026/47/lei17_cn.asp)於 2026 年 11 月 23 日公布。[葡文第六十四條](https://bo.dsaj.gov.mo/bo/i/2026/47/lei17.asp)和中文第六十四條均明列 2027 年 6 月 1 日為生效日期。[搜法易](https://search.bo.dsaj.gov.mo/zh-mo/legismac/type/LEI/number/17/2026)快照的「生效狀況」簡標為「生效」，備註則列明上述日期。

以明示條款為唯一時間假設，2026 年 12 月 12 日及 2027 年 5 月 31 日尚未達到起點，2027 年 6 月 1 日才達到。程式將標記、日期與查詢日分開。沒有將簡標當成某日已生效的證明，也沒有預測日後會否修法。

[目錄紀錄 47225](site/index.html#law/47225) · [時間模型](MacauLaw/Transitions.lean) · [雙語日期抽取](scripts/dates.py)

### 同一個標記，三種日期關係

[比較搜法易標記的起止日期](site/index.html#research/periods)。在本次快照中，有 332 個「生效」或「部份生效」標記同時列出完整的起日和末日，其中一個是部分生效。以 **2026 年 12 月 12 日** 為比較日，兩端都計入區間。

| 比較日所處位置 | 筆數 | 覆核例子 |
| --- | ---: | --- |
| 早於起日 | 12 | [第 282/2026 號行政長官批示](site/index.html#law/47204?lang=cn&pos=5)的[標記](https://search.bo.dsaj.gov.mo/zh-mo/legismac/type/DESCE/number/282/2026)由 2026-12-20 起。 |
| 落在區間內 | 316 | [第 130/2026 號行政長官批示](site/index.html#law/46696)的[標記](https://search.bo.dsaj.gov.mo/zh-mo/legismac/type/DESCE/number/130/2026)列 2026-06-03 至 2029-06-02，並註明部分生效。 |
| 遲於末日 | 4 | [第 64/2023 號經濟財政司司長批示](site/index.html#law/44335?lang=cn&pos=7)的[標記](https://search.bo.dsaj.gov.mo/zh-mo/legismac/type/DESSEF/number/64/2023)列 2023-08-25 至 2025-08-24。 |

[2026 年原刊](https://images.bo.dsaj.gov.mo/bo/ii/2026/46/despce-282-2026.pdf#page=2)與[2023 年原刊](https://images.bo.dsaj.gov.mo/bo/ii/2023/34/despsef-64-2023.pdf#page=2)各自的第三點明列產生效力的起日。表中的起止日期取自搜法易。第三點寫了起日，不能據此把表中末日也當成該點的原文。

[對照表](results/periods.tsv.gz)只比較有明示區間的標記。日期落在範圍內不能推定該文書所有條文均適用，日期落在範圍外也不回答後來有沒有續期或修改。把比較日改為 [2025 年 8 月 24 日](site/index.html#research/periods?day=2025-08-24&range=inside)，再試[翌日](site/index.html#research/periods?day=2025-08-25&range=after)，可檢查最後一天是否計入。

## 六、達到缺席次數，不會自動失去議員資格

[第八十一條](https://bo.dsaj.gov.mo/bo/i/1999/leibasicacn/default.asp#a81)第（三）項區分連續五次和間斷十五次缺席，同時涉及主席同意及合理解釋。即使假設兩者均欠缺，仍須考慮條文首句要求的立法會決定。模型不以數字門檻代替該決定。第（五）項的三十日亦已另作邊界測試。

[對照葡文](https://bo.dsaj.gov.mo/bo/i/1999/leibasicapt/default.asp#a81) · [Lean 證明](MacauLaw/Continuity.lean)

## 七、兩個日期相差十五年，原因是比較了不同法規

第 26/2024 號法律整合多份舊法。第一次比對[中文公報](https://bo.dsaj.gov.mo/bo/i/2025/01/lei26_cn.asp)與[葡文公報](https://bo.dsaj.gov.mo/bo/i/2025/01/lei26.asp)時，中文抽到 1978 年 6 月 1 日，葡文抽到 1993 年 1 月 1 日。回到附件逐段檢查，前者屬第 15/78/M 號法令，後者屬第 17/92/M 號法律。兩個日期在兩種語文都找得到。

初版只辨識中文「自…日起」及葡文現在式，漏掉「於…日」與將來式。修正後，日期表另列附件來源，主文件比較只採第一份已辨識附件之前的獨立日期。這是一個抽取錯誤的實例。未能辨識的分界、其他整合文本或相對期限仍需人工覆核。

[目錄紀錄 45419](site/index.html#law/45419) · [測試案例](tests/test_pipeline.py)

## 八、三個月平均時薪，為何兩種算法可以得出相反結論？

[第 5/2020 號法律原刊](https://images.bo.dsaj.gov.mo/bo/i/2020/17/lei-5-2020.pdf)第 3903 至 3904 頁列出第四條的金額。公報網站的[網頁版](https://bo.dsaj.gov.mo/bo/i/2020/17/lei05_cn.asp)已納入修訂。若要研究 2021 年的數字，單看網頁上的年份會把修訂後的金額帶回過去。

| 生效日 | 原刊 | 每月 | 每週 | 每日 | 每小時 |
|---|---|---:|---:|---:|---:|
| 2020-11-01 | [第 5/2020 號法律第四、十二條](https://images.bo.dsaj.gov.mo/bo/i/2020/17/lei-5-2020.pdf) | 6,656 | 1,536 | 256 | 32 |
| 2024-01-01 | [第 19/2023 號法律第一、二條](https://images.bo.dsaj.gov.mo/bo/i/2023/51/lei-19-2023.pdf) | 7,072 | 1,632 | 272 | 34 |
| 2026-01-01 | [第 14/2025 號法律第一、二條](https://images.bo.dsaj.gov.mo/bo/i/2025/52/lei-14-2025.pdf) | 7,280 | 1,680 | 280 | 35 |

單位為澳門元。表中日額按正常工作時間八小時上限列示。各列數字存在算術關係，不能據以任意更改計薪方式。亦可對照[勞工事務局簡介](https://www.dsal.gov.mo/zh_tw/standard/FAQ.html)。

以下只試第四條第一款（五）項及第四款（一）項。假設勞動關係在第二條適用範圍內，按實際生產結果單獨計酬，報酬已按第三條界定。以 2026 年 7 月為當月。兩例當月均為每小時 32 元，低於 35 元。測試的問題是加入前兩個月後能否滿足條文所列條件。

| 例 | 5 月報酬及工時 | 6 月報酬及工時 | 7 月報酬及工時 | 總報酬 ÷ 總工時 | 三個時薪等權平均 |
|---|---|---|---|---|---|
| 甲 | 5,760 元／160 小時 | 5,760 元／160 小時 | 2,560 元／80 小時 | 14,080 ÷ 400 = **35.2** | 34⅔ |
| 乙 | 2,960 元／80 小時 | 2,960 元／80 小時 | 5,120 元／160 小時 | 11,040 ÷ 320 = **34.5** | 35⅓ |

原刊第 3904 頁的算法是合計基本報酬，再除以該三個月實際提供工作的時數。甲達標、乙未達標。等權平均把不同工時視為同樣重要，兩例結論都會反轉。Lean 用整數交叉相乘核對，免受顯示小數影響。報酬及時數只接受整數。若當月未達標、需合計的三個月橫跨調薪日，模型留待覆核。未處理組合計薪、補償額及其他個案條件。

[改動數字](site/index.html#lab/wage) · [Lean 模型及兩個反例](MacauLaw/MinimumWage.lean) · [核對中葡原刊與程式](tests/official.py)

## 九、明明選了第 327 號，為何讀到第 326 號？

在[2011 年第 43 期第二組葡文目錄](https://bo.dsaj.gov.mo/bo/ii/2011/43/bo43.asp)的快照中，第 327/2011 號行政長官批示連到 [#326](https://bo.dsaj.gov.mo/bo/ii/2011/43/despce.asp#326)。頁內該處的標題為第 326 號，緊接在後的 [#327](https://bo.dsaj.gov.mo/bo/ii/2011/43/despce.asp#327) 標題才是第 327 號。[中文目錄](https://bo.dsaj.gov.mo/bo/ii/2011/43/bo43_cn.asp)直接指向[第 327 號](https://bo.dsaj.gov.mo/bo/ii/2011/43/despce_cn.asp#327)。

本機索引保留原連結及原目標標題，按同頁唯一匹配的完整標題調整閱讀位置。這是可重查的網頁定位差異。程式只改自己的索引，不改任何原文。即使兩個連結指向相同檔案、原始 SHA-256 完全相同，讀到的文書仍可不同。

[目錄紀錄 31274](site/index.html#law/31274) · [定位核對表](results/targets.tsv.gz) · [定位規則](scripts/targets.py)

## 十、寫着第六十四條，連結卻指向第六十五條

2009 年第 26 期第二組有四份行政長官批示，首段都提到《基本法》第五十、第六十二及第六十四條。下表核對最後一個提述的可見文字與 HTML 連結結尾。每個連結都可直接查看相應批示。

| 批示 | 中文所寫 | 中文連結 | 葡文所寫 | 葡文連結 |
|---|---:|---|---:|---|
| [231/2009](site/index.html#law/28258) | 64 | [#a65](https://bo.dsaj.gov.mo/bo/ii/2009/26/despce_cn.asp#231) | 64 | [#a64](https://bo.dsaj.gov.mo/bo/ii/2009/26/despce.asp#231) |
| [232/2009](site/index.html#law/28259) | 64 | [#a65](https://bo.dsaj.gov.mo/bo/ii/2009/26/despce_cn.asp#232) | 64 | [#a64](https://bo.dsaj.gov.mo/bo/ii/2009/26/despce.asp#232) |
| [234/2009](site/index.html#law/28261) | 64 | [#a65](https://bo.dsaj.gov.mo/bo/ii/2009/26/despce_cn.asp#234) | 64 | [#a64](https://bo.dsaj.gov.mo/bo/ii/2009/26/despce.asp#234) |
| [235/2009](site/index.html#law/28262) | 64 | [#a65](https://bo.dsaj.gov.mo/bo/ii/2009/26/despce_cn.asp#235) | 64 | [#a64](https://bo.dsaj.gov.mo/bo/ii/2009/26/despce.asp#235) |

[該期公報原刊](https://images.bo.dsaj.gov.mo/bo/ii/2009/26/bo-ii-26-2009.pdf#page=9)可用來核對印刷文字。僅檢查「目標是否存在」會錯過此例，因為[第六十四條](site/index.html#basic/64)和[第六十五條](site/index.html#basic/65)都存在。

建議核對中文網頁的連結位置。若希望點擊時打開文字所指的條文，可把連結結尾改為 `#a64`，保留其餘文字。這四筆同在一份 HTML 內，可能共用同一個排版來源。它們不能當作四個不同的法律問題。

[Lean 模型](MacauLaw/Corrections.lean)只在兩個可見條號相同、對照語文連結亦相同、條號在 1 至 145 範圍且待核連結不同時提出建議。模型證明建議滿足這些限制，不判斷授權依據是否充分。[原件測試](tests/official.py)負責核對輸入。

## 十一、上市公司與交易所的定義互相引用

[第 51/2012 號行政長官公告](https://bo.dsaj.gov.mo/bo/i/2012/49/aviso51_cn.asp)公布澳門與牙買加關於稅收信息交換的協定。第四條第一款第（十二）及（十三）項分別定義上市公司和認可的證券交易所。[葡文](https://bo.dsaj.gov.mo/bo/i/2012/49/aviso51.asp)相應條文是 l）及 m）項。

上市公司的定義提到上市地點。交易所的定義則涉及監管規則如何防範企業冒充上市公司。後一處用語出現在防範規定中。只看到兩個方向的提述，不能斷定必須先知道甲才能定義乙，又必須先知道乙才能定義甲。

文字處理器列出候選定義及提述方向。[Lean](MacauLaw/Definitions.lean)重建互相指向的邊，保證每一對都有相反方向的邊。詞形識別和法律語義仍需人工覆核。

[目錄紀錄 32628](site/index.html#law/32628) · [定義關係](results/definitions.tsv.gz)

## 十二、同樣叫「更正」，為何要比對日期？

[2015 年第 36 期第一組葡文目錄](https://bo.dsaj.gov.mo/bo/i/2015/36/bo36.asp)列出對第 453/2014 號行政長官批示的更正。快照中的連結卻通往[第 28 期另一份更正](https://bo.dsaj.gov.mo/bo/i/2015/28/rectif01.asp)。兩頁的標題同為 *Rectificação*。只比對標題會把七月的原刊配給九月的目錄。

| 原刊 | 刊登日期 | 頁碼 | 所更正的批示 |
|---|---|---:|---|
| [第 28 期 PDF](https://images.bo.dsaj.gov.mo/bo/i/2015/28/rectif-1-28-1-2015.pdf) | 2015-07-13 | 575 | 第 117/2015 號 |
| [第 36 期 PDF](https://images.bo.dsaj.gov.mo/bo/i/2015/36/rectif-1-36-1-2015.pdf) | 2015-09-07 | 771 | 第 453/2014 號 |

[第 36 期中文頁面](https://bo.dsaj.gov.mo/bo/i/2015/36/rectif01_cn.asp)的語文切換連結通往[同一期的葡文頁面](https://bo.dsaj.gov.mo/bo/i/2015/36/rectif01.asp)。核查用刊登日期排除不同期的同名文書，再按兩種文字所連的 PDF 核對頁碼和批示編號。這項觀察只涉及索引定位。

[第 36 期紀錄](site/index.html#law/36600) · [第 28 期紀錄](site/index.html#law/36350) · [原件重驗](tests/official.py)

## 十三、查不到第二條，是因為查了哪份文書？

[第 73/2005 號經濟財政司司長批示](https://bo.dsaj.gov.mo/bo/i/2005/48/despsef_cn.asp#73)修改一份規章的第十八、十九條。第十九條提到本規章第二、三、七、十二及十八條。從[原刊 PDF](https://images.bo.dsaj.gov.mo/bo/i/2005/48/despsef-73-2005.pdf)可看到修訂範圍。

如果只在修訂批示的頁面查找，五個條號中只有第十八條命中。批示第一款指向第 55/2004 號批示核准的規章。在該規章的[中文網頁](https://bo.dsaj.gov.mo/bo/i/2004/20/despsef_cn.asp#55)與[葡文網頁](https://bo.dsaj.gov.mo/bo/i/2004/20/despsef.asp#55)中，上述五個條號各有一個位置。網頁可整合後來修訂，這項查找未重建 2005 年的整份適用文本。

[證據表](results/addresses.tsv.gz)保留四次 `outside` 的初次結果，方便追查為甚麼單一檔案的範圍太窄。[Lean](MacauLaw/References.lean)證明，搜尋範圍不完整時，查無結果不能推出條文不存在。

[修訂批示](site/index.html#law/24098) · [受改規章](site/index.html#law/22423)

<a id="air"></a>

## 十四、航班協定的第二條有第二款嗎？

[第 2/2002 號行政長官公告](https://bo.dsaj.gov.mo/bo/i/2002/03/aviso02_cn.asp)公布澳門與柬埔寨的航班協定。對照[葡文頁面](https://bo.dsaj.gov.mo/bo/i/2002/03/aviso02.asp)後，再從原刊三個語文版本逐頁核對下列兩處。括號內為款號，頁碼均為公報印刷頁碼。

| 協定位置 | 中文所引 | 葡文所引 | 英文所引 |
|---|---|---|---|
| [第 4 條第 4 款](site/index.html#law/20250?article=4) | [2(2) · 第 51 頁](https://images.bo.dsaj.gov.mo/bo/i/2002/03/avce-2-2002.pdf#page=3) | [3(2) · 第 57 頁](https://images.bo.dsaj.gov.mo/bo/i/2002/03/avce-2-2002.pdf#page=9) | [3(2) · 第 65 頁](https://images.bo.dsaj.gov.mo/bo/i/2002/03/avce-2-2002.pdf#page=17) |
| [第 12 條第 3 款](site/index.html#law/20250?article=12) | [4 · 第 54 頁](https://images.bo.dsaj.gov.mo/bo/i/2002/03/avce-2-2002.pdf#page=6) | [6 · 第 61 頁](https://images.bo.dsaj.gov.mo/bo/i/2002/03/avce-2-2002.pdf#page=13) | [6 · 第 69 頁](https://images.bo.dsaj.gov.mo/bo/i/2002/03/avce-2-2002.pdf#page=21) |

第一處討論對行使權利附加條件。中文[第二條及第三條](https://images.bo.dsaj.gov.mo/bo/i/2002/03/avce-2-2002.pdf#page=2)分別處理公約規定和權利的授予。第二條只有一段，未見編號第二款。第三條有第二款，且第六條第一款也引用第三條第二款。核查器需要保留「條」以下的「款」，才能顯示兩個目標的結構差異。

第二處談到經營許可。第四條和第六條都存在，前者關於指定和許可，後者關於撤銷或暫停許可。即使每邊都查到一個條文，仍有必要對照文字。

協定末段的[中文](https://images.bo.dsaj.gov.mo/bo/i/2002/03/avce-2-2002.pdf#page=8)、[葡文](https://images.bo.dsaj.gov.mo/bo/i/2002/03/avce-2-2002.pdf#page=15)及[英文](https://images.bo.dsaj.gov.mo/bo/i/2002/03/avce-2-2002.pdf#page=23)均指明四種文本同等作準，解釋有分歧時以英文文本為準。本研究沒有校勘高棉文。生效日期另見[第 27/2009 號行政長官公告](https://bo.dsaj.gov.mo/bo/ii/2009/41/aviso27_cn.asp#27)。以上只描述原刊的兩處文字差異，未決定任何具體權利，亦沒有更改公報文字。

**可重現的查找方式**　對兩份條號排列相同、每個條號只出現一次的網頁，先按條分組，再比較提述數量相同的段落集合。每個相同條號逐次抵銷，重複引用仍保留次數。兩邊各剩一次且號碼不同才列為線索。語序不同、引用其他法規、印刷格式和解析失誤都可能影響結果，仍須回讀原文。

[比對輸入](results/passages.tsv.gz) · [Lean 檢查](MacauLaw/Paired.lean) · [三語原刊重驗](tests/official.py) · [線索清單](site/index.html#research?kind=paired_passage)

<a id="payments"></a>

## 十五、九筆分期相加，哪一欄符合列明的總額？

[第 200/2014 號行政長官批示](site/index.html#law/34815)的疫苗供應合同分三個年度支付。每個年度有三筆分屬不同供應商的金額，應逐筆保留。兩邊都列明總額為 40,082,200.00 澳門元。翻到[原刊第 452 頁](https://images.bo.dsaj.gov.mo/bo/i/2014/28/despce-200-2014.pdf)，首家供應商 2016 年那一筆的千位數字不同。[中文網頁](https://bo.dsaj.gov.mo/bo/i/2014/28/despce_cn.asp#200)和[葡文網頁](https://bo.dsaj.gov.mo/bo/i/2014/28/despce.asp#200)也保留這個差異。

| 核算項目（澳門元） | 中文 | 葡文 |
|---|---:|---:|
| 首家供應商 2016 年 | 432,233.30 | 433,233.30 |
| 其餘八筆合計 | 39,649,966.70 | 39,649,966.70 |
| 九筆合計 | 40,082,200.00 | 40,083,200.00 |
| 合計減列明總額 | 0.00 | +1,000.00 |

[Lean 定理](MacauLaw/Instalments.lean)用百分之一澳門元的整數計算。如果列明總額及另外八筆正確，要使加總相符，該筆只可能是 432,233.30。這是假設其餘數字不變的算術結論。原刊本身無法證明合同價、付款額、是否有後續調整或應如何處理。

機器核算只選中葡網頁均能辨識單一總額和最少兩筆分期、年份逐行一致的行政長官批示。只比較年份及金額的排列，沒有以翻譯或名稱猜測供應商身分。總數相符仍可能有兩筆差額互相抵銷，故另外核對每一行。單獨附件、沒有同時列明總額及分期、不能辨識金額格式等情況不納入。

[逐筆數據](results/instalments.tsv.gz) · [核算結果](results/balances.tsv.gz) · [抽取條件](scripts/instalments.py) · [逐項原刊測試](tests/official.py)

## 十六、原刊內的差異與網頁上的錯位

第 355/2009 號行政長官批示第一款，[原刊第 1493 頁](https://images.bo.dsaj.gov.mo/bo/i/2009/38/despce-355-2009.pdf#page=2)的[中文](https://bo.dsaj.gov.mo/bo/i/2009/38/despce_cn.asp#355)金額為 1,284,400.00 澳門元，[葡文](https://bo.dsaj.gov.mo/bo/i/2009/38/despce.asp#355)為 1,282,400.00 澳門元。各欄以文字表示的金額與該欄的阿拉伯數字吻合，兩欄仍相差 2,000 澳門元。未見可像上一例般加總的分期，不能憑兩個數值選定其中一個。

另一組差異只在本次取得的網頁重現。對照 2010 年第 27 期第二組的[中文網頁](https://bo.dsaj.gov.mo/bo/ii/2010/27/despsef_cn.asp#90)、[葡文網頁](https://bo.dsaj.gov.mo/bo/ii/2010/27/despsef.asp#90)及兩份原刊，中文網頁與各自原刊相符，葡文網頁標題下的機關與款額卻互換。

| 經濟財政司司長批示 | 原刊中葡共同的機關與金額（澳門元） | 葡文網頁快照的機關與金額（澳門元） |
|---|---|---|
| [90/2010](site/index.html#law/29696) | [澳門監獄，17,000 · 第 7389 頁](https://images.bo.dsaj.gov.mo/bo/ii/2010/27/despsef-90-2010.pdf) | 文化局，184,000 |
| [91/2010](site/index.html#law/29697) | [文化局，184,000 · 第 7390 頁](https://images.bo.dsaj.gov.mo/bo/ii/2010/27/despsef-91-2010.pdf) | 澳門監獄，17,000 |

這組比較說明，先檢查兩種文字的標題、網址和錨點，仍然可能讀到不同內容。研究索引保留快照中的編號和文字，附原刊頁碼供覆核。沒有把網頁內容對調回去，亦沒有對實際撥款作出推論。

<a id="series"></a>

## 十七、期號和日期都相同，為甚麼只有第 74 號？

在[第 75/2001 號經濟財政司司長批示](site/index.html#law/20126)的中葡目錄紀錄中，日期是 2001 年 12 月 26 日，刊期是第 52 期第二組。兩個目錄轉址都要求定位到 `#75`。但[第二組中文頁](https://bo.dsaj.gov.mo/bo/ii/2001/52/despsef_cn.asp#75)和[第二組葡文頁](https://bo.dsaj.gov.mo/bo/ii/2001/52/despsef.asp#75)只有第 74/2001 號批示，內容涉及核數師暨會計師註冊委員會。

查同一期的[第一組中文目錄](https://bo.dsaj.gov.mo/bo/i/2001/52/bo52_cn.asp)和[葡文目錄](https://bo.dsaj.gov.mo/bo/i/2001/52/bo52.asp)，第 75/2001 號的摘要才與原紀錄相符。[原刊第 2364 頁](https://images.bo.dsaj.gov.mo/bo/i/2001/52/despsef-75-2001.pdf)同時載有組別、日期、編號和中葡兩欄正文。閱讀器保留目錄的組別及原連結，正文循第一組目錄定位。核查程式重新讀取兩份目錄的完整摘要，並檢查目的地的標題、刊登日期和原刊 PDF。這項差異出現在目錄定位，沒有理由改動批示文字。

還有兩種看似相同的失效連結，處理方法不同。

- [第 64 號](site/index.html#law/19056)和[第 65 號廉政專員批示](site/index.html#law/19055)仍在同一網頁。原連結使用 `ccc64` 和 `ccc65`，公報則以 [`ccac1` 和 `ccac2`](https://bo.dsaj.gov.mo/bo/ii/2000/41/avisosoficiais_cn.asp#ccac1)標記兩個唯一標題。取文時在下一個具名標題前停止。
- [第 10/GSS/99 號批示](site/index.html#law/18463)的連結指向掃描檔入口。[第 7 期第二組第 501 頁](https://images.bo.dsaj.gov.mo/bo/ii/2000/07/extractos-7-2000.pdf#page=3)將第 9、10/GSS/99 號和第 2、3、4/GSS/2000 號分兩段刊載。五份批示共用這一頁摘錄，不能把整頁當作其中任何一份的全文。離線頁碼與覆核過的檔案雜湊綁定。

<a id="civil"></a>

## 十八、從第 1327 條到第 1372 條，為何中間單列一條？

[《民法典》中葡對讀](site/index.html#law/17210)可以查到 2,116 個獨立條號。兩份網頁還各有三個合併標題。若把它們當成一般文字，搜尋第 1335 條就會失敗。若把三個標題展開成 45 篇正文，又會讓人以為網頁仍載有每條的完整規定。

| 現在網頁的標題 | 號碼數 | 核對原刊 |
|---|---:|---|
| [1327–1329](site/index.html#law/17210?article=1327) | 3 | [第 14/2017 號法律第七十二條，印刷頁 1136](https://images.bo.dsaj.gov.mo/bo/i/2017/34/lei-14-2017.pdf#page=35) |
| [1330–1336](site/index.html#law/17210?article=1335) | 7 | 同上 |
| [1337](site/index.html#law/17210?article=1337) | 1 | [第 18/2022 號法律第四十二條，印刷頁 2244](https://images.bo.dsaj.gov.mo/bo/i/2022/52/lei-18-2022.pdf#page=18) |
| [1338–1372](site/index.html#law/17210?article=1350) | 35 | [第 14/2017 號法律第七十二條](site/index.html#law/38949?article=72) |

2017 年的條文把首兩行合寫為第 1327 至 1336 條，另列第 1338 至 1372 條。這兩段都不含第 1337 條。該條單獨列在 [2022 年的廢止條文](site/index.html#law/43791?article=42)。表中第 1337 條已計入 2,116 個獨立條號。

[Lean 證明](MacauLaw/Provisions.lean)對任意自然數核對三組註記和 2017 年兩個區間的成員是否相同，另算出三組合共 45 個號碼。[回歸測試](tests/official.py)從兩份法典網頁重取條號，再核對兩份法律原刊所列的數字。每個 1 到 2161 的整數在兩種語文都能找到唯一位置。合併標題只佔一處，點選該組任一號碼都會讀到相同的註記。這個核查不重建廢止前的條文，也不判斷某一日的適用法律。

核對版本還要區分兩個日期。法典目錄紀錄列 1999 年 8 月 2 日，[法典正文資料框](https://bo.dsaj.gov.mo/bo/i/99/31/codcivcn/codciv0001.asp)列 8 月 3 日。正文的日期與[第 39/99/M 號核准法令](https://bo.dsaj.gov.mo/bo/i/99/31/codcivcn/declei39.asp)所在的第 31 期副刊相符。閱讀器保留正刊和副刊的日期，沒有用其中一個推算生效日。

<a id="procedure"></a>

## 十九、兩個第二款都在，談的是同一件事嗎？

[《民事訴訟法典》第 986 條第 3 款](site/index.html#law/17551?article=986)涉及對財產目錄提出的聲明異議。法官要裁判有關財產是否存在、羅列是否恰當。兩個語文版本在這裏都提到另一條的第二款。

| 第 986 條第 3 款所見 | 同一法典中該款的內容 | 1999 年原刊 |
| --- | --- | --- |
| [中文網頁](https://bo.dsaj.gov.mo/bo/i/99/40/codprocivcn/codprociv0001.asp)寫「第九百八十二條第二款」 | [第 982 條第 2 款](site/index.html#law/17551?article=982)規定債務另行編號，分開羅列。 | [印刷頁 4023，右欄](https://images.bo.dsaj.gov.mo/bo/i/99/40/dl-55-99.pdf#page=354) |
| [葡文網頁](https://bo.dsaj.gov.mo/bo/i/99/40/codprocivpt/codprociv0001.asp)寫「n.º 2 do artigo 981.º」 | [第 981 條第 2 款](site/index.html#law/17551?article=981)涉及何時指明證據，以及實行必要證明措施後的裁判。 | [印刷頁 3814，右欄](https://images.bo.dsaj.gov.mo/bo/i/99/40/dl-55-99.pdf#page=145) |

兩個目的條號在兩種語文都能找到。把第 986 條的提述逐個對消後，Lean 留下 982 和 981。逐頁查看原刊掃描，兩欄當年已分別印出這兩個號碼。法典網頁所連結的兩份更正中，[2000 年 1 月的更正](https://bo.dsaj.gov.mo/bo/i/2000/04/rectif01.asp)涉及第 652-C 條，[6 月的更正](https://bo.dsaj.gov.mo/bo/i/2000/23/rectif02_cn.asp)涉及第 583 條，未見指名第 986 條。這項比對沒有判定應採用哪一款，也沒有排除其他更正、修法或裁判。

同一案件在覆核表出現兩次。官方目錄編號 [17551](site/index.html#law/17551) 和 [17552](site/index.html#law/17552) 的日期均為 1999 年 10 月 4 日，兩者共用同一對正文，按語文分別核算的 SHA-256 也一致。此處只列作一例。兩個法典目錄均連往[第 55/99/M 號核准法令](site/index.html#law/17571)，其原刊在 10 月 8 日第一組第 40 期副刊。閱讀器把這份 PDF 標作核准法規的原刊，另列可含後來修訂的法典網頁。

```sh
.cache/env/bin/python scripts/lookup.py 17551 --article 986 --text --files
```

<a id="catalogue"></a>

## 二十、兩份目錄行數相同，為何還要補回兩個版本？

每種語文有 462 頁、46,121 行。只比對總數，會漏掉兩種不同的問題。第一，跨頁時最後一行可能在下一頁重現。第二，另一份目錄同一位置可能列了另一份文書。

| 快照中相鄰兩頁的交界 | 重複的文書 | 只出現在另一語文清單的官方編號 |
| --- | --- | --- |
| 中文第 260 及 261 頁 | 第 9/2002 號運輸工務司司長批示 | [20267](site/index.html#law/20267) 是第 9/2002 號行政長官批示。相同的數字屬於兩位不同的發文者。 |
| 葡文第 394 及 395 頁 | 第 7/GM/86 號批示 | [6883](site/index.html#law/6883) 是第 7/86/M 號法律，涉及消費稅。 |

第 20267 號紀錄的[中文](https://bo.dsaj.gov.mo/bo/ii/2002/05/despce_cn.asp#9)和[葡文](https://bo.dsaj.gov.mo/bo/ii/2002/05/despce.asp#9)都刊於 2002 年 1 月 30 日第二組。第 6883 號紀錄的[中文](https://bo.dsaj.gov.mo/bo/i/86/30/lei07_cn.asp)和[葡文](https://bo.dsaj.gov.mo/bo/i/86/30/lei07.asp)都列 1986 年 7 月 26 日。每對頁面的語文按鈕互相連接，標題符合當期目錄，兩邊另有同一個原刊 PDF 連結。因此補回前者的中文、後者的葡文。

這兩例顯示為何要保留[原始行序](results/listing.tsv.gz)。總共五處有編號文書在分頁交界整行重複，中文三處、葡文兩處。每一行都保留原始位置。補回的兩份正文列入版本表，沒有為它們編造目錄位置。這只描述本次收集的分頁狀態，不能確定哪一環節造成差異。網站更新後行序也可能改變。

## 二十一、兩個「條」字相連，少的是「及」、「至」，還是別的字？

「第八條第九條」和「第二十三條第二十六條」同樣缺少連接兩個條號的字。若一律補「及」，會把第二例的範圍改為兩個端點。若一律補「至」，又無法解釋後三例。[逐例對讀](site/index.html#law/41847)可切換五個年份，查看每個版本的來源。

| 文書及位置 | 中文網頁 | 中文原刊 | 葡文原刊 |
| --- | --- | --- | --- |
| [第 5/91/M 號法令第十條](site/index.html#law/10118?article=10) | [第八條第九條](https://bo.dsaj.gov.mo/bo/i/91/04/declei05_cn.asp) | [第八條及第九條，第 268 頁](https://images.bo.dsaj.gov.mo/bo/i/91/04/dl-5-91.pdf#page=21) | [artigos 8.º e 9.º，第 251 頁](https://images.bo.dsaj.gov.mo/bo/i/91/04/dl-5-91.pdf#page=4) |
| [第 6/92/M 號法令第三十五條第一款](site/index.html#law/10849?article=35) | [第二十三條第二十六條](https://bo.dsaj.gov.mo/bo/i/92/04/declei06_cn.asp) | [第二十三條至二十六條，第 280 頁](https://images.bo.dsaj.gov.mo/bo/i/92/04/dl-6-92.pdf#page=10) | [23.º a 26.º，第 276 頁](https://images.bo.dsaj.gov.mo/bo/i/92/04/dl-6-92.pdf#page=6) |
| [第 333/99/M 號訓令第十四條第一款](site/index.html#law/17456?article=14) | [第九條第一條ｂ項](https://bo.dsaj.gov.mo/bo/i/99/37/port333_cn.asp) | [第九條第一款 b 項，第 3450 頁](https://images.bo.dsaj.gov.mo/bo/i/99/37/pt-333-99.pdf#page=5) | [alínea b) do n.º 1 do artigo 9.º，同頁](https://images.bo.dsaj.gov.mo/bo/i/99/37/pt-333-99.pdf#page=5) |
| [第 407/2006 號行政長官批示引言](site/index.html#law/25576) | [第五十條第五十條](https://bo.dsaj.gov.mo/bo/i/2006/52/extra/despce_cn.asp#407) | [第五十條，特刊第 4 頁](https://images.bo.dsaj.gov.mo/bo/i/2006/52/extra/despce-407-2006.pdf#page=1) | [artigo 50.º，同頁](https://images.bo.dsaj.gov.mo/bo/i/2006/52/extra/despce-407-2006.pdf#page=1) |
| [第 40/2020 號社會文化司司長批示引言](site/index.html#law/41847) | [第五十四條第四條](https://bo.dsaj.gov.mo/bo/i/2020/19/despsasc_cn.asp#40) | [第五十四條第四條，第 4243 頁](https://images.bo.dsaj.gov.mo/bo/i/2020/19/despsasc-40-2020.pdf#page=1) | [n.º 4 do artigo 54.º，同頁](https://images.bo.dsaj.gov.mo/bo/i/2020/19/despsasc-40-2020.pdf#page=1) |

1992 年同一段的「第十五條A」對應葡文「15.º-A」。保留字母後，兩種文字的條號清單一致。即使如此，單看清單仍無法分辨「及」和「至」。2006 年的中文網頁在連結內外各寫一次「第五十條」。原刊同頁的第 406 號批示也引用這一條，故須從第 407 號的標題開始比對。

2020 年一例在印刷時已經如此。批示更改一項學位課程的教學場所總址。[葡文網頁](https://bo.dsaj.gov.mo/bo/i/2020/19/despsasc.asp#40)也指向第 10/2017 號法律《高等教育制度》[第五十四條](site/index.html#law/38914?article=54)第四款，其內容涉及修改課程的預先許可。[第四條](site/index.html#law/38914?article=4)談平等入學。可對照[法律原文](https://bo.dsaj.gov.mo/bo/i/2017/32/lei10_cn.asp)。這項比較說明兩個讀法所指的內容，未裁定哪個讀法具法律效力。

另外兩例可以說明這個檢查的局限。第 6/83/M 號法律及第 37/84/M 號法令修改《純利稅章程》時，中文譯本都把八個條號連寫，見 [1983 年 8 月 27 日第 1719 頁](https://images.bo.dsaj.gov.mo/bo/i/83/27/lei-6-83-cn.pdf#page=1)和 [1984 年 5 月 19 日第 1023 頁](https://images.bo.dsaj.gov.mo/bo/i/84/18/dl-37-84-cn.pdf#page=1)。這兩串列舉在印刷頁也沒有分隔符號。單憑相連的條號不能判定文字有誤。

[相連條號清單](site/index.html#research?kind=adjacent)標出同一段落連寫的兩個或以上完整條號。每串只列一次。程式保留網頁原文，沒有插入連詞、改換款號或補列第二十四及第二十五條。[驗證程式](tests/official.py)核對七份 PDF 的 SHA-256。表中前三份為掃描影像，讀法來自逐頁目視核對，後兩份另檢查 PDF 文字層。

## 二十二、同一個網頁可以代表兩次刊登嗎？

[目錄編號 28713](site/index.html#law/28713)的中葡標題都寫「13-A/90」，日期為 1990 年 5 月 15 日。翻到[當期副刊首頁](https://images.bo.dsaj.gov.mo/bo/i/90/20/bo-i-20-sup-90.pdf#page=1)，目錄和正文寫的都是「13/90」，事由是修改澳門組織章程。兩種文字的目錄連結則通往[編號 10253](site/index.html#law/10253)的網頁。[這次刊登的首頁](https://images.bo.dsaj.gov.mo/bo/i/91/10/leiar-13-90.pdf#page=1)列明更正重刊，日期為 1991 年 3 月 12 日。

快照保留兩個目錄鍵。1990 年的紀錄附整份副刊和被排除的連結，1991 年的紀錄有其本身的網頁和 PDF。這樣既可看到早一期所印的編號，亦可覆核後一次刊登的日期。比對結果沒有交代字母 A 從何而來。

對照另一個例子，[第 202/GM/89 號批示](site/index.html#law/39876)的正文網頁未能取得。[中文](https://bo.dsaj.gov.mo/bo/i/89/52/bo52_cn.asp#sup4)與[葡文](https://bo.dsaj.gov.mo/bo/i/89/52/bo52.asp#sup4)目錄的完整批示編號旁各有同一個 PDF 連結。[原刊第 7599 頁](https://images.bo.dsaj.gov.mo/bo/i/89/52/ds-202-89.pdf#page=1)可見日期、第四副刊及批示號碼。這裏可直接保留單篇 PDF，兩筆目錄紀錄共用一份檔案，沒有假定掃描本有兩個語文版本。

<a id="navigation"></a>

## 二十三、兩邊都寫 11 和 4，可以指向不同位置嗎？

[第 115/GM/99 號批示所載《澳門空中航行規章》](site/index.html#law/17332)的第 9 條第 3 款 a 項涉及執照持有人。兩種文本的網頁均標示這份規章已廢止。這裏研究 1999 年的歷史文本。

| | 中文 | Português |
| --- | --- | --- |
| [網頁上的引用](site/index.html#law/17332?passage=reference) | [第11條和附則4](https://bo.dsaj.gov.mo/bo/i/99/33/desp115_cn.asp) | [número 11 do Apêndice 4.º](https://bo.dsaj.gov.mo/bo/i/99/33/desp115.asp) |
| 1999 年 8 月 16 日原刊 | [第 3035 頁](https://images.bo.dsaj.gov.mo/bo/i/99/33/ds-115-99.pdf#page=78)也寫「和」 | [第 2963 頁](https://images.bo.dsaj.gov.mo/bo/i/99/33/ds-115-99.pdf#page=6)也寫「do」 |
| [正文第 11 條](site/index.html#law/17332?article=11) | [第 3036 頁](https://images.bo.dsaj.gov.mo/bo/i/99/33/ds-115-99.pdf#page=79)涉及執照的授予 | [第 2964 頁](https://images.bo.dsaj.gov.mo/bo/i/99/33/ds-115-99.pdf#page=7)列出正文的 número 11 |
| [附則 4 的第 11 點](site/index.html#law/17332?passage=appendix) | [第 3055 頁](https://images.bo.dsaj.gov.mo/bo/i/99/33/ds-115-99.pdf#page=98)涉及執照的重新認可 | [第 2983 頁](https://images.bo.dsaj.gov.mo/bo/i/99/33/ds-115-99.pdf#page=26)位於附則 4 的 B 部 |

中文字面並列正文第 11 條和整份附則 4，葡文字面把第 11 點放在附則 4 內。保留數字和次序，兩邊同樣得到 `[11, 4]`。兩個位置都存在，單看條號有否命中亦無法分辨。

[Lean 的 `scopeLost` 和 `noNumberOnlyDecoder`](MacauLaw/Paired.lean)把兩種讀法分別寫成一對獨立目標和一個附則內的目標，證明只看數字的函數無法對所有這類引用還原原有結構。這個證明以兩種讀法為前提。字詞與頁碼由人工比對，程式沒有裁定應採用哪種讀法。

**為何最初查找失敗 46 次？**　一般的條題規則尋找「第⋯條」或「Artigo」。這份規章卻從「1.」排到「89.」，附則另行編號。用空的正文索引重跑中文查找，會出現 46 次未命中。按原刊分開主文和附則後，其中 20 次來自主文，全部有唯一位置。另外 26 次見於附則，保留為附則內的提述，沒有計作命中。葡文另有 7 次明寫「número … deste Regulamento」的正文提述。兩種模式只抓取明示語句，數量不能直接衡量翻譯差異。

[第 73 條](site/index.html#law/17332?article=73)亦值得對照。中文網頁在 72 和 74 之間寫「7.3」，[中文原刊第 3048 頁](https://images.bo.dsaj.gov.mo/bo/i/99/33/ds-115-99.pdf#page=91)和[葡文第 2977 頁](https://images.bo.dsaj.gov.mo/bo/i/99/33/ds-115-99.pdf#page=20)都印「73」。[索引程式](scripts/parse.py)只對已核對的段落建立該位置，瀏覽器保留原文。[原件測試](tests/official.py)核對 PDF 指紋、引用位置、正文與附則界線，並測試段落變動時不再沿用舊判讀。

<a id="lookup"></a>

## 二十四、查不到，還是有兩個第四條？

[第 3/2001 號法律的中文頁](https://bo.dsaj.gov.mo/bo/i/2001/10/lei03_cn.asp)先列核准法律，再列《澳門特別行政區立法會選舉法》。[前一個第四條](site/index.html#law/19401?lang=cn&pos=15)題為「不得兼任」，[後一個第四條](site/index.html#law/19401?lang=cn&pos=54)題為「無投票資格」。讀到[第六條的提述](site/index.html#law/19401?lang=cn&pos=70)時，後一個標題與上下文吻合。[第八條](site/index.html#law/19401?lang=cn&pos=83)甚至在同一句寫出兩個第四條。只取全頁第一個同號條題會遺失這項區別。

[同號清單](site/index.html#research?kind=ambiguous)保留 35 次查找的所有位置，沒有替讀者選定一個。另有 [18 次在本篇索引查不到的條號](site/index.html#research?kind=absent)。以下逐項說明可以去哪裏覆核。同一處同時列舉三個號碼便計三次，中葡文各自計數。

| 出現提述的文本 | 提述的號碼 | 另行覆核的位置 |
| --- | --- | --- |
| [第 17/78/M 號法令](site/index.html#law/3220?lang=cn&pos=31) | 5 | 中文網頁的標題寫作「銷五條」。[葡文第五條](site/index.html#law/3220?lang=pt&pos=14)和第十一條的提述都在[原刊第 662 頁](https://images.bo.dsaj.gov.mo/bo/i/78/22/dl-17-78.pdf#page=2)。 |
| [第 41/78/M 號法令](site/index.html#law/3455?lang=pt&pos=6) | 143 | 第一條改寫《中葡小學教育章程》第 136 條。考試見[1977 年原刊第 782 頁](https://images.bo.dsaj.gov.mo/bo/i/77/26/dl-22-77.pdf#page=8)第 143 條第 1 款。[網頁上的第 143 條](site/index.html#law/2854?lang=pt&pos=192)已載入後來的修訂。 |
| [第 66/89/M 號法令](site/index.html#law/9018?lang=cn&pos=14) | 10 | 修訂第 102/88/M 號法令第二十條。中文網頁提示讀取 PDF，可對照[葡文第十條](https://bo.dsaj.gov.mo/bo/i/88/52/declei102.asp)的甄選標題。 |
| [第 2/90 號法律](https://bo.dsaj.gov.mo/bo/i/90/08/leiar02.asp) | 75、78、80 | 第二條改寫第 47/86 號法律第七十三及七十四條。原刊[第 3290 頁](https://images.bo.dsaj.gov.mo/bo/i/86/50/bo-i-50-86.pdf#page=14)印有第七十五至七十八條，[第 3291 頁](https://images.bo.dsaj.gov.mo/bo/i/86/50/bo-i-50-86.pdf#page=15)印有第八十條。只記範圍的兩個端點及另列的號碼。 |
| [第 21/90/M 號法令](site/index.html#law/9550?lang=cn&pos=14) | 34 | [第 56/85/M 號法令](https://bo.dsaj.gov.mo/bo/i/85/26/declei56_cn.asp)把第三十至三十四條合列在一則廢止註記，不能據此讀回當時條文。 |
| [第 70/92/M 號法令](site/index.html#law/11347?lang=cn&pos=12) | 7 | 第四條改寫第 13/92/M 號法令第八及十三條，可回到[被修改文本第七條](site/index.html#law/10923?lang=cn&pos=40)。 |
| [第 17/93/M 號法令](site/index.html#law/11779) | 28、77 | 第一條核准另頁刊載的規章。核對[第二十八條](site/index.html#law/26055?lang=cn&pos=638)和[第七十七條](site/index.html#law/26055?lang=cn&pos=1465)。原法令稱《道路法典規章》，網頁註明其後易名《道路交通規章》。 |
| [第 29/94/M 號法令](site/index.html#law/12622?lang=cn&pos=84) | 10 | 同一頁另載《業餘無綫電通訊規章》，有[編號「十」的項目](site/index.html#law/12622?lang=cn&pos=109)。保留其原有標題和編號形式。 |
| [第 23/GM/99 號批示](site/index.html#law/16534) | 1（中、葡各一次） | 兩種語文均可對照第 54/GM/98 號批示附件規章的第一條，見[中文](site/index.html#law/16046?lang=cn&pos=16)和[葡文](site/index.html#law/16046?lang=pt&pos=16)。 |
| [第 39/99/M 號法令](https://bo.dsaj.gov.mo/bo/i/99/31/codcivpt/declei39.asp) | 1038 | 第十七條第四款出現所引條號。第一條明示核准[《民法典》](site/index.html#law/17210?lang=pt&pos=4776)，其內有該條。 |
| [第 73/2005 號批示](site/index.html#law/24098) | 2、3、7、12 | 回到[第 55/2004 號批示](site/index.html#law/22423)，見第十三節。 |

[首次查找](results/addresses.tsv.gz)由 Lean 重算。[覆核表](results/lookup-review.tsv)另列候選文書、語文、文字區塊或 PDF 頁碼。只有兩邊的原件雜湊相符才會沿用[人工標註](data/scope-checks.tsv)。這一步沒有將廢止註記、另一語文或整期掃描算作本篇條文，也不判斷引用是否恰當或當時適用哪個版本。

<a id="teaching"></a>

### 為甚麼查不到第五條？

[第 17/78/M 號法令中文網頁](https://bo.dsaj.gov.mo/bo/i/78/22/declei17_cn.asp)第十一條第一款 a 項提及「本法令第五條a.、b.及c.項」。順着第四條往下讀，[下一行標題](site/index.html#law/3220?lang=cn&pos=14)卻是「銷五條」。這一行列出會計師註冊所需學歷。[葡文網頁](https://bo.dsaj.gov.mo/bo/i/78/22/declei17.asp)同一處寫作「Art. 5.º」，原刊第 662 頁左上角也可見該標題，右欄第十一條第一款 a 項又列舉該條的前三項。索引按書面標題查找，沒有把「銷」自動改成「第」。本次覆核保留中文原字，並提供葡文對讀位置。

十九年後，[第 52/SAASO/97 號批示](site/index.html#law/print-7545569d8437144b)委任會計暨核數師註冊委員會成員，明示援引同一法令第十六條第一款。可從[批示第 3806 頁](https://images.bo.dsaj.gov.mo/bo/ii/97/35/saaso-52-97.pdf#page=1)回查[法令第 663 頁](https://images.bo.dsaj.gov.mo/bo/i/78/22/dl-17-78.pdf#page=3)。這項提述獨立於第五條的標題問題。查閱時須留意法令網頁另有廢止註記。

### 找到了第 143 條，還要問是哪一年的版本

[第 41/78/M 號法令](site/index.html#law/3455)只有三條。第一條寫入《中葡小學教育章程》的第 136 條第 2 款，提到按「本章程第 143 條」進行的考試。原句只列條號，沒有指定款號。

| 刊登日期 | 原刊 | 可核對的文字 |
| --- | --- | --- |
| 1977-06-25 | [第 22/77/M 號法令，第 782 頁](https://images.bo.dsaj.gov.mo/bo/i/77/26/dl-22-77.pdf#page=8) | 章程第 143 條只有兩款。第 1 款出現 `concurso «ad hoc»`，第 2 款說明期限。 |
| 1978-12-30 | [第 41/78/M 號法令，第 1640 頁](https://images.bo.dsaj.gov.mo/bo/i/78/52/dl-41-78.pdf#page=2) | 新訂第 136 條第 2 款提述第 143 條及這項考試。 |
| 1979-09-08 | [第 25/79/M 號法令，第 1241 頁](https://images.bo.dsaj.gov.mo/bo/i/79/36/dl-25-79.pdf#page=1) | 第一條明示廢止第 136 條第 2 款，同時列出前兩份法令。 |
| 1981-09-19 | [第 34/81/M 號法令，第 1359 頁](https://images.bo.dsaj.gov.mo/bo/i/81/38/dl-34-81.pdf#page=1) | 第 143 條改寫為六款。考試見第 3 款。 |

[章程的網頁](https://bo.dsaj.gov.mo/bo/i/77/26/declei22.asp)保留第 136 條第 2 款的廢止註記，並已載入第 143 條的新版本。[1978 年的舊引用](site/index.html#law/3455?lang=pt&pos=6)和[1981 年的第 3 款](site/index.html#law/4499?lang=pt&pos=9)都找到相近字眼，卻屬不同時間的文字。

[Lean 模型](MacauLaw/VersionedReference.lean)只按刊登次序套用上述四項文字變化。假設原條文、加入引用、刪除引用及改寫目標的時間都已知，而同一詞組所在的款號有變。新款號和舊引用能夠在同一階段出現，當且僅當首次刊登、加入引用及改寫目標都早於刪除引用。四份原刊的次序不符合這個條件。這項檢查沒有推定各法令的生效日期，也沒有處理過渡規定。

<a id="confirmation"></a>

## 二十五、同一項法令，一月一日還是一月三日？

[第 27/2024 號法律附件四第 5 項](site/index.html#law/45420?item=5)中葡兩欄都指第 1/94/M 號法令。[中文網頁](https://bo.dsaj.gov.mo/bo/i/2025/01/lei27_cn.asp)寫一月三日，[葡文網頁](https://bo.dsaj.gov.mo/bo/i/2025/01/lei27.asp)寫一月一日。差異在網頁和印刷版都看得到。

| 核對位置 | 中文 | 葡文 |
| --- | --- | --- |
| [2025 年第 1 期第 567 頁](https://images.bo.dsaj.gov.mo/bo/i/2025/01/lei-27-2024.pdf#page=80)，附件四第 5 項 | 一月三日 | 1 de Janeiro |
| [1994 年第 1 期第 2 頁](https://images.bo.dsaj.gov.mo/bo/i/94/01/dl-1-94.pdf#page=1)，法令標題 | 一月三日 | 3 de Janeiro |
| [法令網頁](site/index.html#law/12301)及兩份公報目錄 | 1994-01-03 | 1994-01-03 |

兩個網頁的日期可以各自完整還原。要發現這個差異，還須知道它們屬於同一附件的同一項，再把兩邊分別對回原來的文書。這裏記錄本次所見版本，沒有代為訂正日期。

### 對讀四份列載整份法規的附件

| 確認法律 | 核對範圍 | 項數 | 用以區分「確認」和原先終止生效時間的條文 |
| --- | --- | ---: | --- |
| [第 11/2017 號](https://bo.dsaj.gov.mo/bo/i/2017/34/lei11_cn.asp) | [附件一](site/index.html#law/38946?item=1) | 472 | 第三條 |
| [第 20/2019 號](https://bo.dsaj.gov.mo/bo/i/2019/48/lei20_cn.asp) | [附件一](site/index.html#law/41368?item=1) | 274 | 第三條 |
| [第 26/2024 號](https://bo.dsaj.gov.mo/bo/i/2025/01/lei26_cn.asp) | [附件三](site/index.html#law/45419?item=1) | 49 | 第十四條第二款 |
| [第 27/2024 號](https://bo.dsaj.gov.mo/bo/i/2025/01/lei27_cn.asp) | [附件四](site/index.html#law/45420?item=1) | 36 | 第二十二條第二款 |

選取的四份清單都列出獲確認已被默示廢止或失效的整份法律或法令。部分條文的確認、另行明示廢止以及重新公布的附件不在此表內。所有 831 項都可按文書種類和完整編號，在至少一種語文的目錄找到唯一候選。當中 **829 項**的類別、完整編號及日期，在附件中葡文和兩份目錄全數一致。另兩項各有一種差異。

除上列日期外，[第 11/2017 號法律附件一第 93 項](site/index.html#law/38946?item=93)還涉及一個後綴。[原刊第 1073 頁](https://images.bo.dsaj.gov.mo/bo/i/2017/34/lei-11-2017.pdf#page=5)兩欄都寫 `1/76`。[1976 年 3 月 8 日副刊](https://images.bo.dsaj.gov.mo/bo/i/76/10/dl-1-76.pdf#page=1)的葡文目錄與法令標題都寫 `1/76`，公報[中文分期目錄](https://bo.dsaj.gov.mo/bo/i/76/10/bo10_cn.asp#sup)也沒有 `/M`。但在[總目錄紀錄 2365](site/index.html#law/2365)，中文列 `1/76/M`，葡文列 `1/76`。程式保留兩種寫法。只用數字還會把法律和法令混在一起，同年另有[第 1/76 號法律](site/index.html#law/2352)。

### 「第xxx號法律」可以怎樣覆核？

[第 89/84/M 號法令的搜法易頁](https://search.bo.dsaj.gov.mo/zh-mo/legismac/type/DL/number/89/84/M)在本次快照中顯示「經第xxx號法律確定不生效」。同頁註記及[葡文公報網頁](https://bo.dsaj.gov.mo/bo/i/84/33/declei89.asp)另列第 11/2017 號法律。[該法附件一第 374 項](site/index.html#law/38946?item=374)及[原刊第 1079 頁](https://images.bo.dsaj.gov.mo/bo/i/2017/34/lei-11-2017.pdf#page=11)兩欄都載有這份法令。狀況欄原樣保留，連結來自附件的獨立比對。搜法易並非每項都附有該類標記，沒有取得標記不能反推該法規生效。

[第 11/2017 號法律第三條](site/index.html#law/38946?article=3)保留原先終止生效的時間及效力。即使已知某法規在確認之前結束效力，同一天確認的兩份法規也可以在不同日子終止生效。[Lean 定理](MacauLaw/Confirmations.lean)給出反例，說明無法只靠確認日期還原原先日期。這項定理沒有判定個別法規何時失效。

[逐項比對資料](results/confirmations.tsv.gz) · [抽取和配對](scripts/confirmations.py) · [原刊及標記覆核](tests/official.py)

<a id="shared"></a>

## 二十六、第五份決定的連結，為甚麼打開了公告首頁？

在[第 5/1999 號行政長官公告](site/index.html#law/18319)中，「5」有兩個用途。公告本身編號是 5，所列第五項又是一份關於批准設立澳門特別行政區基本法委員會建議的決定。[中文目錄的原連結](https://bo.dsaj.gov.mo/bo/i/1999/01/aviso05_cn.asp#5)和[葡文目錄的原連結](https://bo.dsaj.gov.mo/bo/i/1999/01/aviso05.asp#5)都落在公告的資料框。按連結分段會把公告開首當成第五項，還會把第五項接到第四項後面。

在同一網頁搜尋完整標題，可以找到一個名為 `A5` 的位置，介乎 `4` 與 `6` 之間。兩版各自獨立比對。葡文目錄在四個標題中把區名縮寫為 RAEM，在這個頁面展開為 Região Administrativa Especial de Macau 後，28 對標題各有唯一對應。現在[第五項](site/index.html#law/18364)的中葡文本各有 11 個文字區塊。原連結和修正位置都保存在[定位紀錄](results/targets.tsv.gz)。

| 第五項 | 網頁標題 | 《公報》第 1 期第一組，1999 年 12 月 20 日 |
| --- | --- | --- |
| 中文 | [`#A5`](https://bo.dsaj.gov.mo/bo/i/1999/01/aviso05_cn.asp#A5) | [第 390 頁，PDF 第 40 頁](https://images.bo.dsaj.gov.mo/bo/i/1999/01/avce-5-1999.pdf#page=40) |
| 葡文 | [`#A5`](https://bo.dsaj.gov.mo/bo/i/1999/01/aviso05.asp#A5) | [第 391 頁，PDF 第 41 頁](https://images.bo.dsaj.gov.mo/bo/i/1999/01/avce-5-1999.pdf#page=41) |

[共用原刊表](results/shared.tsv.gz)收錄 33 份文書的 64 個語文版本，對應 5 份已計入原刊總數的 PDF。起始頁以各語文的正文標題為準。例如[民政總署收費表](site/index.html#law/21891)的第一章分別從[第 1600 頁](https://images.bo.dsaj.gov.mo/bo/i/2003/48/despce-268-2003.pdf#page=4)和[第 1628 頁](https://images.bo.dsaj.gov.mo/bo/i/2003/48/despce-268-2003.pdf#page=32)開始。另有[《律師通則》](https://images.bo.dsaj.gov.mo/bo/i/95/34/dl-42-95.pdf#page=4)、[《中華人民共和國國歌法》](https://images.bo.dsaj.gov.mo/bo/i/2017/49/avce-66-2017.pdf#page=2)及下列兩份批示。頁碼只供定位刊登時的內容。網頁可能另載後來的重刊及修訂註記。

### 一條斜線與兩個年份

[第 17/GM/95 號批示](site/index.html#law/13217)命令刊登兩份批示。兩個中文目錄連結指向的頁內位置都不存在。程式只把原刊頁碼配給找到正文的葡文版本。

| 批示 | 澳門公報網頁 | 澳門公報原刊 | 另一處對照 |
| --- | --- | --- | --- |
| [8-D/94](site/index.html#law/13219) | [正文開首](https://bo.dsaj.gov.mo/bo/i/95/16/desp17.asp#8d)為 `8-D194` | [第 561 頁](https://images.bo.dsaj.gov.mo/bo/i/95/16/ds-17-95.pdf#page=2)為 `8-D/94` | [第 560 頁](https://images.bo.dsaj.gov.mo/bo/i/95/16/ds-17-95.pdf#page=1)的刊登命令也用斜線。 |
| [2-D/95](site/index.html#law/13216) | [落款](https://bo.dsaj.gov.mo/bo/i/95/16/desp17.asp#2d)為 `15-2-94` | [第 567 頁](https://images.bo.dsaj.gov.mo/bo/i/95/16/ds-17-95.pdf#page=8)落款也是 `15-2-94` | [第 560 頁](https://images.bo.dsaj.gov.mo/bo/i/95/16/ds-17-95.pdf#page=1)敘述批示日期為 1995 年 2 月 15 日。葡萄牙[《共和國日報》1995 年 3 月 9 日第二組第 2648 頁](https://files.dre.pt/gratuitos/2s/1995/03/2S058A0000S00.pdf#page=8)原件落款為 `15-2-95`。 |

第一項差異出現在網頁轉錄。第二項在澳門紙本已可見，網頁照錄了紙本落款。保留這些字樣，才能區分兩種情況。葡萄牙《共和國日報》只作外部對讀，未計入澳門快照或 Lean 還原數。

<a id="scans"></a>

## 二十七、三個批示編號，為何打開同一頁？

1999 年 8 月 18 日《公報》第二組第 33 期，[葡文目錄](https://bo.dsaj.gov.mo/bo/ii/99/33/bo33.asp)第 15、16、17/SACTC/99 號批示的 PDF 圖示都連到[第 4804 頁](https://images.bo.dsaj.gov.mo/bo/ii/99/33/sactc-14-99.pdf#page=1)，頁內可見第 **14** 號。從[中文目錄](https://bo.dsaj.gov.mo/bo/ii/99/33/bo33_cn.asp)打開[下一頁](https://images.bo.dsaj.gov.mo/bo/ii/99/33/sactc-15-99.pdf#page=1)，三個標題都在第 **4805** 頁。[對照兩個目錄的連結](site/index.html#law/print-8f5ce124dceadfa1)。這裏能確認的是連結和印刷標題不符，不能據此推論公報漏刊。

檔名不同也可能載有同一篇。[第 110/GM/88 號批示](site/index.html#law/print-4d2d05576f184efc)在葡文目錄連到 [`ds-110-88.pdf` 第 1 頁](https://images.bo.dsaj.gov.mo/bo/i/88/43/ds-110-88.pdf#page=1)，中文目錄連到 [`pt-126-88-cn.pdf` 第 3 頁](https://images.bo.dsaj.gov.mo/bo/i/88/43/pt-126-88-cn.pdf#page=3)。翻到兩份掃描的印刷頁碼 **4208**，都能讀到該批示的標題。閱讀器保留兩個檔案、兩個 PDF 頁序和一個印刷頁碼。

四篇的兩份目錄都指向別的文書，另一篇的單篇連結沒有取得檔案。五篇都可以從整期或副刊找回。表中連結可跳至標題所在頁。整期掃描沒有分拆成獨立文書，也沒有假設掃描包含兩種語文的全文。

| 批示 | 目錄圖示連到的標題 | 核對的印刷頁 | PDF 頁序 |
| --- | --- | ---: | ---: |
| [90/82](site/index.html#law/print-2654f1d1591dbf03) | 中文目錄的單篇 PDF 未能取得 | [1942](https://images.bo.dsaj.gov.mo/bo/i/82/43/bo-i-43-82.pdf#page=18) | 18 |
| [100/GM/89](site/index.html#law/print-dcb76d5f4fd4a711) | 第 159/89/M 號訓令 | [4938](https://images.bo.dsaj.gov.mo/bo/i/89/36/bo-i-36-89.pdf#page=60) | 60 |
| [9/SASAS/90](site/index.html#law/print-6d4e0a5fb437ee28) | 第 7/SASAS/90 號批示 | [1060](https://images.bo.dsaj.gov.mo/bo/i/90/11/bo-i-11-sup-90.pdf#page=6) | 6 |
| [1/SAJ/97](site/index.html#law/print-0ebd1e60636b9166) | 第 11/GM/97 號批示 | [724](https://images.bo.dsaj.gov.mo/bo/ii/97/08/bo-ii-8-97.pdf#page=12) | 12 |
| [148/SATOP/97](site/index.html#law/print-2b3ff730977e6b0a) | 第 147/SATOP/97 號批示 | [4985](https://images.bo.dsaj.gov.mo/bo/ii/97/48/bo-ii-48-97.pdf#page=9) | 9 |

[第 52/SAASO/97 號批示](site/index.html#law/print-7545569d8437144b)也能從另一份目錄找回。葡文圖示連至[第 3805 頁](https://images.bo.dsaj.gov.mo/bo/ii/97/35/satop-106-97.pdf#page=1)的第 106/SATOP/97 號批示。中文圖示連至[第 3806 頁](https://images.bo.dsaj.gov.mo/bo/ii/97/35/saaso-52-97.pdf#page=1)，頁內的葡文標題、委員會名稱及委任事項均吻合。目錄語文不能用來推斷掃描頁用了哪一種文字。

**覆核範圍。** 從中葡連結不同、多篇共用一檔、檔名與編號或文書類型不同的紀錄抽查，逐頁比對標題及頁碼。相同的目錄文字和網址只記一次判斷，目錄中重複出現的紀錄仍分別保留。詳見[連結覆核表](data/scan-checks.tsv)及[整期頁碼表](data/issue-pages.tsv)。同一檔可對一篇相符、對另一篇不符。檔案雜湊改變時，舊頁碼和結論不會沿用。這是針對異常的抽查，結果不能用來估算整份公報的錯誤率。

<a id="verbete"></a>

## 二十八、簽名的是登記卡，還是登記冊？

[第 4/76/M 號法令第二十條第二款](site/index.html#law/2390?article=20)要求選民在登記卡簽名或印指模。查[中文網頁](https://bo.dsaj.gov.mo/bo/i/76/13/declei04_cn.asp)，引文是「第三四條所指登記卡」。[葡文網頁](https://bo.dsaj.gov.mo/bo/i/76/13/declei04.asp)寫的是第 33 條。1976 年 3 月 31 日[公報原刊第 415 頁](https://images.bo.dsaj.gov.mo/bo/i/76/13/dl-4-76.pdf#page=3)亦印 33。

| 引用目標 | 兩份網頁可查到的內容 |
|---|---|
| [第三十三條](site/index.html#law/2390?article=33) | 登記辦法。第二款再次提到由選民簽署報名卡，不識簽名時印指模。 |
| [第三十四條](site/index.html#law/2390?article=34) | 選民登記冊。列明如何編製臨時、確定及補充登記冊。 |

兩條均在[第 417 頁](https://images.bo.dsaj.gov.mo/bo/i/76/13/dl-4-76.pdf#page=5)。再翻到卷末，公報還附了登記卡樣本的[正面](https://images.bo.dsaj.gov.mo/bo/i/76/13/dl-4-76.pdf#page=22)和[背面](https://images.bo.dsaj.gov.mo/bo/i/76/13/dl-4-76.pdf#page=23)。兩個條號各自都能找到，差異要把同一段引文放在一起才看得出。原刊可核實葡文印刷內容。以上比較沒有把中文網頁的字樣歸因於 1976 年的印刷。公報網頁註明這份法令已被第 51/91/M 號法令廢止。

舊式條號還有另一個問題。例如[第一○條](site/index.html#law/6137?article=10)的「○」與「〇」是不同字元。索引把逐位書寫條號中的圓圈辨作零，讀者仍可核對原字。

<a id="older"></a>

## 二十九、如何核對早期目錄的日期、頁碼和同頁文書？

**同一期、兩個日期。** [第 8046 號訓令](site/index.html#law/485)在中葡目錄均列作 1935 年 5 月 15 日。[中文資料框](https://bo.dsaj.gov.mo/bo/i/35/19/port8046_cn.asp)、[葡文資料框](https://bo.dsaj.gov.mo/bo/i/35/19/port8046.asp)和[搜法易](https://search.bo.dsaj.gov.mo/zh-mo/legismac/type/PTM/number/8046)均列作 5 月 11 日，第 19 期第 473 頁。保留兩個日期，將連結記為日期衝突。同一期另外兩個目錄項目的標題完全相同。翻到葡文正文，可以分別找到關於[船舶碰撞](site/index.html#law/495?lang=pt&pos=62)和[海上救助](site/index.html#law/494?lang=pt&pos=68)的公約。

**同頁、不同文書。** [第 22323 號訓令](site/index.html#law/1908)的[葡文連結](https://bo.dsaj.gov.mo/bo/i/66/50/decretolei47302.asp#22323)指定了頁內不存在的位置。第 47302 號法令之後有一行「Portaria n.º 22 323」。[第 19004 號訓令](site/index.html#law/1665)的[定位點](https://bo.dsaj.gov.mo/bo/i/62/11/decretolei44148.asp#19004)則在標題內。兩份訓令都從標題讀至法文公約前的分隔線。兩個中文網頁均沒有找到相應訓令段落。

**同一訓令、兩地刊登。** [第 501/70 號訓令](site/index.html#law/45918)在[澳門搜法易](https://search.bo.dsaj.gov.mo/zh-mo/legismac/type/PT/number/501/70)列作 1970 年 10 月 24 日第 43 期第 1499 頁。澳門原文連結未能取得。可另查 10 月 9 日[葡萄牙《政府日報》第 1460 頁](https://files.diariodarepublica.pt/1s/1970/10/23400/14601460.pdf#page=1)。後者只供對讀，未計入澳門原文還原數。

<a id="collision"></a>

## 三十、同一命令，55/78 還是 58/78？

澳門《公報》1979 年 6 月 2 日[第 737 頁](https://images.bo.dsaj.gov.mo/bo/i/79/22/bo-i-22-79.pdf#page=3)左欄印的是 **Decreto n.º 55/78**。法務局[葡文網頁](https://bo.dsaj.gov.mo/bo/i/79/22/decretolei58.asp)的標題是 **Decreto n.º 58/78**。兩處都涉及同一份海上避碰公約。[閱讀器](site/index.html#law/3574?lang=pt&pos=1)把印刷標題、網頁標題和刊期並列。

| 日期 | 可核對的紀錄 |
|---|---|
| 1978-07-19 | 葡萄牙《共和國日報》第 164 期刊出[更正聲明](https://diariodarepublica.pt/dr/analise-juridica/informacoes-gerais/declaracao/1978-297404)，所指的是 6 月 27 日的 55/78 號命令。 |
| 1979-04-28 | [第 93/79 號規範性批示](https://diariodarepublica.pt/dr/detalhe/despacho-normativo/93-1979-382053)要求在澳門刊登 58/78 號命令及上述更正。 |
| 1999-12-06 | 澳門[第 56/91 號命令的中葡目錄摘要](site/index.html#law/10652)仍寫 55/78。這是摘要內的提述。 |
| 2017-07-31 | 葡萄牙[第 22/2017 號命令資料頁](https://diariodarepublica.pt/dr/analise-juridica/informacoes-gerais/decreto/22-2017-107785475)的附註解釋了 55/78 與 58/78 的更正關係。 |

只查「58/78」會漏掉以舊編號提述的摘要。只查「55/78」則會漏掉採用更正編號的網頁標題。葡萄牙的資料用來說明編號沿革，未計入澳門公報的還原統計。

<a id="issue-scans"></a>

## 三十一、網頁標題符合，連到的掃描就一定對嗎？

網頁和掃描分開核對。下表各例保留可讀的網頁，另外記錄有疑問的單篇連結。整期 PDF 可以直接跳到相應語文的開首頁。

| 文書 | 單篇連結所見 | 整期或副刊核實位置 |
|---|---|---|
| [第 41/94/M 號法令](site/index.html#law/12715) | [第 813 頁](https://images.bo.dsaj.gov.mo/bo/i/94/31/pt-165-94.pdf#page=1)為第 165 和 166 號訓令 | [葡 803](https://images.bo.dsaj.gov.mo/bo/i/94/31/bo-i-31-94.pdf#page=15) · [中 808](https://images.bo.dsaj.gov.mo/bo/i/94/31/bo-i-31-94.pdf#page=20) |
| [第 57/90/M 號法令](site/index.html#law/9796) | [第 3483 至 3484 頁](https://images.bo.dsaj.gov.mo/bo/i/90/38/dl-55-90.pdf#page=1)有第 55 和 56 號法令 | [葡 3485](https://images.bo.dsaj.gov.mo/bo/i/90/38/bo-i-38-90.pdf#page=11) · [中 3487](https://images.bo.dsaj.gov.mo/bo/i/90/38/bo-i-38-90.pdf#page=13) |
| [第 168/91/M 號訓令](site/index.html#law/10643) | [第 3896 頁](https://images.bo.dsaj.gov.mo/bo/i/91/37/pt-170-91.pdf#page=1)只見這份訓令的中文尾段 | [中葡 3895](https://images.bo.dsaj.gov.mo/bo/i/91/37/bo-i-37-91.pdf#page=9) |
| [第 6/89/M 號訓令](site/index.html#law/8523) | 葡文目錄連到 [1 月 9 日正刊第 63 頁](https://images.bo.dsaj.gov.mo/bo/i/89/02/ds-1-89.pdf#page=1) | [1 月 12 日副刊第 141 頁](https://images.bo.dsaj.gov.mo/bo/i/89/02/bo-i-2-sup-89.pdf#page=15) |
| [第 86/89/M 號訓令](site/index.html#law/8799) | 葡文目錄與第 85 號訓令共用一檔，[最後一頁](https://images.bo.dsaj.gov.mo/bo/i/89/22/pt-85-89.pdf#page=3)只有第 86 號開首 | [副刊第 2929 頁及續頁](https://images.bo.dsaj.gov.mo/bo/i/89/22/bo-i-22-sup-89.pdf#page=3) |

一個文書也可能有兩個刊載日。[第 7/GM/95 號批示](site/index.html#law/13070)的葡文見於[第 8 期第 308 頁](https://images.bo.dsaj.gov.mo/bo/i/95/08/ds-7-95-pt.pdf#page=1)。[中文譯本](https://images.bo.dsaj.gov.mo/bo/i/95/08/ds-7-95-cn.pdf#page=1)另刊於 3 月 6 日第 10 期第 384 頁，並指明葡文於 2 月 20 日刊出。另一例是[第 108/GM/91 號批示](site/index.html#law/10409)。同一檔案[第 2701 頁](https://images.bo.dsaj.gov.mo/bo/i/91/22/ds-108-91.pdf#page=1)頁眉寫 7 月 3 日，[第 2702 頁](https://images.bo.dsaj.gov.mo/bo/i/91/22/ds-108-91.pdf#page=2)寫 6 月 3 日。後者與目錄相符。

## Estudo em português

O Anexo I permite comparar a condição aritmética de nomeação antes e depois da alteração de 2012. A proporção mínima desce de 50/300 para 66/400. Nos dois textos, a exclusividade da nomeação limita a seis o número de conjuntos disjuntos que podem atingir o mínimo. Com 33 lugares na Assembleia, 17 presenças permitem o funcionamento e, estando presentes apenas esses 17 deputados, todos têm de votar favoravelmente para atingir a maioria geral. A confirmação do texto devolvido requer 22 votos.

No artigo 32.º do diploma republicado pela Lei n.º 7/2025, o texto chinês liga ao artigo 50.º da Lei Básica e o português ao artigo 64.º. Ambos mencionam os dois artigos. Na Lei n.º 5/2026, as referências no texto transcrito pelo artigo 46.º exigem identificar a lei alterada. A Lei n.º 17/2026 ilustra a diferença entre publicação, etiqueta de vigência e data expressa de entrada em vigor. O artigo 81.º da Lei Básica mostra por que a contagem de faltas, por si só, não determina a perda do mandato.

A Lei n.º 26/2024 permite testar a separação entre o diploma e as leis reproduzidas em anexo. Uma divergência de datas desapareceu ao identificar correctamente a origem das cláusulas.

O artigo 4.º da [Lei n.º 5/2020](https://images.bo.dsaj.gov.mo/bo/i/2020/17/lei-5-2020.pdf), com as alterações das [Leis n.º 19/2023](https://images.bo.dsaj.gov.mo/bo/i/2023/51/lei-19-2023.pdf) e [n.º 14/2025](https://images.bo.dsaj.gov.mo/bo/i/2025/52/lei-14-2025.pdf), dá outro exemplo. Para o método exclusivo pelo resultado produzido, quando o mês não atinge o limiar, somam-se as remunerações de base desse mês e dos dois anteriores e divide-se pelo total das horas efectivamente trabalhadas. Em Julho de 2026, 14 080 patacas por 400 horas dão 35,2 e 11 040 por 320 horas dão 34,5. A média simples dos três valores horários inverte as duas conclusões nestes exemplos. O [simulador](site/index.html#lab/wage) assinala para revisão os períodos de cálculo que atravessam uma mudança de valor.

No [sumário do Boletim n.º 43 de 2011](https://bo.dsaj.gov.mo/bo/ii/2011/43/bo43.asp), a ligação do Despacho n.º 327/2011 leva ao n.º 326. O índice local conserva o destino observado e permite abrir o [título correspondente](https://bo.dsaj.gov.mo/bo/ii/2011/43/despce.asp#327). A constatação respeita à navegação entre textos.

Nos Despachos n.os 231, 232, 234 e 235 de 2009, ambos os textos mencionam o artigo 64.º da Lei Básica. A página chinesa aponta para `#a65` e a portuguesa para `#a64`. É uma proposta de correcção de navegação. O [Aviso n.º 51/2012](https://bo.dsaj.gov.mo/bo/i/2012/49/aviso51.asp) ilustra a necessidade de interpretar as definições no seu contexto. A remissão recíproca entre sociedade cotada e bolsa de valores reconhecida não demonstra, por si só, um vício lógico.

O [sumário do n.º 36 de 2015](https://bo.dsaj.gov.mo/bo/i/2015/36/bo36.asp) contém uma ligação para uma rectificação do n.º 28. O título é o mesmo. A data e o número do despacho permitem distingui-las. Na [página 575](https://images.bo.dsaj.gov.mo/bo/i/2015/28/rectif-1-28-1-2015.pdf) de 13 de Julho, trata-se do Despacho n.º 117/2015. Na [página 771](https://images.bo.dsaj.gov.mo/bo/i/2015/36/rectif-1-36-1-2015.pdf) de 7 de Setembro, trata-se do Despacho n.º 453/2014.

O [Despacho n.º 73/2005](https://bo.dsaj.gov.mo/bo/i/2005/48/despsef.asp#73) reproduz apenas os artigos 18.º e 19.º alterados. Quatro números citados não se encontram nessa página. Os artigos 2.º, 3.º, 7.º e 12.º constam da [página do regulamento aprovado em 2004](https://bo.dsaj.gov.mo/bo/i/2004/20/despsef.asp#55). Uma pesquisa limitada ao diploma de alteração não permite concluir que falte uma disposição.

No [Acordo de Transporte Aéreo com o Camboja](https://bo.dsaj.gov.mo/bo/i/2002/03/aviso02.asp), o n.º 4 do artigo 4.º remete, em chinês, para o n.º 2 do artigo 2.º. Nesse artigo há um parágrafo sem numeração. Os textos português e inglês remetem para o n.º 2 do artigo 3.º. O n.º 3 do artigo 12.º cita o artigo 4.º em chinês e o artigo 6.º nas outras duas versões examinadas. A cláusula final prevê que o texto inglês prevalece em caso de divergência de interpretação. A [tabela de páginas](#air) permite consultar as passagens e a cláusula na publicação original. O estudo não coteja o texto em khmer.

O [Despacho n.º 200/2014](https://images.bo.dsaj.gov.mo/bo/i/2014/28/despce-200-2014.pdf) declara 40 082 200,00 patacas nas duas línguas. Somando as nove prestações, obtêm-se 40 082 200,00 em chinês e 40 083 200,00 em português. A verba de 2016 do primeiro fornecedor explica a diferença de 1 000 patacas. Mantendo as outras oito verbas e o total declarado, o valor que satisfaz a igualdade é 432 233,30. A demonstração aritmética não estabelece os pagamentos efectivos.

No [Despacho n.º 355/2009](https://images.bo.dsaj.gov.mo/bo/i/2009/38/despce-355-2009.pdf#page=2) os valores publicados diferem em 2 000 patacas, mesmo conferindo a redacção por extenso. Já nos Despachos do Secretário para a Economia e Finanças [n.º 90/2010](https://images.bo.dsaj.gov.mo/bo/ii/2010/27/despsef-90-2010.pdf) e [n.º 91/2010](https://images.bo.dsaj.gov.mo/bo/ii/2010/27/despsef-91-2010.pdf), a publicação impressa coincide nas duas línguas. As duas entidades e os respectivos montantes aparecem trocados sob os títulos na página portuguesa consultada.

Os dois registos do Despacho do Secretário para a Economia e Finanças n.º 75/2001 apontam para a II Série do Boletim n.º 52, de 26 de Dezembro de 2001. A página de destino contém apenas o n.º 74. O [sumário da I Série](https://bo.dsaj.gov.mo/bo/i/2001/52/bo52.asp) e a [página 2364](https://images.bo.dsaj.gov.mo/bo/i/2001/52/despsef-75-2001.pdf) identificam o n.º 75 nas duas línguas. Conservámos a referência inicial no catálogo. Noutro caso, a [página 501 de 16 de Fevereiro de 2000](https://images.bo.dsaj.gov.mo/bo/ii/2000/07/extractos-7-2000.pdf#page=3) contém extractos de cinco despachos. O índice regista esta localização sem a contar como texto integral de cada despacho.

No [Código Civil](site/index.html#law/17210), cada versão contém 2 116 números apresentados individualmente e três notas colectivas de revogação. O [artigo 72.º da Lei n.º 14/2017](https://images.bo.dsaj.gov.mo/bo/i/2017/34/lei-14-2017.pdf#page=35) abrange os artigos 1327.º a 1336.º e 1338.º a 1372.º. As três notas correspondem exactamente a esses 45 números. O artigo 1337.º aparece em separado e é referido no [artigo 42.º da Lei n.º 18/2022](https://images.bo.dsaj.gov.mo/bo/i/2022/52/lei-18-2022.pdf#page=18). O índice permite encontrar a nota colectiva a partir de qualquer número abrangido, sem reconstruir o texto anterior.

No [artigo 986.º, n.º 3, do Código de Processo Civil](site/index.html#law/17551?article=986), a versão chinesa remete para o artigo 982.º, n.º 2, sobre a numeração separada das dívidas. A portuguesa remete para o artigo 981.º, n.º 2, sobre a indicação das provas e as diligências probatórias. As duas referências já se distinguem nas páginas [4023](https://images.bo.dsaj.gov.mo/bo/i/99/40/dl-55-99.pdf#page=354) e [3814](https://images.bo.dsaj.gov.mo/bo/i/99/40/dl-55-99.pdf#page=145) do suplemento de 8 de Outubro de 1999. Ambos os números existem. Os registos 17551 e 17552 conduzem ao mesmo par de textos e contam aqui como um único exemplo. A comparação não decide qual das disposições se aplica.

As listas recolhidas têm 46 121 linhas cada. Há três repetições entre páginas na lista chinesa e duas na portuguesa. A primeira não contém o registo [20267](site/index.html#law/20267), relativo ao Despacho do Chefe do Executivo n.º 9/2002. A segunda não contém o [6883](site/index.html#law/6883), relativo à Lei n.º 7/86/M. Em ambos os casos os sumários do Boletim, as ligações recíprocas, as datas e o PDF comum confirmam a outra versão. Os dois textos recuperados não acrescentam linhas às listas originais.

A [lista de remissões contíguas](site/index.html#research?kind=adjacent) detecta dois números de artigo seguidos no texto chinês. A tabela da secção 21 liga cada ocorrência à página impressa. Em 1991 o original liga os artigos 8.º e 9.º por «及». Em 1992 usa «至» para delimitar o intervalo de 23.º a 26.º. Em 1999 lê-se «款» no original e «條» na página em linha. Em 2006 só a versão em linha repete o artigo 50.º dentro do mesmo despacho. No [Despacho n.º 40/2020](site/index.html#law/41847) a sequência já consta da publicação. O texto português remete para o n.º 4 do [artigo 54.º](site/index.html#law/38914?article=54), sobre a alteração de cursos. O [artigo 4.º](site/index.html#law/38914?article=4) trata da igualdade de acesso. O programa assinala a sequência sem corrigir o texto ou decidir o sentido jurídico.

O [registo de 15 de Maio de 1990](site/index.html#law/28713) indica 13-A/90, mas a primeira página do suplemento apresenta 13/90. O destino da ligação é o da [publicação rectificada de 12 de Março de 1991](site/index.html#law/10253). O índice conserva os dois registos e só associa o texto dessa página à segunda data. No [Despacho n.º 202/GM/89](site/index.html#law/39876), o número nos dois sumários e no PDF individual coincide. A página impressa 7599 permite conferir a identificação mesmo sem o texto em HTML.

No [n.º 9 (3) (a) do Regulamento de Navegação Aérea de Macau](site/index.html#law/17332?passage=reference), o texto chinês impresso na [página 3035](https://images.bo.dsaj.gov.mo/bo/i/99/33/ds-115-99.pdf#page=78) coordena o [n.º 11 do regulamento](site/index.html#law/17332?article=11) e o apêndice 4. A [página 2963](https://images.bo.dsaj.gov.mo/bo/i/99/33/ds-115-99.pdf#page=6) indica o [n.º 11 dentro do apêndice 4](site/index.html#law/17332?passage=appendix). Ambos os locais existem. Um trata da concessão de licenças e o outro da revalidação. [A prova em Lean](MacauLaw/Paired.lean) mostra por que razão a sequência 11, 4 não permite reconstruir a relação entre os números. É um exemplo histórico, assinalado como revogado. O índice distingue 89 números do corpo do regulamento e 16 apêndices. A leitura de «7.3» na página chinesa como n.º 73 limita-se ao trecho conferido nas páginas 3048 e 2977.

Na página da [Lei n.º 3/2001](https://bo.dsaj.gov.mo/bo/i/2001/10/lei03.asp) há dois artigos 4.º, um na lei de aprovação e outro na lei eleitoral. A primeira pesquisa conserva todos os destinos em [35 ocorrências com números repetidos](site/index.html#research?kind=ambiguous). Para as [18 ocorrências sem correspondência](site/index.html#research?kind=absent), o [quadro de revisão](results/lookup-review.tsv) indica onde prosseguir a leitura. Entre os exemplos estão o diploma alterado, um anexo, uma nota de revogação e a outra língua. Na [Lei n.º 2/90](https://bo.dsaj.gov.mo/bo/i/90/08/leiar02.asp), a redacção do artigo 74.º da Lei n.º 47/86 remete para os artigos 75.º a 78.º e 80.º. Conferiram-se os extremos e o n.º 80 nas páginas [3290](https://images.bo.dsaj.gov.mo/bo/i/86/50/bo-i-50-86.pdf#page=14) e [3291](https://images.bo.dsaj.gov.mo/bo/i/86/50/bo-i-50-86.pdf#page=15) do Boletim. A revisão fica condicionada à identidade dos ficheiros de origem e de destino. Não altera o resultado inicial nem decide sobre a vigência.

Há ainda um problema de versão. O [Decreto-Lei n.º 41/78/M](https://images.bo.dsaj.gov.mo/bo/i/78/52/dl-41-78.pdf#page=2) inseriu no n.º 2 do artigo 136.º do Regulamento do Ensino Primário Luso-Chinês uma remissão para o artigo 143.º. Na [publicação de 1977](https://images.bo.dsaj.gov.mo/bo/i/77/26/dl-22-77.pdf#page=8), o concurso «ad hoc» figura no n.º 1. O [Decreto-Lei n.º 25/79/M](https://images.bo.dsaj.gov.mo/bo/i/79/36/dl-25-79.pdf#page=1) revogou o número que continha a remissão. Só depois, na [redacção de 1981](https://images.bo.dsaj.gov.mo/bo/i/81/38/dl-34-81.pdf#page=1), o concurso aparece no n.º 3. O [modelo em Lean](MacauLaw/VersionedReference.lean) mostra que, aplicando as quatro alterações pela ordem das publicações, a remissão e o novo n.º 3 nunca coexistem. Esta reconstituição textual não fixa datas de entrada em vigor.

Na [linha 5 do anexo IV à Lei n.º 27/2024](site/index.html#law/45420?item=5), a data do Decreto-Lei n.º 1/94/M é 3 de Janeiro em chinês e 1 de Janeiro em português. A diferença consta da [página 567 de 2025](https://images.bo.dsaj.gov.mo/bo/i/2025/01/lei-27-2024.pdf#page=80). Ambas as colunas da [publicação de 1994](https://images.bo.dsaj.gov.mo/bo/i/94/01/dl-1-94.pdf#page=1) indicam 3 de Janeiro. Foram confrontadas 831 entradas de quatro anexos relativos à confirmação da revogação tácita ou caducidade de diplomas inteiros. Em 829 entradas, o tipo, o número completo e a data coincidem nas duas línguas do anexo e do catálogo. O outro caso é o [n.º 93 do anexo I à Lei n.º 11/2017](site/index.html#law/38946?item=93). O sufixo `/M` figura na lista geral chinesa mas não no título [publicado em 1976](https://images.bo.dsaj.gov.mo/bo/i/76/10/dl-1-76.pdf#page=1).

O rótulo do [Decreto-Lei n.º 89/84/M](site/index.html#law/5770) conserva «xxx» no lugar do número da lei. A nota do registo, a página portuguesa e a [entrada 374 do anexo I](https://images.bo.dsaj.gov.mo/bo/i/2017/34/lei-11-2017.pdf#page=11) permitem identificar a Lei n.º 11/2017. O artigo 3.º preserva o momento e os efeitos da cessação original. Como mostra o [contra-exemplo em Lean](MacauLaw/Confirmations.lean), saber quando foi feita a confirmação não basta para reconstruir essa data.

A [comparação de períodos do LegisMac](site/index.html#research/periods) considera 332 rótulos com datas inicial e final, incluindo um de vigência parcial. A 12 de Dezembro de 2026, em 12 casos ainda não se chegou ao início, 316 intervalos incluem o dia e em 4 o fim já passou. A contagem inclui os dois extremos. Os n.os 3 dos despachos [282/2026](https://images.bo.dsaj.gov.mo/bo/ii/2026/46/despce-282-2026.pdf#page=2) e [64/2023](https://images.bo.dsaj.gov.mo/bo/ii/2023/34/despsef-64-2023.pdf#page=2) indicam o início da produção de efeitos. Os intervalos comparados são os dos rótulos, sem inferir a situação jurídica de cada diploma no dia escolhido.

### Textos na mesma publicação

No [Aviso n.º 5/1999](site/index.html#law/18319), o destino [`#5`](https://bo.dsaj.gov.mo/bo/i/1999/01/aviso05.asp#5) abre a ficha do aviso. A [decisão sobre a Comissão da Lei Básica](site/index.html#law/18364) tem o seu próprio título em [`#A5`](https://bo.dsaj.gov.mo/bo/i/1999/01/aviso05.asp#A5), entre os textos 4 e 6. Começa na [página 390 em chinês](https://images.bo.dsaj.gov.mo/bo/i/1999/01/avce-5-1999.pdf#page=40) e na [391 em português](https://images.bo.dsaj.gov.mo/bo/i/1999/01/avce-5-1999.pdf#page=41). A expansão da sigla RAEM em quatro títulos portugueses permite localizar, em cada língua, os 28 textos por um título único. A [tabela de localizações](results/shared.tsv.gz) distingue 33 textos e 64 versões linguísticas em cinco PDF já contabilizados.

O [Despacho n.º 17/GM/95](site/index.html#law/13217) mandou publicar dois despachos. A [transcrição](https://bo.dsaj.gov.mo/bo/i/95/16/desp17.asp#8d) apresenta «8-D194» onde a [página 561](https://images.bo.dsaj.gov.mo/bo/i/95/16/ds-17-95.pdf#page=2) imprime «8-D/94». Para o Despacho n.º 2-D/95, a [página 560](https://images.bo.dsaj.gov.mo/bo/i/95/16/ds-17-95.pdf#page=1) indica 15 de Fevereiro de 1995. Junto à assinatura lê-se «15-2-94» tanto na [página 567](https://images.bo.dsaj.gov.mo/bo/i/95/16/ds-17-95.pdf#page=8) como na [transcrição](https://bo.dsaj.gov.mo/bo/i/95/16/desp17.asp#2d). No [Diário da República de 9 de Março de 1995, II Série, p. 2648](https://files.dre.pt/gratuitos/2s/1995/03/2S058A0000S00.pdf#page=8), a data junto à assinatura é «15-2-95». Esta fonte portuguesa serve apenas para consulta externa. Não integra a contagem da recolha de Macau.

### Porque falhou a pesquisa do artigo 5.º?

A alínea a) do n.º 1 do artigo 11.º do [Decreto-Lei n.º 17/78/M](site/index.html#law/3220?lang=cn&pos=31) remete para três alíneas do artigo 5.º. Na página chinesa, a epígrafe começa por [「銷五條」](site/index.html#law/3220?lang=cn&pos=14). O índice conserva esta grafia. A [página impressa 662](https://images.bo.dsaj.gov.mo/bo/i/78/22/dl-17-78.pdf#page=2) apresenta o artigo 5.º à esquerda e a remissão do artigo 11.º à direita, em português. Em 1997, o [Despacho n.º 52/SAASO/97](https://images.bo.dsaj.gov.mo/bo/ii/97/35/saaso-52-97.pdf#page=1) menciona ainda o n.º 1 do artigo 16.º do diploma. Essa disposição cria a comissão de inscrição. A página do decreto-lei inclui hoje uma nota de revogação.

### Onde começa o despacho n.º 15?

No [sumário português de 18 de Agosto de 1999](https://bo.dsaj.gov.mo/bo/ii/99/33/bo33.asp), os ícones dos despachos n.os 15, 16 e 17/SACTC/99 apontam para a [página 4804](https://images.bo.dsaj.gov.mo/bo/ii/99/33/sactc-14-99.pdf#page=1), onde figura o n.º 14. Pelo [sumário chinês](https://bo.dsaj.gov.mo/bo/ii/99/33/bo33_cn.asp) chega-se à [página 4805](https://images.bo.dsaj.gov.mo/bo/ii/99/33/sactc-15-99.pdf#page=1), onde se lêem os três títulos. O leitor permite [comparar as ligações](site/index.html#law/print-8f5ce124dceadfa1).

Por outro lado, o [Despacho n.º 110/GM/88](site/index.html#law/print-4d2d05576f184efc) aparece na primeira página de um ficheiro e na terceira de outro. O título e o número impresso da página, 4208, coincidem. A [tabela acima](#scans) permite ainda consultar cinco despachos nas edições completas. A revisão incide sobre ligações que suscitaram dúvidas. Não permite estimar uma taxa de erro global. Uma ligação excluída continua registada para consulta. Cada localização verificada depende do SHA-256 do ficheiro examinado.

### Assina-se o verbete ou o caderno?

No [n.º 2 do artigo 20.º do Decreto-Lei n.º 4/76/M](site/index.html#law/2390?article=20), a [página chinesa](https://bo.dsaj.gov.mo/bo/i/76/13/declei04_cn.asp) remete para o artigo 34.º. A [página portuguesa](https://bo.dsaj.gov.mo/bo/i/76/13/declei04.asp) e a [página impressa 415](https://images.bo.dsaj.gov.mo/bo/i/76/13/dl-4-76.pdf#page=3) referem o artigo 33.º.

Ambos os artigos existem e constam da [página 417](https://images.bo.dsaj.gov.mo/bo/i/76/13/dl-4-76.pdf#page=5). O [n.º 2 do artigo 33.º](site/index.html#law/2390?article=33) menciona a assinatura ou impressão digital do eleitor no verbete de inscrição. O [artigo 34.º](site/index.html#law/2390?article=34) trata dos cadernos de recenseamento. O Boletim publicou ainda a [frente](https://images.bo.dsaj.gov.mo/bo/i/76/13/dl-4-76.pdf#page=22) e o [verso](https://images.bo.dsaj.gov.mo/bo/i/76/13/dl-4-76.pdf#page=23) do modelo. A divergência é visível entre as páginas electrónicas. O original consultado permite confirmar a impressão portuguesa. O Boletim assinala a revogação pelo Decreto-Lei n.º 51/91/M.

### Como se distinguem as publicações mais antigas?

Os dois catálogos indicam 15 de Maio de 1935 para a [Portaria n.º 8046](site/index.html#law/485). As fichas [chinesa](https://bo.dsaj.gov.mo/bo/i/35/19/port8046_cn.asp) e [portuguesa](https://bo.dsaj.gov.mo/bo/i/35/19/port8046.asp) e o [LegisMac](https://search.bo.dsaj.gov.mo/pt-mo/legismac/type/PTM/number/8046) indicam 11 de Maio, Boletim n.º 19, p. 473. As duas datas ficam registadas. Outras duas entradas dessa edição têm títulos idênticos. Os textos portugueses permitem distinguir as convenções sobre [abalroação](site/index.html#law/495?lang=pt&pos=62) e [assistência e salvação marítimas](site/index.html#law/494?lang=pt&pos=68).

A ligação da [Portaria n.º 22323](site/index.html#law/1908) indica uma âncora ausente da [página portuguesa](https://bo.dsaj.gov.mo/bo/i/66/50/decretolei47302.asp#22323). O título «Portaria n.º 22 323» surge depois do Decreto n.º 47302. Na [Portaria n.º 19004](site/index.html#law/1665), a [âncora](https://bo.dsaj.gov.mo/bo/i/62/11/decretolei44148.asp#19004) fica dentro do título. Em ambos os casos, a extracção inclui o título e termina no separador anterior à convenção em francês. Não foi localizado um trecho equivalente nas páginas chinesas.

Para a [Portaria n.º 501/70](site/index.html#law/45918), o [LegisMac](https://search.bo.dsaj.gov.mo/pt-mo/legismac/type/PT/number/501/70) indica a página 1499 do Boletim de Macau de 24 de Outubro de 1970. Não foi possível obter essa página. A [publicação de 9 de Outubro em Portugal](https://files.diariodarepublica.pt/1s/1970/10/23400/14601460.pdf#page=1), na página 1460 do Diário do Governo, é uma referência externa e fica fora da contagem dos originais de Macau.

### 55/78 ou 58/78?

Na [página 737 do Boletim de Macau de 2 de Junho de 1979](https://images.bo.dsaj.gov.mo/bo/i/79/22/bo-i-22-79.pdf#page=3) lê-se «Decreto n.º 55/78». O título na [página portuguesa](https://bo.dsaj.gov.mo/bo/i/79/22/decretolei58.asp) indica 58/78. Ambos os textos respeitam à convenção sobre o regulamento para evitar abalroamentos no mar.

O [registo da declaração de 19 de Julho de 1978](https://diariodarepublica.pt/dr/analise-juridica/informacoes-gerais/declaracao/1978-297404) identifica o acto rectificado. O [Despacho Normativo n.º 93/79](https://diariodarepublica.pt/dr/detalhe/despacho-normativo/93-1979-382053) mandou publicar em Macau o Decreto n.º 58/78 e a rectificação. Os dois sumários do [Decreto n.º 56/91](site/index.html#law/10652), publicado em Macau em 1999, ainda remetem para 55/78. A [nota ao Decreto n.º 22/2017](https://diariodarepublica.pt/dr/analise-juridica/informacoes-gerais/decreto/22-2017-107785475) esclarece a correspondência. Uma pesquisa histórica beneficia da consulta dos dois números.

### Onde começa o texto impresso?

Um título correcto na página electrónica pode acompanhar uma ligação para outro diploma ou para uma parte do texto. Na [tabela das edições completas](#issue-scans), os cabeçalhos dos Decretos-Leis [n.º 41/94/M](site/index.html#law/12715) e [n.º 57/90/M](site/index.html#law/9796) foram conferidos separadamente em português e em chinês. No primeiro caso, as páginas iniciais são 803 e 808. No segundo, 3485 e 3487. Os ficheiros associados às Portarias [n.º 168/91/M](site/index.html#law/10643) e [n.º 86/89/M](site/index.html#law/8799) mostram, respectivamente, o fim e o início do diploma. A edição integral permite ver o resto.

O [Despacho n.º 7/GM/95](site/index.html#law/13070) foi publicado em português em 20 de Fevereiro e em chinês em 6 de Março. No [Despacho n.º 108/GM/91](site/index.html#law/10409) é o próprio cabeçalho que varia. A página 2701 indica 3 de Julho e a seguinte indica 3 de Junho, data que coincide com o catálogo.
