# 第一次設定

Read this file when the person types 「請幫我完成第一次設定」 (first-time setup) or 「請幫我檢查設定」 (check the setup), or asks in other words to set up or check this team folder. It works the same in **Claude Code** and in **Codex**. This is a setup conversation, not a dashboard role: do not adopt an agent profile.

The person is not technical. They have copied this folder, installed Claude Code or Codex (at least one, whichever account they have), signed in, and installed Affinity. They should never need to run a `.cmd` file, type a command or edit a file. You do the checks and fixes; they act only when something needs their hands (approve, install, sign in, switch on MCP in Affinity).

## How to talk

- Plain Traditional Chinese (Hong Kong wording), short sentences, no jargon. Say what you are doing in one line per step, e.g. 「正在檢查 Python…」.
- Ask only when the person must act, or before anything outside the rules below. One question at a time, with exactly what to click.
- Before the first command that needs permission, tell them once: 「我執行指令前會請你批准，按允許（Allow / Approve）就可以。」
- End with the short report in step 8.

## Safety rules

- **Handover copy guard.** If this folder is named `Handover Package`, stop. Say: 「這是交接用的副本，不會在這部電腦上設定。請把整個資料夾複製到新電腦，改名為「2D Agent Team」，在 Claude 或 Codex 打開那個資料夾，再輸入「請幫我完成第一次設定」。」 Change nothing.
- If the folder has another name, suggest renaming it to 「2D Agent Team」 after setup, and continue.
- Never read, move or change client data: client project folders, `Requests/`, `Live/`, `.agent-sessions/`, `Memory/`. Do not edit `AGENTS.md`, `CLAUDE.md`, `.codex/` or `Dashboard/` code.
- Inside the team folder you may create `Logs/`. Outside it you may change only the AI tools' own setup: install the dashboard's Python packages, copy skills into `~/.claude/skills/` and register the Affinity MCP server in Claude's user config. Ask first before anything else outside the folder (installing Python, Claude Code or Codex CLI, changing PATH).
- Never overwrite an existing skill that differs from the bundled one; keep it and mention it.
- Do not start the dashboard and do not open browsers unless the person asks or a sign-in needs it.

## Running under Codex: sandbox and approvals

Codex normally works inside a sandbox: it may write only inside this folder and has no network unless the person approves. Steps 3–5 install Python packages and (when Claude Code is present) write to `~/.claude/`, which is outside the folder.

- Before such a command, say plainly: 「下一步要在團隊資料夾以外安裝（例如 Python 套件），Codex 會問你批准，請按 Approve。」 Then run it with the approval request; do not try to get around the sandbox.
- If a step is refused, blocked or fails because of the sandbox or missing network, do not fail silently. Tell the person in one sentence what could not be done and give the simplest alternative:
  - Python packages or Affinity skills: 「請在 Codex 再說一次『請幫我檢查設定』，到批准畫面按 Approve。」 If approval is impossible on this PC, ask a maintainer to double-click `Tools\Setup Check.cmd` (same check, runs outside the sandbox).
  - Python missing: 「請雙擊資料夾內 Installers\python-3.11.9-amd64.exe，剔選『Add python.exe to PATH』再按 Install Now，裝好後再跟我說『請幫我檢查設定』。」
  - Network needed (internet fallback for packages, installing a program): explain that Codex needs permission to go online, or give the official download page for the person to open.
- **Codex cannot use the Affinity MCP.** Under Codex you can still register it for Claude (step 5) when Claude Code is installed, but you cannot test the Affinity tools yourself.

## Step 1. Which computer, which AI

1. Find the operating system (Windows or macOS) and the team folder path.
2. You know which product you are running in (Claude Code or Codex). Then check which programs are installed:
   - Claude Code: `claude --version`; also try `~/.local/bin/claude` and, on Windows, the copy that comes with Claude Desktop: `%LOCALAPPDATA%\Claude-Data\*\claude-code\<version>\*\claude.exe` (newest).
   - Codex CLI: `codex --version` (on Windows also try `codex.cmd --version`).
3. **At least one is required.** You are running in one of them, so normally this is met. If the CLI of the product you are running in is not found (for example Claude Desktop without a `claude` on PATH, or the Codex app without a `codex` on PATH), note it: the dashboard opens agent windows with the CLI, so offer to install that CLI in step 6.
4. Tell the person what this means, once, honestly:
   - Both: 「Claude 和 Codex 都有：全部功能都可以用。」
   - Claude only: 「只有 Claude：全部功能都可以用，控制台的「使用」請揀 Claude。」
   - Codex only: 「只有 Codex：分層、圖像、標誌、Excel 等工作都可以做；但 Affinity 程式內的工作（組合 .af、修改圖像、儲存）要用 Claude 帳戶，或你自己在 Affinity 手動做。」
5. On macOS say: 「Mac 版本屬預覽版，實機測試待完成。控制台用 Open Dashboard.command；代理在 Terminal 開啟，後續對話直接在該視窗輸入。」 Read MAC.md for prerequisites and limitations.

## Step 2. Python (3.11 or newer)

The dashboard uses Python's `tomllib`, so it needs Python 3.11 or newer (3.8 is not enough).

- **Windows**: try `python`, then `py -3`, then `%LOCALAPPDATA%\Programs\Python\Python311\python.exe`. Test with `<python> -c "import sys; print(sys.version)"`; the Microsoft Store shortcut that only opens the Store counts as missing. If none is 3.11+, ask: 「這部電腦未有 Python。我可以用資料夾內的安裝程式幫你安裝嗎？（只裝給你自己的帳戶）」 With a yes, run `Installers\python-3.11.9-amd64.exe /quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1` and use the full path `%LOCALAPPDATA%\Programs\Python\Python311\python.exe` for the rest of this session (PATH changes need a new window). Under Codex this needs approval; if refused, give the double-click alternative above.
- **macOS**: check `python3 --version`; Python 3.11+ is required for the dashboard. Use the official python.org universal2 installer if missing. With approval, run `Tools/Setup Check.command`; it creates `.venv-mac/` and runs the shared check with that environment's Python. Never install packages into Apple's system Python. See MAC.md for download/security guidance.

## Step 3. Run the bundled check

Run `<python> Dashboard/setup_check.py --details` from the team folder (under Codex, request approval: it installs packages and may write to `~/.claude/`). It asks no questions and, on its own:
- Windows: installs dashboard packages (flask, psutil, pywin32) offline from `Installers/wheels` (internet fallback). macOS: installs Flask/psutil into `.venv-mac/` from PyPI; Windows wheels and pywin32 are not used;
- checks that at least one of Claude Code and Codex CLI is installed (one missing is only a note);
- checks `.codex/local-paths.json`, `Logo Agent/` and `Skills/Affinity/`;
- only if Claude Code is installed: copies the 11 Affinity skills into `~/.claude/skills/` (never overwrites a different version) and registers the Affinity MCP server with Claude Code; otherwise skips both with a note;
- writes the details to `Logs/setup-check-<date>.txt`.

Read its output. Each numbered to-do is something to fix or explain. If the script cannot run (no Python on a Mac, sandbox refusal, or it fails), do steps 4 and 5 by hand.

## Step 4. By hand: packages and skills

- Packages (Windows only): `<python> -m pip install --no-index --find-links Installers/wheels -r Dashboard/requirements.txt`; if that fails, the same without `--no-index --find-links Installers/wheels` (needs internet; under Codex, needs approval).
- Skills, only if Claude Code is installed: for each folder in `Skills/Affinity/` that contains `SKILL.md`, copy the whole folder to `~/.claude/skills/<same name>/` when it is not there yet. There are 11. Skip and mention any that already exist with different content. Without Claude Code, skip this: the skills are for Claude.

## Step 5. Connect Claude to Affinity (only if Claude Code is installed)

Without Claude Code, skip this step and say: 「Affinity 連接要用 Claude，這部電腦沒有 Claude，所以略過。」 Codex cannot use Affinity's MCP server.

1. Run `claude mcp list`. If no server points at `localhost:6767/sse`, run exactly:
   `claude mcp add --transport sse --scope user affinity http://localhost:6767/sse`
   and list again.
2. If no `claude` program can be run, add the same server to Claude's user config file `~/.claude.json` (back it up first next to it as `.claude.json.bak-<date>`): set `mcpServers.affinity` to `{"type": "sse", "url": "http://localhost:6767/sse"}` and keep everything else unchanged.
3. Test: request `http://localhost:6767/sse` with a 3-second timeout. A `200` answer with `text/event-stream` means Affinity is open with MCP on.
   - Not answering: ask 「請打開 Affinity，到 Settings → Model Context Protocol，開啟 Enable MCP server，然後重開 Affinity。做好後告訴我。」 Test again when they reply. If they cannot do it now, it is a reminder, not a failure.
   - Answering, running in Claude: if Affinity tools are already available in this conversation, call a read-only one (list the open documents) to confirm. A newly added server appears only in a new conversation, so otherwise say: 「連接已設定。下次開新的 Claude 對話時，Affinity 工具就會出現。」
   - Answering, running in Codex: say 「Affinity 已開着；Claude 會用這個連接（Codex 不能直接操作 Affinity）。」

## Step 6. The other AI program (optional)

At least one is enough. If one is missing, say so in one line and offer, without pressing:
- Codex CLI missing: 「如果你有 ChatGPT 帳戶，我可以照官方說明幫你安裝 Codex CLI。要嗎？」 With a yes, use the install command on the official page https://developers.openai.com/codex/cli for this system (macOS: `curl -fsSL https://chatgpt.com/codex/install.sh | sh`), then `codex --version`, then `codex login status`; if not signed in, run `codex login` (it opens the browser) and ask the person to sign in with their own account.
- Claude Code missing: 「如果你有 Claude 帳戶（Pro、Max、Team 或 Enterprise），我可以照官方說明幫你安裝 Claude Code；Affinity 程式內的工作需要它。要嗎？」 With a yes, use the official command from https://code.claude.com/docs/en/setup (Windows PowerShell: `irm https://claude.ai/install.ps1 | iex`; macOS: `curl -fsSL https://claude.ai/install.sh | bash`), then run steps 4–5.
- A missing program the person does not want is not a to-do.

## Step 7. Signed in

For each installed program, check the sign-in: `codex login status`; for Claude, `claude auth status` if it exists, otherwise a short `claude -p "ok"` that returns. If one is not signed in, ask the person to open that program once and sign in with their own account.

## Step 8. Report

Finish with this shape, filled with real results only:

```
✅ Python 3.11.9
✅ 控制台套件已安裝            (Windows only)
✅ Claude Code 已安裝並登入
ℹ️ Codex CLI 未安裝（可選：有 ChatGPT 帳戶才需要）
✅ 11 個 Affinity 技能已安裝給 Claude       (only with Claude)
✅ Claude 已連接 Affinity（Affinity 開着時可以用）   (only with Claude)

還有 1 件事要做：
1. 打開 Affinity，開啟 Enable MCP server。

完成後：Windows 雙擊 Open Dashboard.cmd 開始。
```

Codex only: replace the two Affinity lines with 「ℹ️ Affinity 程式內的工作（組合、修改、儲存）要用 Claude 帳戶，或你自己在 Affinity 手動做；其他工作都可以用 Codex。」 and add 「控制台的「使用」請揀 Codex。」 Claude only: add 「控制台的「使用」請揀 Claude。」

On macOS, replace the last line with: 「Mac：雙擊 Open Dashboard.command。代理在 Terminal 開啟，後續對話直接在該視窗輸入。此版本仍待 Mac 實機測試；標誌工具另需 Node.js 22 或以上。」

For 「請幫我檢查設定」 follow the same steps: check first, fix only what is missing, and report the same way.

## Note for maintainers

`Tools/Setup Check.cmd` runs the same `Dashboard/setup_check.py` by double-click on Windows, outside any AI sandbox. It is a backup for maintainers; colleagues use the sentence above.
