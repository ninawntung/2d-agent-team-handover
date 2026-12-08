# 2D Agent Team · 2D 設計代理團隊

A local design workspace with nine specialist agents and a Team Coordinator for project standards, image separation, logo filing and Excel records. Windows support plus macOS preview launchers are included. You retain creative direction, visual review and final-release decisions.

本機設計工作平台，設有九個專責代理及團隊統籌，協助管理項目標準、圖像分層、標誌歸檔及 Excel 記錄。支援 Windows，並附 macOS 預覽版啟動程式；創作方向、視覺檢查及最後發佈由你決定。

**[Browse the SOP / 瀏覽操作說明](https://ninawntung.github.io/2d-agent-team-handover/)** · **[Open Logo Layout Tool / 線上開啟標誌排版工具](https://ninawntung.github.io/2d-agent-team-handover/logo-layout-tool.html)** · **[Logo guide online / 線上標誌教學](https://ninawntung.github.io/2d-agent-team-handover/logo-layout-guide.html)** · **[Download ZIP / 下載完整套件](https://github.com/ninawntung/2d-agent-team-handover/archive/refs/heads/main.zip)**

The website provides the SOP, tutorial and a manual browser version of the Logo Layout Tool. The dashboard, agent-controlled Logo Layout Tool and native applications run on your own computer. The dashboard supports **繁體中文 / English**; the detailed SOP is in Traditional Chinese.

網站提供操作說明、教學及可手動操作的標誌排版工具，並非網上控制台。控制台、代理控制的標誌排版工具及原生應用程式在你的電腦執行。控制台可切換**繁體中文／English**；詳細 SOP 為繁體中文。

## Quick start / 快速開始

1. Download and **extract the whole ZIP**. Rename the extracted folder to `2D Agent Team` and keep its contents together.
   下載並**解壓整個 ZIP**，把解壓後的資料夾改名為 `2D Agent Team`，保留完整內容。
2. Install and sign in to **Codex CLI or Claude Code** using your own account. At least one is needed; installing both is optional. The dashboard needs the corresponding CLI to open agent windows.
   安裝 **Codex CLI 或 Claude Code**，並以自己的帳戶登入。最少需要其中一個，毋須兩個都有；控制台透過相應 CLI 開啟代理視窗。
3. Open this folder in Codex or Claude Code and ask: **「請幫我完成第一次設定」** / **“Please complete the first-time setup using SETUP.md.”** Follow any installation, sign-in or approval prompts.
   在 Codex 或 Claude Code 開啟本資料夾，輸入上述句子，按提示完成安裝、登入及必要批准。
4. After setup, double-click **`Open Dashboard.cmd`** on Windows or **`Open Dashboard.command`** on Mac. Use the language switch at the top right to choose Traditional Chinese or English.
   設定完成後，Windows 雙擊 **`Open Dashboard.cmd`**，Mac 雙擊 **`Open Dashboard.command`**；在右上角切換繁體中文或 English。

The launcher deliberately refuses to run from a folder named exactly `Handover Package` (case-insensitive). `2D Agent Team` is the recommended working folder name; the GitHub ZIP's default folder name is not blocked by that guard.

啟動程式會阻止名稱正好為 `Handover Package` 的資料夾執行（不分大小寫）。建議工作資料夾名稱為 `2D Agent Team`；GitHub ZIP 的預設資料夾名稱不會觸發此限制。

## Requirements / 所需環境

| Component / 項目 | Requirement / 要求 |
|---|---|
| Platforms / 平台 | Windows launchers plus macOS preview `.command` launchers. Native Mac smoke test pending. / Windows 啟動程式及 macOS 預覽版 `.command`；Mac 實機測試待完成。 |
| Python | Dashboard requires Python **3.11+**. A Windows 64-bit Python 3.11.9 installer and matching offline packages are included. Setup checks and installs required packages. / 控制台需要 Python **3.11 或以上**；附 Windows 64 位元 Python 3.11.9 安裝程式及配套離線套件，設定程序會檢查並安裝所需套件。 |
| AI tools | Your own account and applicable access for at least one CLI: Codex or Claude Code. Accounts and subscriptions are not included. / 最少一個 CLI：Codex 或 Claude Code，使用自己的帳戶及相應使用權限；不包含帳戶或訂閱。 |
| Affinity workflows only | Install and sign in to Affinity, enable its MCP server, and use **Claude Code** for work inside Affinity. Codex cannot directly operate this integration. These applications are not bundled. / 如需在 Affinity 內工作，須安裝並登入 Affinity、啟用 MCP，並使用 **Claude Code**；Codex 無法直接操作此連接，套件亦不包含這些應用程式。 |
| Logo Layout Tool | Windows Node runtime bundled; Mac requires native Node.js 22+. / 附 Windows Node 執行環境；Mac 需要原生 Node.js 22 或以上。 |

Mac users: read [MAC.md](MAC.md) first. Python 3.11+ is required; the launcher creates a local virtual environment and downloads Mac-compatible dependencies. New agent requests open in Terminal; continue follow-ups directly there. Dashboard follow-up injection and the Windows console screenshot-paste helper are not supported on Mac. Native Intel/Apple Silicon operation still needs a real-Mac smoke test.

Mac 請先閱讀 [MAC.md](MAC.md)：需要 Python 3.11 或以上，啟動程式會建立本機虛擬環境及下載 Mac 套件。新要求在 Terminal 開啟，後續對話直接在該視窗輸入；不支援控制台訊息注入及 Windows 截圖貼上助手。Intel／Apple Silicon 的實機測試仍待完成。

## Team roles / 團隊分工

| Role / 角色 | Responsibility / 職責 |
|---|---|
| Team Coordinator / 團隊統籌 | Route a task through the appropriate specialists. / 協調合適的專責代理。 |
| Info Provider / 資料管理員 | Maintain project standards and brief the team. / 管理項目標準並提供工作資料。 |
| Image Generator / 圖像生成 | Generate concepts from the project brief. / 按項目要求生成概念圖。 |
| Layer Designer / 分層設計師 | Separate images and prepare editable SVG or Affinity layer packages. / 圖像分層、可編輯 SVG 及 Affinity 分層套件。 |
| Affinity Designer / Affinity 設計師 | Assemble, revise, save and export inside Affinity through Claude. / 透過 Claude 在 Affinity 組合、修改、儲存及匯出。 |
| Logo Filing / 標誌歸檔 | File original logos against the project checklist. / 按項目清單歸檔原始標誌。 |
| Excel Records / Excel 記錄 | Maintain workbooks and checklist records. / 維護工作簿及清單記錄。 |
| Logo Agent / 標誌排版 | Operate the Logo Layout Tool. / 操作標誌排版工具。 |
| Consultant / 顧問 | Read-only answers about team records and usage. / 唯讀查詢團隊記錄及用量。 |
| Agent Upgrade / 團隊維護 | Maintain configuration, dashboard and filing conventions. / 維護設定、控制台及歸檔規則。 |

Keep client files in their own project folders. Select that folder in the dashboard; do not commit client files, credentials or runtime records to this repository.

客戶檔案應保存在各自的項目資料夾，並在控制台選取該資料夾；不要把客戶檔案、登入憑證或執行記錄提交到本儲存庫。

## Package guide / 套件導覽

| Path / 路徑 | Contents / 內容 |
|---|---|
| [START HERE.md](START%20HERE.md) | Traditional Chinese introduction / 繁體中文入門。 |
| [SETUP.md](SETUP.md) | First-time setup procedure for the AI assistant / 給 AI 助手的首次設定程序。 |
| [交接 SOP.html](%E4%BA%A4%E6%8E%A5%20SOP.html) | Offline SOP; open in a browser / 離線操作說明，以瀏覽器開啟。 |
| [Dashboard/](Dashboard/) | Local dashboard, checks and maintenance utilities / 本機控制台、檢查及維護工具。 |
| [.codex/](.codex/) · [.agents/](.agents/) | Role settings, policies and team skills / 角色設定、政策及團隊技能。 |
| [Logo Agent/](Logo%20Agent/) | Logo Layout Tool and local runtime / 標誌排版工具及本機執行環境。 |
| [Skills/Affinity/](Skills/Affinity/) | Bundled Affinity workflow skills / 附帶的 Affinity 工作技能。 |
| [Installers/](Installers/) | Python installer, offline packages and official download references / Python 安裝程式、離線套件及官方下載資料。 |
| [FOLDER GUIDE.txt](FOLDER%20GUIDE.txt) | Full folder map / 完整資料夾地圖。 |
| [WEBSITE.md](WEBSITE.md) | How the online SOP is synchronized and published / 網上 SOP 的同步及發佈方式。 |
| [HANDOVER-MANIFEST.json](HANDOVER-MANIFEST.json) | File inventory and SHA-256 checksums / 檔案清單及 SHA-256 校驗值。 |

The website publishes only `docs/`. Download the full ZIP for local use; browsing the website does not install or launch any desktop tools.

網站只發佈 `docs/`。本機使用請下載完整 ZIP；瀏覽網站不會安裝或啟動任何桌面工具。

## Online Logo Layout Tool / 線上標誌排版工具

**[Open the working tool / 開啟可操作工具](https://ninawntung.github.io/2d-agent-team-handover/logo-layout-tool.html)** — select your logo folder and arrange logos manually in the browser. This is separate from the tutorial demonstration. Local agent scripts and live agent control require the downloaded package and its Open Logo Tool launcher.

選取你的標誌資料夾，即可在瀏覽器手動排版；這是可操作的工具，與教學示範不同。代理腳本及即時代理控制需要下載完整套件，並透過 Open Logo Tool 啟動程式執行。

## 標誌排版教學 / Logo layout guide

**[Open online / 線上開啟：標誌更新流程詳細教學](https://ninawntung.github.io/2d-agent-team-handover/logo-layout-guide.html)** — 工作卡 4 的六個步驟，加上真正標誌排版工具的 14 步示範（虛構示例標誌），每步有手動操作及代理指示；示範不會儲存或更改任何檔案。 The six steps of job card 4 plus a 14-step demo of the real Logo Layout Tool with fictional sample logos, manual controls and agent prompts; the demo saves and changes nothing.

**[logo-layout-guide.html — open online / 線上開啟](https://ninawntung.github.io/2d-agent-team-handover/logo-layout-guide.html)**

Offline: download and extract the complete package, then open `logo-layout-guide.html` in your browser. 離線使用：下載並解壓完整套件，再以瀏覽器開啟 `logo-layout-guide.html`。
