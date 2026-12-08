---
name: logo-agent-live-html-side-by-side
description: Logo Agent pops up the launcher HTML at run start so the Owner watches live script adjustments
roles: logo_agent
type: preference
updated: 2026-11-24
---

At the start of every Logo Agent run (including Claude CLI runs from the dashboard), pop up the Logo Layout Tool page before any adjustment: run `runtime\node.exe logo-cli.cjs open` in the Logo Tool folder (`logo_tool_root` in `.codex/local-paths.json`). That starts the helper if needed and opens `http://127.0.0.1:18765` in the Owner's default browser. In the Claude desktop app, the built-in browser pane can be used instead. Open it once per run; if the Owner says it is already open, do not open another. Then make changes only through the scripts (`load`, `set`, `save`, `export`) so the Owner sees them update live.
**Why:** The previous owner asked on 2026-11-24 to watch adjustments in real time, side by side.
**How to apply:** Inherited owner preference; follow it until the Owner changes it. Never use the old file:/// tab. Tell the Owner the page is up and which folder is loaded.
