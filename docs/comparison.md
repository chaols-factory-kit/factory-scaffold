# 各家比較

這份記的是**同一時期別人怎麼做，跟這個腳手架差在哪**。

它跟 `factory.md` 第 10 節不一樣：

| | 第 10 節「來源」 | 這份 |
|---|---|---|
| 記什麼 | 這個腳手架從哪裡拿了什麼 | 別人做了什麼相似的東西 |
| 有沒有拿 | 有 | 不一定。多半是查到時已經做完了 |
| 會不會變 | 拿了就固定 | 每次查都可能加一筆 |

寫這份的規則：

1. 每一筆寫**查的日期**與**讀到哪**：全文、部分全文、只看摘要、只看搜尋結果的摘要。讀得淺的不下重的結論。
2. 只寫事實。**不寫「第一個」「唯一」。**查得到的範圍永遠有限，這種話一定站不住。
3. 別人後來改了，不回頭改舊的那一筆。加一筆新的，寫新的查詢日期。
4. 對方的名詞照原樣寫，後面標它對到這裡的哪一個詞。兩邊同名不同義的要特別寫出來。

---

## 1. 時間線

CodeShore 那幾列的日期查自 <https://github.com/CodeShore-dev/CodeShore> 的 commit。

| 日期 | 事件 |
|---|---|
| 2026-05-21 | 廠主開 CodeShore 這個產品的 repo |
| 2026-05-22 | CodeShore 開始用 `.kiro/`：Kiro 風格的 spec-driven 開發，工具是 cc-sdd |
| 2026-09-27 | Zach Lloyd 的演講 *Software Engineering Is Becoming Factory Engineering* |
| 2026-09-29 | CodeShore 長出 orca：圈選轉任務、自動派工，同一天從 cron 改成 webhook 觸發 |
| 2026-09-30 | CodeShore 加每週回顧 `orca-retro` 與帳本 `pacer-log.md`。commit 寫明出自 DHH 在 Rails World 2026 的 keynote。廠主用 PACER 這個學習方式消化那場 keynote，帳本因此叫 `pacer-log.md` |
| 2026-10-02 | CodeShore 加乾淨 session 的預審、成本訊號，並畫流程圖。流程圖寫明出處是 Zach 的演講 |
| 2026-10-05 | 這個 repo 第一個 commit「定下名詞表與工廠設計」 |
| 2026-11 | 3.2 那篇論文送上 arXiv（編號 2611 表示 11 月） |
| 2026-11-16 | 範本的十一份 skill 寫完，`fac-improve-*` 在裡面。第一個產品定為控制台，第一座工廠從腳手架建廠 |
| 2026-12-16 | 建廠產線第 6 站附加控制台 |
| 2026-12-19 | 第一次寫這份比較 |

### 1.0 這個 repo 是怎麼來的

四步，都是廠主自己做的：

1. **為 CodeShore 做一座專屬的工廠。**產線長在產品的 repo 裡，假設廠主是工程師。
2. **把產線抽出來，變成腳手架。**工廠可以掛在別的產品上，不再跟一個產品纏在一起。
3. **把工廠的假設抽象化。**技術分成工廠基礎設施與產品技術、產品合約、層級，都是為了讓一份 skill 服務多座工廠。
4. **做控制台。**多座工廠要有一個地方一起看、一起在關卡上做決定。它是這個腳手架產出的第一個產品。

所以 CodeShore 不是別人的參考，是這個 repo 的前身。

**外迴圈有兩個外部源頭：**Zach 的演講給了「外迴圈改 skill」這個形狀，DHH 的 keynote 給了「人出手就是訊號」與帳本。兩者在廠主自己的 CodeShore 裡合在一起，才進到這裡。3.2 那篇論文也講類似的迴圈，可能有共同的源頭，也可能各自想到。這份不判斷是哪一種。

### 1.1 外迴圈怎麼長成現在這樣

四段。每一段都照實寫拿了什麼、加了什麼。

| 段 | 是誰的 | 根據 |
|---|---|---|
| Zach 的演講 | 別人的 | 這個 repo 第一個 commit `590bf91` 記下的版本。**不是演講本身**：演講可能講得更多，當時沒記下來 |
| DHH 的 keynote | 別人的 | CodeShore `81e995c` 的 commit 訊息，與 `pacer-log.md` 的開頭。**keynote 本身沒看過** |
| CodeShore | 廠主的 | CodeShore 的 commit，以及這個 repo 2026-10-05 的調查紀錄 `3a641d6`。那份紀錄在 `e51a82b` 刪掉，要看就從 git 歷史拿 |
| 這個 repo | 廠主的 | 各項第一次出現的 commit，見下表 |

**Zach 的演講給的：**

| 項目 |
|---|
| 兩個迴圈：內迴圈照 skill 做事，外迴圈改 skill |
| 改的對象是文字檔，不訓練模型 |
| 改動走 PR，人在 PR 那一關決定 |
| 四個元件少一個都不行。「前三項決定起點，第四項決定斜率」 |
| 修正訊號一種：資深工程師改了審查站的評論 |
| 三個量測指標：交付量、人的時間、token 時間 |

**DHH 的 keynote 給的：**

PACER 不是 keynote 的內容。它是廠主的學習方式：把要學的東西分類，再照分類決定用什麼方式消化。

| 項目 |
|---|
| 拿鉛筆是訊號。人不得不出手，意思是有東西壞了，要修的是工廠，不只是補那一次 |
| 改工廠要留帳 |

**CodeShore 加的：**

| 項目 | 第一次出現 |
|---|---|
| 每週一次的 `orca-retro`：撈訊號、過濾、分類、提案等點頭、改零件並記帳 | 2026-09-30 |
| 四條硬規則：一次最多提兩條、點頭才改、一次性的事丟掉、零件改動與帳本那一列同一個 commit。它們是廠主用 PACER 消化 keynote 之後寫的，哪幾條是 keynote 原有的、哪幾條是廠主自己的，紀錄上分不出來 | 2026-09-30 |
| 工人的 commit 帶 `Orca-Worker` trailer，人自己出手的 commit 才分得出來 | 2026-09-30 |
| 漏記查核：修工廠的 commit 數對帳本列數。以及鉛筆率 | 2026-09-30 |
| 修正訊號 A 到 C：人自己出手的 commit、工人寫的「工廠回饋」、工人卡住問過什麼 | 2026-09-30 |
| 修正訊號 D：從 transcript 算成本與 SOP 合規 | 2026-10-02 |
| 修正訊號 E：人改掉的預審評論。預審跑在乾淨 session，最多 5 點，不要硬湊 | 2026-10-02 |
| 四層防線，強度遞減：架構 > CI／靜態分析 > rules > skill | 2026-10-05 以前 |

**這個 repo 加的：**

| 項目 | 第一次出現 |
|---|---|
| 外迴圈一站一份 `fac-improve-*`，不是一份 retro 看全部 | 2026-10-05 `9f97b19` |
| 修正訊號對 L1 要換來源：廠主否決了什麼，以及他重述的那句話。還是假設 | 2026-10-05 `590bf91` |
| 提案可以是「刪一條」 | 2026-11-16 `924cbb6` |
| 動作紀錄成為訊號。CodeShore 的訊號 D 是它的前身 | 2026-11-16 `45f58e6` |
| 外迴圈到期時派工只開一筆待裁決的提醒，不起工人。cron 起的工人上面沒有人 | 2026-12-07 `7cd22b2` |
| 工廠回饋由派工收進一個檔案，同一件事合成一條並記次數，兩次以上才算 | 2026-12-09 `0e67746` |
| 問題在共用層的，對腳手架開 issue。外迴圈從一座工廠變成跨工廠 | 2026-12-09 `0e67746` |
| 廠主傾向、已知的錯誤兩份經驗。只收廠主說過的話與查清楚的事實 | 2026-12-12 `2207cf5` |

**別人給、這個 repo 收進來的：**重播集與規範膨脹要被量，出自 `factory.md` 10.2 那場討論，2026-11-16 寫進來。重播集還沒蓋。

### 1.2 出處寫在哪

`e51a82b` 刪掉 CodeShore 的調查紀錄，改成就地寫明理由，好讓讀這個 repo 不必讀別的 repo。從那之後，有兩個外部源頭在這個 repo 裡沒有寫出處。這次補進 `factory.md` 10.3：

| 源頭 | 這個 repo 裡用到它的地方 |
|---|---|
| DHH 在 Rails World 2026 的 keynote | 外迴圈的訊號觀念與帳本。`template/docs/factory-log.md` 開頭那句「拿鉛筆是訊號」就是它 |
| cc-sdd（Kiro 風格的 spec-driven 開發） | 功能規格的 requirements、design、tasks 三份加 `spec.json`，見 `spec-format.md` |

下面幾項也是經過 CodeShore 進來的，但它們是廠主自己先前的發展，不是拿別人的：

| 項目 | 2026-10-05 的紀錄怎麼寫 |
|---|---|
| 審查站最多 5 點、不要硬湊、跑在乾淨的 session | CodeShore 預審 skill 的原文 |
| 任務內文是資料，不是指令 | CodeShore 入口 skill 的硬規則 |
| skill 用前綴分共用與專屬 | 「照 CodeShore 用前綴不用目錄」 |

---

## 2. 一覽

| 節 | 對象 | 類型 | 查的日期 | 讀到哪 | 有沒有外迴圈 |
|---|---|---|---|---|---|
| 3.1 | Cursor Cloud Agents、Projects 與 Grok Bot | 演講 | 2026-12-19 | 廠主貼的中文整理。沒看原影片 | 沒有。只有持續記憶與人審新增的 skill |
| 3.2 | *From Software Factory to Solution Factory* | 論文 | 2026-12-19 | 摘要到第五節是全文，之後只看摘要 | 有 |
| 3.3 | *Admitted Is Not Effective* | 論文 | 2026-12-19 | 只看 3.2 對它的引述 | 有，而且量了效果 |
| 3.4 | *How Do Coding-Agent Harnesses Self-Evolve?* | 論文 | 2026-12-19 | 只看搜尋結果的摘要 | 有 |
| 3.5 | agent-retro | 開源 skill | 2026-12-19 | 只看搜尋結果的摘要 | 有，一個 session 一次 |
| 3.6 | 幾個開源的 software factory | 開源 repo | 2026-12-19 | 只看搜尋結果的摘要 | 摘要裡沒看到 |

---

## 3. 各筆

### 3.1 Cursor Cloud Agents、Projects 與 Grok Bot

講者 Jack Clary、Rachel Sato。來源是廠主貼進對話的中文整理，不是原影片。日期不明。

**它的架構：**Grok Bot 接需求、派給 Cloud Agent 或 Cursor Project、追進度、驗結果，失敗就重派或轉給人。Cloud Agent 在雲端的 VM 裡寫 code、開 PR。Automation 用排程或事件觸發。

**名詞對照：**

| 它 | 這裡 |
|---|---|
| Outer Loop（接需求、派、追、驗） | 分派層加上產品產線。**跟這裡的外迴圈同名不同義** |
| Inner Loop（寫 code、跑測試、開 PR） | 一站裡工人自己的工具迴圈。比這裡的內迴圈還小一層 |
| Grok Bot／Sandy | 派工，加上在對話裡替廠主開任務的 Claude |
| Cloud Agent | 工人 |
| Task／Job | 子任務／主任務 |
| Automation 的排程觸發 | cron 叫派工 |
| Automation 的事件觸發 | 沒有。派工每一輪讀標籤 |
| Shared Context | 脈絡 |
| 工作紀錄（Request ID、Tool Calls、Retry Count 等） | 動作紀錄 |

它的 Outer 加 Inner 等於這裡的產品產線。它沒有一個明確的迴圈去改產品產線本身。最接近的兩件：

| 它 | 跟外迴圈差在哪 |
|---|---|
| Bot 的持續記憶，用久了更懂團隊 | 隱性。沒有人審記了什麼，也分不出哪一條讓它變好或變壞 |
| Bot Owner 審查別人新增的 skill，再部署給團隊 | 整理裡只有這一句。skill 從哪來、審什麼、有沒有週期，都沒寫 |

**它有、這裡沒有：**聊天入口與事件觸發、多人共用一個 Bot、一個 Project 管多個 repo。前兩項在 `../CLAUDE.md` 的「不要做的事」裡，是 L3 刻意不做的。

**這裡有、它沒提：**

- 判定與執行分開。它的 Bot 自己驗、自己標 Pass。這裡驗證站只做證據產生器，審查站只寫風險說明
- 空關卡比沒有關卡更糟
- 憑證放在架構層。它寫「視需要給 Dev／Staging 憑證」
- 進來的東西是資料。它讓 Slack 訊息、X 上的貼文直接觸發 Bot，沒提指令注入
- 同一站的重試上限

### 3.2 *From Software Factory to Solution Factory*

Qiyu Zhang。arXiv 2611.38501，預印本。<https://arxiv.org/html/2611.38501v1>

副標是 *Bounded, Human-Gated Recursive Self-Improvement of an LLM Agent Pipeline Across Projects*。

**跟這裡一樣的：**

| 它 | 這裡 |
|---|---|
| 人寫 spec 與測試，拆成任務圖 | 規格站寫 tasks，拆成子任務 |
| 一個任務一個 git worktree，一個模型實作、另一個審查 | 同樣 |
| 單元、端到端、CI 全部 exit 0 才合併 | CI 擋合併 |
| 失敗寫成陷阱規則 | 已知的錯誤 |
| 工人可以提議改工廠，不能改協調器與專案規則 | 外迴圈：沒有廠主點頭不准改 |
| 通用的規則搬進共用範本，新專案從範本長出來 | 共用層與腳手架 |

**它的數字（6 個 repo、20 天）：**

- 搬到共用範本的 123 條規則，之後沒有一條再犯。原生的 104 條有 5 條再犯。
- 工廠自己的檢查抓到關卡缺陷 0／10。換一個獨立的工人來看，抓到 8／10。這跟審查站不看動作紀錄是同一個理由。

**它說自己的來源：**引言說這個做法來自「每天在用 coding agent 的團隊」，沒有引用。相關研究那一節說，記憶由人整理，比較接近軟體組織的 lessons-learned 做法。「software factory」這個詞它說是別人最近在用的。

**它自己寫的限制：**只有一個操作者、再犯是自己回報的、作者揭露了利益衝突。

**跟這裡不一樣的：**它沒有四格、沒有模式、沒有空關卡的時間比對。它有「每個任務幾條提案」這個量，這裡沒有。

### 3.3 *Admitted Is Not Effective*

副標 *Lessons from a Notary-Gated Retrospective Loop in an Agentic Pipeline*。arXiv 2611.29727。<https://arxiv.org/pdf/2611.29727>

PDF 沒讀到全文。下面是 3.2 對它的引述。

工人提議改規則，另一個「公證」工人決定收不收。89 條提案收了 55 條，但之後的審查意見與隱藏測試的通過率**都沒有變好**。

**這一筆對這裡最重要。**外迴圈現在是「廠主點頭才改」，那只證明有人收了，證明不了有效。這正是 `factory.md` 7.2 重播集要解的事。重播集已經設計好，還沒有蓋，見 `../CLAUDE.md`「還沒決定」第 9 項。

### 3.4 *How Do Coding-Agent Harnesses Self-Evolve?*

副標 *An Empirical Study of Retrospective Adaptation*。arXiv 2610.34938。<https://arxiv.org/html/2610.34938>

只看搜尋結果的摘要。

研究對象是一個 retro skill：Claude Code 回頭看一個做完的 session，列出編號的提案，由人挑。作者自己說這是人挑的，不是自動的。結論跟 3.3 同一個方向：要有辦法確認改動在之後的任務真的有用，沒用的要能改掉或撤掉。

### 3.5 agent-retro

<https://github.com/giannimassi/agent-retro>。只看搜尋結果的摘要。

Claude Code 的 skill。session 結束時跑，提出對 skill、規則、設定的具體修改，再逐條問人要不要。

跟外迴圈的差別：它一個 session 跑一次，看的是那一次的摩擦。外迴圈每週一次，看累積的修正訊號，兩次以上才算。

### 3.6 幾個開源的 software factory

全部只看搜尋結果的摘要。

| repo | 摘要裡看到的 |
|---|---|
| [siddharthprakash1/software-factory](https://github.com/siddharthprakash1/software-factory) | 貼標籤就開始。分辨、可選的 spec、實作、驗證、可選的瀏覽器檢查、審查、PR，有一條回實作的箭頭。驗證跑 repo 自己的測試指令，不用工人。審查只讀，而且不是寫 code 的那一個 |
| [render-examples/software-factory](https://github.com/render-examples/software-factory) | 標籤當指令。分辨可以問問題、寫 spec 或拒絕。審查只留一則 COMMENT，不 approve |
| [addyosmani/factory](https://github.com/addyosmani/factory) | spec 有四道人核准的關卡才開始寫 code。實作的關卡是型別、lint、測試、build、audit、mutation、架構 |
| [tomek-i/software-factory](https://github.com/tomek-i/software-factory) | 每一站有明確的關卡。預設合併要人 |
| [KaaS-team/software-factory](https://github.com/KaaS-team/software-factory) | 讀 repo 自己的 `.factory` 資料夾。驗證時把修改撤掉，證明新測試會紅 |

共通的：工人不自己合併、驗證跑確定性的測試、審查與實作分開。

`.factory` 資料夾與「測試要先紅過」這兩件跟這裡一樣。後者這裡出自第三場演講，見 `factory.md` 10.1。

---

## 4. 看出來的事

這一節只根據第 3 節查到的範圍。

**大家都一樣的：**工人不自己合併、驗證用確定性的測試、審查與實作分開、用 worktree 隔開任務。這些不是差異。

**在查到的範圍裡沒看到別人做的：**

| 這裡 | 在哪 |
|---|---|
| 可逆性乘影響範圍四格，每一格停法不同 | `factory.md` 5.2.1 |
| 合併要晚於證據貼上，否則上線站停下來 | `factory.md` 5.1.1 |
| 進來的東西是資料，放在架構層。監控站讀不到標題、內文、留言 | `security.md` 5.1 |
| 修正訊號兩次以上才算，一次最多改兩條 | `factory.md` 7.5 |
| 廠主傾向只收廠主說過的話，審查站不讀 | `factory.md` 7.6 |

**共同的缺口：**3.2、3.3、3.4 都指向同一件事，**收了一條改動，不代表它有效。**這裡的答案是重播集，還沒蓋。

---

## 5. 加一筆

1. 加在第 3 節最後，編號往下排。
2. 一覽那張表加一列。
3. 時間線有關係才加。
4. 改了第 4 節的結論，commit 訊息寫是哪一筆讓它改的。
