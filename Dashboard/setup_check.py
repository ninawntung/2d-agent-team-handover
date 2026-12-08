"""Setup Check for the 2D Agent Team.

The person does not run this themselves: they open the team folder in Claude Code or Codex and type
「請幫我完成第一次設定」. The AI follows SETUP.md and may run `python Dashboard/setup_check.py`
(Windows or macOS). Tools\\Setup Check.cmd remains as a maintainer backup.

No questions. With no options it does everything that is safe to do automatically:
  - checks Python 3.11 or newer (the dashboard uses tomllib)
  - Windows: installs the dashboard's Python packages (flask, psutil, pywin32) from Installers\\wheels without
    internet (from the internet only when the offline install fails). macOS: skipped, the dashboard is Windows-only
  - checks Claude Code and Codex CLI: at least one is required (Round 9); one missing is only a note
  - checks the folders in .codex/local-paths.json (Logo Layout Tool, Affinity skills)
  - only when Claude Code is installed: copies missing Affinity skills into ~/.claude/skills (%USERPROFILE%\\.claude\\skills on Windows; never overwrites a different version)
  - connects Claude Code to Affinity's MCP server:
        claude mcp add --transport sse --scope user affinity http://localhost:6767/sse
The screen shows a few short progress lines and one ending: 「✅ 全部完成…」 or a short numbered list of what the
person must do. Every technical detail (paths, versions, optional notes) goes to Logs\\setup-check-<date>.txt.
Safe to run again: it only installs what is missing.

Options:  --details   also show the technical details on screen
          --ask       ask Y/N before each install or connection (the old interactive behaviour)
          --no-write  change nothing: no package install, no skills copy, no Claude MCP change (for tests)
          --no-log    do not write the log file (for tests)
          --no-input  never ask questions (kept for compatibility; this is already the default)
"""
from pathlib import Path
from datetime import datetime
import filecmp
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from urllib.request import urlopen

TEAM = Path(__file__).resolve().parent.parent
LOCAL_PATHS = TEAM / ".codex" / "local-paths.json"
REQUIREMENTS = Path(__file__).resolve().parent / "requirements.txt"
WHEELS = TEAM / "Installers" / "wheels"
CLAUDE_SKILLS = Path.home() / ".claude" / "skills"   # same folder as %USERPROFILE%\.claude\skills on Windows
WINDOWS = sys.platform == "win32"

OK, WARN, BAD, INFO = "✅", "⚠️", "❌", "ℹ️"
LOG_DIR = TEAM / "Logs"

DEFAULTS = {"logo_tool_root": "Logo Agent", "affinity_skills": "Skills/Affinity"}
PACKAGES = [("flask", "flask"), ("psutil", "psutil"), ("pywin32", "win32api")]
AFFINITY_MCP_URL = "http://localhost:6767/sse"
AFFINITY_MCP_ADD = ["mcp", "add", "--transport", "sse", "--scope", "user", "affinity", AFFINITY_MCP_URL]


def resolve(value):
    """Expand %USERPROFILE% and ~; a relative value is inside the team folder; empty stays empty."""
    if not isinstance(value, str) or not value.strip():
        return ""
    path = Path(os.path.expandvars(os.path.expanduser(value.strip())))
    return os.path.normpath(path if path.is_absolute() else TEAM / path)


def load_local_paths():
    try:
        data = json.loads(LOCAL_PATHS.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def find_claude():
    """Claude Code on PATH, then the native installer's ~/.local/bin, then the copy bundled with Claude Desktop."""
    exe = shutil.which("claude.exe") or shutil.which("claude")
    if exe:
        return exe
    for name in ("claude.exe", "claude"):
        local = Path.home() / ".local" / "bin" / name
        if local.is_file():
            return str(local)
    bundled = Path(os.environ.get("LOCALAPPDATA", "")) / "Claude-Data"
    found = [p for p in bundled.glob("*/claude-code/*/*/claude.exe") if p.is_file()] if os.environ.get("LOCALAPPDATA") else []
    return str(max(found, key=lambda p: p.stat().st_mtime)) if found else None


def find_codex():
    """Codex CLI on PATH (required: the team runs on Codex and Claude)."""
    return shutil.which("codex.exe") or shutil.which("codex") or shutil.which("codex.cmd")


def skill_folders(root):
    root = Path(root)
    return sorted(p for p in root.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()) if root.is_dir() else []


def same_tree(a, b):
    """True when every file in skill folder a exists in b with identical bytes."""
    for file in Path(a).rglob("*"):
        if file.is_file():
            other = Path(b) / file.relative_to(a)
            if not other.is_file() or not filecmp.cmp(file, other, shallow=False):
                return False
    return True


def run_claude(claude, args):
    """Run Claude Code with args without a window. Returns (exit code, output); (None, "") when it cannot run."""
    try:
        result = subprocess.run([claude, *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                                timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired):
        return None, ""
    return result.returncode, (result.stdout or "") + (result.stderr or "")


def has_affinity_mcp(claude):
    """True when "claude mcp list" shows a server at Affinity's address (localhost:6767/sse)."""
    text = run_claude(claude, ["mcp", "list"])[1].lower()
    return "localhost:6767/sse" in text or "127.0.0.1:6767/sse" in text


def add_affinity_mcp(claude):
    """claude mcp add --transport sse --scope user affinity http://localhost:6767/sse"""
    return run_claude(claude, AFFINITY_MCP_ADD)[0] == 0


def affinity_mcp_running(url=AFFINITY_MCP_URL):
    """True when Affinity is open with its MCP server on (the address answers 200 text/event-stream)."""
    try:
        with urlopen(url, timeout=3) as response:
            return response.status == 200 and "text/event-stream" in response.headers.get("Content-Type", "")
    except (OSError, ValueError):
        return False


def handover_copy_guard(team=None):
    """Same rule as the dashboard: the handover copy is not checked or installed on the previous owner's PC.
    Returns the message to show, or an empty string when the folder has been renamed."""
    if (team or TEAM).name.casefold() != "handover package":
        return ""
    return ("這是交接用的副本（Handover Package），不會在這部電腦上檢查或安裝。\n"
            "請先把整個資料夾複製到新電腦，並把資料夾改名為「2D Agent Team」，"
            "然後在 Claude 打開那個資料夾，輸入「請幫我完成第一次設定」。\n\n"
            "This is the handover copy (Handover Package). Setup does not run on this PC.\n"
            "Copy the whole folder to the new PC and rename it \"2D Agent Team\" first, then open it in Claude "
            "and type 「請幫我完成第一次設定」.")


def main(argv):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    ask = "--ask" in argv and "--no-input" not in argv and sys.stdin is not None and sys.stdin.isatty()
    write = "--no-write" not in argv
    details = "--details" in argv
    todo, log = [], [f"2D Agent Team Setup Check {datetime.now():%Y-%m-%d %H:%M:%S}", f"Team folder: {TEAM}",
                     f"Options: {' '.join(argv) or '(none)'}"]

    def note(text):
        """Technical detail: log file always, screen only with --details."""
        log.append(text)
        if details:
            print("   " + text)

    def step(text):
        print(text)
        log.append("== " + text)

    def must(text, why):
        """Something the person has to do: one plain sentence on screen, the reason in the log."""
        if text not in todo:
            todo.append(text)
        note(f"TODO: {text} | {why}")

    def allowed(question):
        if not write:
            return False
        return input(question + " 輸入 Y 再按 Enter（其他鍵 = 不要）：").strip().lower() == "y" if ask else True

    print("2D Agent Team 安裝檢查（不用回答問題，請稍等）\n")

    step("正在檢查 Python…")
    v = sys.version_info
    note(f"Python {v.major}.{v.minor}.{v.micro} at {sys.executable}")
    note(f"System: {sys.platform}" + ("" if WINDOWS else " (dashboard, agent windows and Logo Layout Tool are Windows-only)"))
    if v < (3, 11):
        must("請安裝 Python 3.11（Windows：資料夾內 Installers 有安裝程式）。", "Python older than 3.11")

    missing = [name for name, module in PACKAGES if importlib.util.find_spec(module) is None] if WINDOWS else []
    if not WINDOWS:
        note("Dashboard packages: skipped (the dashboard runs on Windows only)")
    note("Packages missing: " + (", ".join(missing) or "none"))
    if missing:
        step("正在安裝控制台套件…")
        if allowed("要現在安裝缺少的套件嗎？"):
            result = None
            if WHEELS.is_dir() and any(WHEELS.glob("*.whl")):
                note(f"pip install offline from {WHEELS}")
                result = subprocess.run([sys.executable, "-m", "pip", "install", "--no-index", "--find-links", str(WHEELS),
                                         "-r", str(REQUIREMENTS)], capture_output=True, text=True, errors="replace")
                note((result.stdout or "")[-3000:] + (result.stderr or "")[-3000:])
            if result is None or result.returncode != 0:
                note("pip install from the internet")
                result = subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(REQUIREMENTS)],
                                        capture_output=True, text=True, errors="replace")
                note((result.stdout or "")[-3000:] + (result.stderr or "")[-3000:])
            importlib.invalidate_caches()
            missing = [name for name, module in PACKAGES if importlib.util.find_spec(module) is None]
        if missing:
            must("控制台套件未能安裝：請把 Logs 資料夾內最新的 setup-check 記錄檔交給團隊維護。",
                 "still missing: " + ", ".join(missing))

    step("正在檢查 AI 程式…")
    codex = find_codex()
    claude = find_claude()
    note(f"Codex CLI: {codex or 'not found'}")
    note(f"Claude Code CLI: {claude or 'not found'}")
    if not claude and not codex:
        must("請安裝 Claude Code 或 Codex CLI（最少一個），並用你的帳戶登入一次（見指南第 2 步）。",
             "neither claude nor codex found")
    elif not claude:
        note("Claude Code not installed: Affinity skills and the Affinity connection are skipped (they need Claude)")
    elif not codex:
        note("Codex CLI not installed: fine, the team runs on Claude")

    data = load_local_paths()
    note(f"local-paths.json: {'read' if data is not None else 'missing or invalid'} ({LOCAL_PATHS})")
    broken = data is None
    data = data or {}
    paths = {key: resolve(data.get(key, default)) for key, default in DEFAULTS.items()}
    logo = paths["logo_tool_root"]
    need = [n for n in ("logo-layout-tool.html", "Open Logo Tool.vbs", "runtime/node.exe") if not logo or not (Path(logo) / n).is_file()]
    if not WINDOWS:
        need = [n for n in need if n == "logo-layout-tool.html"]   # the .vbs launcher and node.exe are Windows files
    note(f"Logo tool folder: {logo or '(empty)'}" + (f" missing {', '.join(need)}" if need else " OK"))
    skills_root = paths["affinity_skills"]
    skills = skill_folders(skills_root) if skills_root else []
    note(f"Affinity skills folder: {skills_root or '(empty)'} ({len(skills)} skills)")
    if need or not skills or broken:
        must("團隊資料夾不完整：請把整個資料夾重新複製一次（見指南第 1 步）。",
             "local-paths.json, Logo Agent or Skills/Affinity incomplete")

    if skills and not claude:
        note("Affinity skills: skipped (Claude Code not installed)")
    if skills and claude:
        absent = [s for s in skills if not (CLAUDE_SKILLS / s.name).is_dir()]
        differ = [s for s in skills if (CLAUDE_SKILLS / s.name).is_dir() and not same_tree(s, CLAUDE_SKILLS / s.name)]
        note(f"Claude skills folder {CLAUDE_SKILLS}: {len(skills) - len(absent)} of {len(skills)} installed")
        for s in differ:
            note(f"Kept the existing different version of {s.name} (not overwritten; no action needed)")
        if absent:
            step("正在安裝 Affinity 技能…")
            if allowed(f"要把 {len(absent)} 個 Affinity 技能安裝給 Claude 嗎？"):
                CLAUDE_SKILLS.mkdir(parents=True, exist_ok=True)
                for s in absent:
                    try:
                        shutil.copytree(s, CLAUDE_SKILLS / s.name)
                        note(f"Installed skill {s.name}")
                    except OSError as error:
                        note(f"Could not install skill {s.name}: {error}")
                absent = [s for s in skills if not (CLAUDE_SKILLS / s.name).is_dir()]
            if absent:
                must("Affinity 技能未能安裝：請把 Logs 資料夾內最新的 setup-check 記錄檔交給團隊維護。",
                     "skills not installed: " + ", ".join(s.name for s in absent))

    if claude:
        step("正在連接 Claude 和 Affinity…")
        connected = has_affinity_mcp(claude)
        note(f"Claude MCP 'affinity' (localhost:6767/sse): {'already connected' if connected else 'not connected'}")
        if not connected and allowed("Claude 未連接 Affinity。要現在連接嗎？"):
            note("Running: claude " + " ".join(AFFINITY_MCP_ADD))
            add_affinity_mcp(claude)
            connected = has_affinity_mcp(claude)
            note(f"After adding: {'connected' if connected else 'still not connected'}")
        if not connected:
            must("未能連接 Claude 和 Affinity：請先打開 Claude Code 登入一次。",
                 "claude mcp add did not register affinity")
    else:
        note("Affinity connection: skipped (Claude Code not installed; Codex cannot use Affinity's MCP server)")
    running = affinity_mcp_running() if claude else False
    note(f"Affinity MCP server answering now: {'yes' if running else 'no (Affinity closed or MCP off; no action needed today)'}")

    log_file = ""
    if "--no-log" not in argv:
        try:
            LOG_DIR.mkdir(parents=True, exist_ok=True)
            path = LOG_DIR / f"setup-check-{datetime.now():%Y-%m-%d}.txt"
            with open(path, "a", encoding="utf-8") as handle:
                handle.write("\n".join(log + [f"Result: {'OK' if not todo else str(len(todo)) + ' to do'}", "", ""]))
            log_file = str(path.relative_to(TEAM)) if path.is_relative_to(TEAM) else str(path)
        except OSError:
            log_file = ""

    print()
    if todo:
        print(f"還有 {len(todo)} 件事要做：")
        for number, text in enumerate(todo, 1):
            print(f"  {number}. {text}")
        print("\n做好後跟 Claude 或 Codex 說「請幫我檢查設定」。")
    elif WINDOWS:
        print(f"{OK} 全部完成，可以雙擊 Open Dashboard.cmd 開始。")
    else:
        print(f"{OK} 全部完成。")
        print("提醒：控制台（Open Dashboard.cmd）和標誌排版工具目前只支援 Windows；在 Mac 上請直接在 Claude 或 Codex 使用團隊。")
    if claude and not codex:
        print("提醒：這部電腦只有 Claude，控制台的「使用」請揀 Claude。")
    if codex and not claude:
        print("提醒：這部電腦只有 Codex。Affinity 程式內的組合、修改和儲存要用 Claude 帳戶，或你自己在 Affinity 手動做；其他工作都可以用 Codex。")
    if not todo and claude and not running:
        print("提醒：做 Affinity 工作時，要先打開 Affinity 並開啟 MCP（見指南第 2A 節）。")
    if log_file:
        print(f"（詳細記錄：{log_file}）")
    return 1 if todo else 0


if __name__ == "__main__":
    if handover_copy_guard():
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
        print(handover_copy_guard())
        raise SystemExit(1)
    raise SystemExit(main(sys.argv[1:]))
