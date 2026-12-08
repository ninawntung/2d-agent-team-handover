安裝程式及官方下載連結
更新：2026-12-07（團隊維護 Agent Upgrade）

全部連結都是官方網站。請只從這些網站下載，不要用第三方下載站。
登入和訂閱要用你自己的帳戶，不能由前負責人轉交。

────────────────────────────────────────
這個資料夾已經有的檔案（不用上網）
────────────────────────────────────────
python-3.11.9-amd64.exe
  Python 3.11.9（Windows 64 位元）官方安裝程式，來自 python.org/ftp/python/3.11.9/
  （這是 3.11 系列最後一個有 Windows 安裝程式的版本。）
  大小：26,216,840 bytes
  MD5：e8dcd502e34932eebcaf1be056d5cbcd（與 python.org 發佈頁公佈的相同）
  SHA256：5ee42c4eee1e6b4464bb23722f90b45303f79442df63083f05322f1785f5fdde
  數碼簽署：Python Software Foundation（Windows 驗證為有效）
  安裝時：一定要剔選「Add python.exe to PATH」，然後按「Install Now」。
  官方頁面：https://www.python.org/downloads/release/python-3119/

wheels\
  控制台需要的 Python 套件（flask、psutil、pywin32 及其相依套件），
  來自官方套件庫 PyPI（pypi.org），適用 Windows 64 位元 + Python 3.11。
  第一次設定時（在 Claude 或 Codex 輸入「請幫我完成第一次設定」），AI 會先用這裏的檔案安裝，不需要上網。

────────────────────────────────────────
要上網下載的程式（官方連結）
────────────────────────────────────────
最少要有 Claude 或 Codex 其中一個（按你有的帳戶）；兩個都有最好。Affinity 程式內的工作只可以用 Claude。

1. Claude Desktop（Claude 桌面程式；可以在這裏做第一次設定：Code 分頁 → 選擇團隊資料夾）
   https://claude.com/download

2. Claude Code（控制台用來開啟 Claude 代理視窗；Claude Desktop 已附帶，Claude 在設定時會檢查）
   https://code.claude.com/docs/en/setup

3. Codex（有 ChatGPT 帳戶時安裝；Codex 桌面版可以做第一次設定：Add new project → 選擇團隊資料夾；
   控制台用 Codex CLI 開啟 Codex 代理視窗，設定時 AI 會檢查）
   https://github.com/openai/codex
   https://developers.openai.com/codex/cli
   Codex 桌面版：https://developers.openai.com/codex/app

4. Affinity（by Canva）
   https://www.affinity.studio/
   連接 Claude 的步驟見「交接 SOP.html」第 2A 節：在 Affinity 啟用 MCP 伺服器；有 Claude 時，第一次設定會自動連接。
   （Codex 不能連接 Affinity。）
   教學影片：https://www.youtube.com/watch?v=8HrRi3IYcWo&t=44s
