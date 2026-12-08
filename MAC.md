# macOS setup / Mac 設定

macOS support is a **preview**: platform branches and regression tests have been checked on Windows; a real Intel/Apple Silicon Mac smoke test is still required. The Windows launchers remain available.

macOS 支援屬於**預覽版本**：已在 Windows 檢查平台分支及回歸測試，仍須在真正的 Intel／Apple Silicon Mac 實機試用。Windows 啟動程式保留不變。

## Open the dashboard / 開啟控制台

1. Extract the entire package to a writable folder, preferably named `2D Agent Team`. Do not run from inside the ZIP or a folder still named `Handover Package`.
   解壓整個套件到可寫入的資料夾，建議名稱為 `2D Agent Team`；不要在 ZIP 內或仍名為 `Handover Package` 的資料夾執行。
2. Install **Python 3.11+** using the [official macOS universal2 installer](https://www.python.org/downloads/macos/) for Intel or Apple Silicon. Sign in to your own Codex CLI or Claude Code. These are separate installations, not bundled Mac binaries.
   安裝官方 **Python 3.11 或以上 universal2** 版本，適用 Intel 及 Apple Silicon，並登入自己的 Codex CLI 或 Claude Code；套件沒有附帶這些 Mac 安裝程式。
3. Double-click **`Open Dashboard.command`**. It creates `.venv-mac/` inside this folder and downloads Flask/psutil dependencies on first use. Keep its Terminal window open while using the dashboard. No system Python packages are changed.
   雙擊 **`Open Dashboard.command`**。首次使用會在本資料夾建立 `.venv-mac/`，並下載 Flask／psutil 所需套件；使用時請保持該 Terminal 視窗開啟，不會修改系統 Python 套件。
4. For first-time Affinity skills/Claude MCP setup, open the folder in your AI app and ask it to follow `SETUP.md`, or use **`Tools/Setup Check.command`**. Installing skills or registering MCP may require your approval.
   首次設定 Affinity 技能／Claude MCP，請在 AI 程式開啟本資料夾並要求依照 `SETUP.md`，或使用 **`Tools/Setup Check.command`**；安裝技能或登記 MCP 可能需要你批准。

If macOS blocks a downloaded launcher, inspect the file and follow [Apple's per-app security guidance](https://support.apple.com/en-us/102445), including System Settings → Privacy & Security → Open Anyway when appropriate. Do not disable Gatekeeper or remove quarantine recursively. If an extraction utility loses executable permissions, ask your AI setup assistant to restore executable permission only on the package's `.command` launchers.

如 macOS 阻止開啟下載的啟動程式，請先檢查檔案並依照 Apple 的個別程式安全指引；適用時可在「系統設定 → 私隱與保安」選擇「仍要開啟」。不要停用 Gatekeeper 或批量移除隔離屬性。如解壓工具遺失執行權限，請 AI 設定助手只為套件內的 `.command` 啟動程式恢復執行權限。

## What works differently / 使用差異

- New requests, attachments and Claude Affinity handoffs use native **Terminal** windows. Type follow-ups directly in the same agent Terminal window. Dashboard follow-up injection and Windows console screenshot-paste helper are not available on Mac; use a new dashboard window for a separate task. Upload images through the dashboard.
  新要求、附件及 Claude Affinity 交接會使用 **Terminal** 視窗。後續指示請直接在同一代理 Terminal 視窗輸入；Mac 不提供控制台後續訊息注入或 Windows 控制台截圖貼上助手。獨立任務可開新的控制台代理視窗，圖片請經控制台上傳。
- Use absolute Mac project paths such as `/Users/yourname/Projects/Client A`. Client project isolation still applies.
  項目路徑使用完整 Mac 路徑，例如 `/Users/yourname/Projects/Client A`；客戶項目仍須分開。
- Affinity work requires a Mac version with the MCP integration enabled and Claude Code; Codex does not directly operate Affinity. This package does not install or license Affinity.
  Affinity 工作需要具備並啟用 MCP 的 Mac 版本及 Claude Code；Codex 不會直接操作 Affinity。本套件不包含 Affinity 安裝或授權。
- For the Logo Tool, use its `Open Logo Tool.command` and install Node.js **22+** for your Mac architecture. Chrome or Edge is required for unattended SVG export; see the tool's own notes. Windows `node.exe` is not used on Mac.
  標誌工具使用 `Open Logo Tool.command`，並安裝適合 Mac 架構的 Node.js **22 或以上**。自動 SVG 匯出需要 Chrome 或 Edge；詳見工具說明。Mac 不會使用 Windows 的 `node.exe`。

## Maintainer smoke test / 維護人員實機測試

On a real Mac, verify first launch in a path containing spaces/Chinese, both dashboard languages, new Codex and Claude windows, project binding, attachment upload, direct Terminal follow-ups, the Affinity handoff, and Logo Tool startup/export. Check cancellation and missing-dependency messages. Until that is complete, do not describe native macOS operation as verified.

請在真正 Mac 測試含空格／中文的資料夾路徑、控制台雙語、新 Codex／Claude 視窗、項目綁定、附件、Terminal 後續對話、Affinity 交接，以及標誌工具啟動／匯出；亦須檢查取消及缺少依賴時的提示。在完成前，不應聲稱 Mac 實機運作已獲驗證。
