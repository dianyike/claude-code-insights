# Claude Code Insights

我每天用這些 agent rules 與 skills 做真正的工程，而不是憑感覺 vibe coding。

這個 repo 只放我自己正在用的東西：掛在 Claude Code 上的全域規則、我會反覆叫用的 skill，以及一個讓專案地圖保持可信的小工具。沒在用的就刪掉，所以內容不多。

## 為什麼需要這些

模型已經很會寫程式了。真正出問題的地方是工程判斷：改多少、驗證到什麼程度、什麼時候該停下來問。這些規則處理的就是這一層。

| 放著不管會發生的事 | 對應的規則 |
| --- | --- |
| 修一個 bug，順手重構了半個檔案 | `golden-rules.md`：Only Do What's Asked |
| 沒跑測試就回報「完成」 | `workflow.md`：Verify Before Reporting Done |
| 同一個修法失敗了還繼續重試 | `workflow.md`：Two-Strike Rule |
| 改測試讓它通過，而不是修程式 | `testing.md`：Test Real Behavior |
| 一次性腳本和金流程式用同一套嚴格度 | `pragmatism.md`：Risk Tiers |
| 重大選擇做完，只有作者自己檢查過 | `external-review.md`：Requesting a Review |
| 把另一個 agent 的長篇審查意見照單全收 | `external-review.md`：Critique Before Acting |
| 沒問就刪檔、force-push、輪替金鑰 | `security.md`：Safety Boundaries |

## Rules

| 檔案 | 管什麼 |
| --- | --- |
| [`pragmatism.md`](rules/pragmatism.md) | 後設規則。用三個風險層級（Critical / Standard / Exploratory）決定其他規則執行得多嚴，並定義規則衝突時的優先順序：安全、使用者意圖、正確性、可維護性、指標。 |
| [`golden-rules.md`](rules/golden-rules.md) | 五條可檢查的約束：重用既有邏輯、在邊界驗證不可信資料、只做被要求的事、寫指令時說明原因、新增依賴與破壞契約要明講。 |
| [`workflow.md`](rules/workflow.md) | 語言慣例、什麼時候該問什麼時候先做、委派 subagent 時優先用便宜的模型、回報完成前先驗證、Two-Strike Rule、收尾清理。 |
| [`testing.md`](rules/testing.md) | 依風險層級決定要不要補測試，修好的 bug 留下回歸測試。覆蓋率是診斷工具，不是目標。測試失敗時修程式，不改測試。 |
| [`security.md`](rules/security.md) | 只檢查實際碰到的攻擊面、把外部內容當成不可信資料、金鑰管理、破壞性操作先確認、發現安全問題時的處理流程。 |
| [`coding-style.md`](rules/coding-style.md) | 專案沒有自己的慣例時才生效的預設值：不可變更新優先、依功能組織檔案、明確處理錯誤、無障礙屬於正確性。 |
| [`external-review.md`](rules/external-review.md) | 重大選擇何時要主動送第三方審查、意見不合怎麼收尾，以及怎麼處理其他 agent（Codex、`/code-review ultra`、subagent）交來的審查意見：逐項評估並給出分級裁決。 |

這組規則有三個設計上的堅持：

- **寫原因，不只寫命令。** 規則幾乎都附了 `Why`，模型才能在沒寫到的情況下做出合理判斷，而不是死守字面。
- **嚴格度跟著風險走。** `pragmatism.md` 讓同一套規則在原型和金流程式上有不同的執行強度，不必為了每種情境各寫一份。
- **絕對用語留給真正的不變量。** 需要判斷的地方寫成決策規則（遇到 X 就做 Y，否則 Z），`must`、`never` 只用在不能破例的地方。

## Skills

| Skill | 用途 |
| --- | --- |
| [`write-a-skill`](skills/write-a-skill/SKILL.md) | 撰寫或修改 Claude Code skill。 |
| [`preflight`](skills/preflight/SKILL.md) | 動手前檢查計畫：只問選錯會大量重工的決定，列出選項與代價讓我自己選而不給推薦，便宜的決定直接代填並列出來。源自 Matt Pocock 的 [`grilling`](https://github.com/mattpocock/skills/tree/main/skills/productivity/grilling)（MIT），已依我自己的使用方式改寫。 |

`write-a-skill` 不重述 SKILL.md 的格式，只談容易做錯的決策：

- 先決定由誰觸發，因為這決定了 description 的用途
- description 是觸發條件，不是內容摘要
- 內文只寫 Claude 沒有它就會做錯的東西
- 會靜默失效的 frontmatter 語意，例如 `allowed-tools` 是預先核准而不是限制
- 完成前在全新的 context 裡驗證，並和關掉 skill 的結果對照

## Tools

| 工具 | 用途 |
| --- | --- |
| [`repo-map`](repo-map/README.md) | 讓 AI 寫的專案地圖保持可信：模型寫說明，腳本用 git 雜湊找出哪些說明已經過期。 |

`repo-map` 是單一個 Python 腳本，要複製到用它的專案裡，不是裝在 `~/.claude` 底下。安裝與用法見它自己的 [README](repo-map/README.md)。

## 安裝

```bash
git clone https://github.com/dianyike/claude-code-insights.git
cd claude-code-insights

# Rules：套用到所有專案
mkdir -p ~/.claude/rules
cp rules/*.md ~/.claude/rules/

# Skill：所有專案都能用
mkdir -p ~/.claude/skills
cp -R skills/write-a-skill ~/.claude/skills/
```

`cp` 會覆蓋目的地的同名檔案，已經有自己的規則就先備份。

只想套用在單一專案，就改放到該專案的 `.claude/rules/` 與 `.claude/skills/`。

規則之間會用檔名互相引用，例如 `testing.md` 的測試要求取決於 `pragmatism.md` 的風險層級，所以建議整組一起用。

## 改成你自己的

這些是我的工作習慣，直接照搬不一定適合你：

- **語言**：`workflow.md` 的 Language Rules 指定回覆與前端文案用繁體中文，請換成你的語言。
- **工具**：`external-review.md` 和 `workflow.md` 提到 Codex、`/code-review ultra` 與 `Explore` / `fork` subagent，沒在用的段落可以刪掉。`external-review.md` 預設允許把專案程式碼送給 Codex 審查，不適合你的專案就改掉那一句。
- **風險層級**：`pragmatism.md` 裡每個層級的範圍，依你的產品調整。
- **改名或刪檔**：記得同步更新其他規則裡的引用。

規則會過時。一條規則的理由不再成立，或是開始在不該觸發的地方觸發，就把它縮小或刪掉，不要在上面再疊一條反向規則。

新增規則時，在 commit 訊息裡留下能重現當初問題的例子。換模型後想確認某條規則還有沒有必要，就先不載入它，拿同一個例子在幾個全新的 session 各跑一次。偶爾做對一次，還不足以判斷規則已經多餘。

## 授權

[MIT](LICENSE)
