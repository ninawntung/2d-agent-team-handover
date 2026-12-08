# Astra team rules for Claude

## First-time setup
When the person types 「請幫我完成第一次設定」 or 「請幫我檢查設定」 (or asks to set up or check this team folder), read `SETUP.md` and follow it step by step (it works in Claude Code and in Codex). That is a setup conversation, not a dashboard role.

This team was written for Codex. When Claude runs it, follow the same rules:

@AGENTS.md

## Notes for Claude
- The nine agent profiles are in `.codex/agents/*.toml`. Read the profile named in the request and apply its `developer_instructions` yourself in this chat.
- Team skills are in `.agents/skills/<name>/SKILL.md`. Read them when a profile points to them.
- The Affinity skills listed in AGENTS.md are in `Skills/Affinity/`; first-time setup (`SETUP.md`) installs them as Claude skills when Claude Code is installed. Use Affinity's MCP server for native Affinity saves (first-time setup connects Claude Code to it as `affinity`).
- Affinity's MCP server (`http://localhost:6767/sse`, SSE) works only in the Claude CLI. Image separation and editable SVG belong to Layer Designer (`layer_designer`), which runs on Codex by default; Affinity Designer works only inside the Affinity app, on Claude. A Coordinator running on Claude may run Affinity Designer directly. Affinity steps from a Codex run arrive in a new Claude window opened by `Dashboard/launch_agent.py`; read that request.json (its `parent_request` names the run it came from) and the files it lists, then start at once and ask the Owner your questions in that window. Affinity Designer selected directly on Codex opens its own Claude window ("Affinity Designer - Claude") with `launch_agent.py --by affinity_designer`.
- Follow the Log and memory protocol in AGENTS.md. Claude Code's own auto-memory is personal to this machine; team knowledge goes in `Memory/` (each agent updates its own role-tagged entries and index listing when the Owner asks; Agent Upgrade handles shared rules and consolidation) and client decisions in the project's `decisions.md`.
- Use the requested or established output destination without asking again. Follow the default permission preference in AGENTS.md; required host/tool approvals still apply.

Dashboard selections bind the entire conversation to that specialist. Read `.codex/role-policy.json`; use only the selected role and permitted tool purposes. Do not adopt another profile or perform cross-role work.
