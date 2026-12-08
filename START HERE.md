# 由這裏開始

這是 2D 設計團隊：**9 個專責代理 + 團隊統籌**，用 AI 幫你做設計、分層、標誌歸檔、Excel 清單和排版。你是**負責人**：創作方向、視覺檢查和最後發佈都由你決定。

## 第一次使用

1. 把整個資料夾複製到這部電腦，改名為「**2D Agent Team**」。
2. 安裝 **Claude Code** 或 **Codex CLI**（按你有的帳戶，最少一個；兩個都有最好）。Claude Code 用 Claude 桌面版最簡單；Codex 用 Codex 桌面版（ChatGPT 桌面程式）最簡單。
3. 用你自己的帳戶登入你裝了的 Claude 或 Codex。
4. 安裝並登入 **Affinity**，在 Affinity 開啟 MCP（見 `交接 SOP.html` 第 2A 節）。
5. 打開團隊資料夾：**Claude** 桌面版 → 上方的 **Code** 分頁 → 在輸入框下面按資料夾按鈕（project folder），揀「2D Agent Team」；或 **Codex** 桌面版 → **Add new project**（Windows 也可按 Ctrl+O），揀「2D Agent Team」。
6. 輸入一句：**請幫我完成第一次設定**。Claude 或 Codex 會檢查和安裝（Python、控制台套件；有 Claude 時再加 Affinity 技能和 Affinity 連接），只在要你做事時才問你；它問可否執行或請你批准時，按允許（Allow／Approve）就可以。
7. 見到「✅ 全部完成」後，雙擊 **`Open Dashboard.cmd`** 打開控制台。控制台預設是中文，右上角可切換 English。

**只有一個帳戶可以嗎？** 可以。Claude 或 Codex 都可以做分層、圖像、標誌、Excel 等工作；但 **Affinity 程式內的工作**（組合 .af、修改圖像、儲存）要用 **Claude**，因為只有 Claude 可以連接 Affinity。只有 Codex 時，這部分要用 Claude 帳戶，或你自己在 Affinity 手動做。

完整說明在 **`交接 SOP.html`**（雙擊即可，用瀏覽器開，可以列印）。

**Mac（預覽版）：** 先讀 [MAC.md](MAC.md)，安裝 Python 3.11 或以上，雙擊 `Open Dashboard.command`。首次開啟會建立本機 Python 環境及下載依賴。代理在 Terminal 開啟，後續對話直接在該視窗輸入；控制台後續訊息注入及 Windows 截圖貼上助手不適用於 Mac。標誌工具使用 `Logo Agent/Open Logo Tool.command`，需要 Node.js 22 或以上。原生 Intel／Apple Silicon 實機測試仍待完成。

## 團隊成員

| 控制台名稱 | 內部 id | 做甚麼 |
|---|---|---|
| 團隊統籌 | coordinator | 帶領整隊完成一個任務，需要你決定時會停下來問你 |
| 圖像生成 | image_generator | 根據項目資料生成概念圖（預設三個方案） |
| 資料管理員 | info_provider | 記錄項目標準：標誌、字型、字體大小、文字、顏色 |
| 分層設計師 | layer_designer | 圖像分層：分層 PNG、location.json、可編輯 SVG（預設用 Codex） |
| Affinity 設計師 | affinity_designer | 在 Affinity 程式內組合 .af、修改、儲存及匯出（只用 Claude） |
| 標誌歸檔 | logo_filing | 按清單把標誌歸檔 |
| Excel 記錄 | excel_records | 更新 Excel 清單 |
| 標誌排版 | logo_agent | 操作標誌排版工具（Logo Layout Tool） |
| 顧問 | consultant | 回答有關記錄、Token 和時間的問題（只讀） |
| 團隊維護 | agent_upgrade | 維護團隊設定和整理資料夾 |

## 使用的 AI 模型

- 用 **Codex** 執行：全部代理及統籌都用 **gpt-6-astra**，推理程度 **medium**（設定在 `.codex/config.toml`）。控制台會加上 **Approve for me**（`--approve-for-me`），由系統自動審批例行操作（已決定保留）。
- 用 **Claude** 執行：控制台使用 **Claude Opus 5.5**（`claude-opus-5-5`）。

兩者都要用**你自己的帳戶和訂閱**登入。圖像分層（分層 PNG、location.json、可編輯文字、可編輯 SVG）由**分層設計師**做，預設用 Codex；Affinity 程式內的組合、修改、儲存和匯出由 **Affinity 設計師**做，一定用 Claude（只有 Claude 可以連接 Affinity）。選分層設計師時「使用」會自動轉為 Codex，選 Affinity 設計師時會轉為 Claude；用 Codex 時，到 Affinity 程式內的步驟會自動開一個標題為「Affinity Designer - Claude」的 Claude 視窗，並帶上你的要求和分層檔案；請在那個視窗繼續。控制台要保持開着：Codex 的代理是由控制台代為打開這些視窗的。

## 重要檔案

- `交接 SOP.html`：日常操作說明（中文）。
- `SETUP.md`：給 Claude／Codex 看的第一次設定步驟（你只要說「請幫我完成第一次設定」）。
- `.codex/local-paths.json`：這部電腦上的資料夾位置（標誌排版工具、Affinity 技能）。預設指向本資料夾內的 `Logo Agent` 和 `Skills/Affinity`，平時不用改。
- `Logo Agent/`：標誌排版工具（不含客戶資料）。
- `Skills/Affinity/`：Affinity 技能；有 Claude 時，第一次設定會安裝給 Claude。
- `Installers/`：Python 3.11.9 安裝程式、離線套件及官方下載連結（`README.txt`）。
- `FOLDER GUIDE.txt`：資料夾地圖。
- `Tools/`：維護人員用的後備工具（例如 `Setup Check.cmd`），平時不用。
- `AGENTS.md` / `CLAUDE.md`：給 AI 看的團隊規則，請不要自行修改；要改請找「團隊維護」。
