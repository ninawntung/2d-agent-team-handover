"""Hand one step of a team run to an agent in a new window (command line only).

Affinity serves its MCP server as SSE (http://localhost:6767/sse), which only the Claude CLI can use. Affinity MCP
work that reaches a Codex run therefore moves to Affinity Designer in a new Claude window.

A Team Coordinator on Codex hands an Affinity step off:

  python Dashboard/launch_agent.py --agent affinity_designer --engine claude ^
      --from-request "Requests/<parent request folder>" --task "Assemble the layer package into a layered .af" ^
      --files "<layer package folder>" "<location.json>" --by coordinator_01

Affinity Designer selected directly on Codex hands itself off (the original request text and files come along):

  python Dashboard/launch_agent.py --agent affinity_designer --engine claude ^
      --from-request "Requests/<its own request folder>" --task "<the instruction>" --by affinity_designer

It creates a new request folder whose request.json carries project_path, save_in and workflow from the parent request
plus parent_request, opens the agent window with the dashboard's own launch code (app.open_window), sets the agent's
live status, and prints the new request folder, session id and window title.

Inside the Codex sandbox a window would inherit the sandbox (no network, no writes outside the team folder), so a
Claude CLI started there cannot work. When the dashboard is running, or when this process cannot write outside the
team folder, the helper queues the handoff in Requests/.handoff-queue instead; the dashboard (which runs outside the
sandbox) opens the window and writes a receipt that this helper waits for.
"""
from argparse import ArgumentParser
from datetime import datetime
from pathlib import Path
import json
import os
import re
import shutil
import sys
import tempfile
import time
import uuid

import agent_log
import app

COORDINATOR_ID = re.compile(r"^coordinator_\d{2,}$")
TASK_STATUS_WORDS = 15
# Agents that may hand themselves off to another engine when selected directly.
SELF_HANDOFF = {"affinity_designer": "claude"}
QUEUE_NAME = ".handoff-queue"
HEARTBEAT = "dashboard.json"
HEARTBEAT_FRESH = 15        # seconds: a running dashboard refreshes its heartbeat every few seconds
RECEIPT_WAIT = 30           # seconds the helper waits for the dashboard to open the window
QUEUE_MAX_AGE = 30 * 60     # seconds: older queued handoffs are not opened (no surprise windows hours later)


def specialists():
    return {agent for agent in app.load_roles() if agent != app.COORDINATOR}


def engine_found(engine):
    if engine == "claude":
        return bool(app.find_claude())
    return bool(shutil.which("codex.exe") or shutil.which("codex"))


def window_title(agent, by):
    """The title of the new window, so the agent can tell the Owner which window to use."""
    name = app.load_roles()[agent]["name"]
    return f"{name} - Claude" if by == agent else name


def queue_folder():
    return app.TEAM / "Requests" / QUEUE_NAME


def parent_folder(value):
    folder = Path(value)
    folder = (folder if folder.is_absolute() else app.TEAM / folder).resolve()
    requests = (app.TEAM / "Requests").resolve()
    if requests not in folder.parents or not (folder / "request.json").is_file():
        raise ValueError(f"--from-request must be a request folder inside {requests} that has a request.json.")
    return folder


def check_by(agent, engine, by, source):
    """--by is a Coordinator id, or the agent itself for a self-handoff of a directly selected agent."""
    if COORDINATOR_ID.match(by or ""):
        return False
    if by and by == agent and agent in SELF_HANDOFF:
        if engine != SELF_HANDOFF[agent]:
            raise ValueError(f"{agent} hands itself off only to {SELF_HANDOFF[agent]}.")
        if source.get("agent") != agent:
            raise ValueError(f"--by {agent} needs --from-request to be {agent}'s own request folder.")
        return True
    raise ValueError("--by must be the Coordinator's id, such as coordinator_01, or affinity_designer for its own handoff.")


def sandboxed():
    """True when this process cannot write outside the team folder (the Codex workspace-write sandbox)."""
    if any(name.upper().startswith("CODEX_SANDBOX") for name in os.environ):
        return True
    try:
        with tempfile.NamedTemporaryFile(dir=Path.home(), prefix=".astra-handoff-", delete=True):
            return False
    except OSError:
        return True


def dashboard_running(now=None):
    try:
        data = json.loads((queue_folder() / HEARTBEAT).read_text(encoding="utf-8"))
        return abs((now or time.time()) - float(data["time"])) <= HEARTBEAT_FRESH
    except (OSError, ValueError, KeyError, TypeError):
        return False


def prepare(agent, engine, from_request, task, files, by, stage="separation"):
    """Validate and write the handoff request. Returns (folder, data, self_handoff)."""
    if agent not in specialists():
        raise ValueError(f"Unknown agent {agent!r}. Choose one of: {', '.join(sorted(specialists()))}.")
    if engine not in app.ENGINES:
        raise ValueError(f"Unknown engine {engine!r}. Choose one of: {', '.join(sorted(app.ENGINES))}.")
    if stage not in agent_log.STAGES:
        raise ValueError(f"--stage must be one of {', '.join(agent_log.STAGES)}.")
    task = (task or "").strip()
    if not task or len(task) > 20000:
        raise ValueError("--task must be a non-empty instruction of up to 20,000 characters.")
    parent = parent_folder(from_request)
    source = json.loads((parent / "request.json").read_text(encoding="utf-8"))
    self_handoff = check_by(agent, engine, by, source)
    if not engine_found(engine):
        name = "Claude Code (claude)" if engine == "claude" else "Codex CLI (codex)"
        raise FileNotFoundError(f"{name} was not found on this PC, so no window was opened.")
    paths = []
    carried = (source.get("files") or []) if self_handoff else []
    for item in [*carried, *(files or [])]:
        path = Path(item)
        path = (path if path.is_absolute() else Path.cwd() / path).resolve()
        if not path.exists():
            raise ValueError(f"Input not found: {item}")
        if str(path) not in paths:
            paths.append(str(path))
    project_path = source.get("project_path", "") or ""
    workflow = source.get("workflow", "") or "general"
    if workflow not in agent_log.WORKFLOWS:
        workflow = "general"
    folder = app.new_request_folder()
    data = dict(agent=agent, role_policy=app.load_roles()[agent], engine=engine, request=task, files=paths,
                save_in=source.get("save_in", "") or "", project_path=project_path, workflow=workflow,
                parent_request=str(parent), handed_off_by=by, window_title=window_title(agent, by))
    if self_handoff:
        data.update(original_request=source.get("request", ""), handed_off_from_engine=source.get("engine", ""))
    app.write_request(folder, data)
    return folder, data, self_handoff


def set_status(data, stage):
    words = data["request"].split()
    summary = " ".join(words[:TASK_STATUS_WORDS]) + (" …" if len(words) > TASK_STATUS_WORDS else "")
    by = "" if data["handed_off_by"] == data["agent"] else data["handed_off_by"]
    agent_log.write_status(data["agent"], "working", summary, stage, data["project_path"], by, data["workflow"])


def open_now(folder, data, stage):
    """Open the window from this process (outside a sandbox). Returns the session id."""
    try:
        session_id, _name, _delivery = app.open_window(data["engine"], data["agent"], folder, data["project_path"],
                                                       name=data["window_title"])
    except (OSError, ValueError) as error:
        raise ValueError(f"Request saved at {folder}, but the window did not open: {error}") from error
    set_status(data, stage)
    return session_id


def enqueue(folder, data, stage):
    """Ask the running dashboard to open the window. Returns the queue item path."""
    queue = queue_folder()
    queue.mkdir(parents=True, exist_ok=True)
    item = queue / f"{folder.name}.json"
    temp = item.with_name(item.name + "." + uuid.uuid4().hex + ".tmp")
    temp.write_text(json.dumps(dict(request_folder=str(folder), agent=data["agent"], engine=data["engine"],
                                    stage=stage, queued=time.time()), ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, item)
    return item


def wait_receipt(item, timeout=None):
    receipt = item.with_name(item.stem + ".result.json")
    end = time.monotonic() + (RECEIPT_WAIT if timeout is None else timeout)
    while time.monotonic() < end:
        try:
            return json.loads(receipt.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            time.sleep(.5)
    return None


def handoff(agent, engine, from_request, task, files, by, stage="separation", via=None):
    """Create the handoff request and open the window, directly or through the dashboard queue.
    Returns (folder, session_id, state) with state 'opened' or 'queued'."""
    folder, data, _self = prepare(agent, engine, from_request, task, files, by, stage)
    if via is None:
        via = "dashboard" if (dashboard_running() or sandboxed()) else "direct"
    if via == "direct":
        return folder, open_now(folder, data, stage), "opened"
    item = enqueue(folder, data, stage)
    receipt = wait_receipt(item)
    if receipt is None:
        return folder, "", "queued"
    if receipt.get("state") != "opened":
        raise ValueError(f"Request saved at {folder}, but the dashboard did not open the window: {receipt.get('message', 'unknown error')}")
    set_status(data, stage)
    return folder, receipt["session_id"], "opened"


# Dashboard side: the dashboard runs outside the sandbox and opens queued windows.

def write_heartbeat(now=None):
    queue = queue_folder()
    queue.mkdir(parents=True, exist_ok=True)
    temp = queue / f"{HEARTBEAT}.{uuid.uuid4().hex}.tmp"
    temp.write_text(json.dumps({"pid": os.getpid(), "time": now or time.time()}), encoding="utf-8")
    os.replace(temp, queue / HEARTBEAT)


def _receipt(item, value):
    receipt = item.with_name(item.name[:-len(".taken")] if item.name.endswith(".taken") else item.name)
    receipt = receipt.with_name(receipt.stem + ".result.json")
    temp = receipt.with_name(receipt.name + "." + uuid.uuid4().hex + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, receipt)
    return value


def process_one(item, now=None):
    """Open the window for one queue item. Returns the receipt written next to it."""
    taken = item.with_name(item.name + ".taken")
    try:
        os.replace(item, taken)
    except OSError:
        return None  # another worker took it
    try:
        entry = json.loads(taken.read_text(encoding="utf-8"))
        if (now or time.time()) - float(entry.get("queued", 0)) > QUEUE_MAX_AGE:
            raise ValueError("The handoff waited too long in the queue; ask the agent to hand off again.")
        folder = Path(entry["request_folder"]).resolve()
        requests = (app.TEAM / "Requests").resolve()
        if requests not in folder.parents or folder.parent.name == QUEUE_NAME or not (folder / "request.json").is_file():
            raise ValueError("The queued request folder is not a team request.")
        data = json.loads((folder / "request.json").read_text(encoding="utf-8"))
        agent, engine = data.get("agent"), data.get("engine")
        if agent not in specialists() or engine not in app.ENGINES or not data.get("parent_request"):
            raise ValueError("The queued request is not a valid agent handoff.")
        if (entry.get("agent"), entry.get("engine")) != (agent, engine):
            raise ValueError("The queue item does not match its request.json.")
        name = data.get("window_title") or app.load_roles()[agent]["name"]
        session_id, name, _delivery = app.open_window(engine, agent, folder, data.get("project_path", ""), name=name)
        result = dict(state="opened", session_id=session_id, window_title=name, request_folder=str(folder))
    except (OSError, ValueError, KeyError, TypeError) as error:
        result = dict(state="failed", message=str(error))
    finally:
        done = taken.with_name(taken.name[:-len(".taken")] + ".done")
        try:
            os.replace(taken, done)
        except OSError:
            pass
    return _receipt(taken, result)


def process_queue(now=None):
    """Open every waiting handoff. Returns the receipts written."""
    queue = queue_folder()
    if not queue.is_dir():
        return []
    results = []
    for item in sorted(queue.glob("*.json")):
        if item.name == HEARTBEAT or item.name.endswith(".result.json"):
            continue
        result = process_one(item, now)
        if result is not None:
            results.append(result)
    return results


def serve_queue(stop=None, interval=1.0):
    """Dashboard thread: keep the heartbeat fresh and open queued handoffs until stop is set."""
    while stop is None or not stop.is_set():
        try:
            write_heartbeat()
            process_queue()
        except OSError as error:
            print(f"Handoff queue: {error}", flush=True)
        time.sleep(interval)


def main(argv=None):
    parser = ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--agent", required=True)
    parser.add_argument("--engine", required=True)
    parser.add_argument("--from-request", required=True, help="the parent request folder")
    parser.add_argument("--task", required=True, help="the instruction for the agent")
    parser.add_argument("--files", nargs="*", default=[], help="input files or folders to pass on")
    parser.add_argument("--by", required=True, help="the Coordinator id (coordinator_01), or affinity_designer for its own handoff")
    parser.add_argument("--stage", default="separation", help="live-board stage (default separation)")
    parser.add_argument("--via", choices=("direct", "dashboard"), default=None,
                        help="open the window here (direct) or through the running dashboard; default chooses")
    args = parser.parse_args(argv)
    try:
        folder, session_id, state = handoff(args.agent, args.engine, args.from_request, args.task, args.files,
                                            args.by, args.stage, args.via)
    except (ValueError, OSError) as error:
        print(f"Not launched: {error}", file=sys.stderr)
        return 1
    title = json.loads((folder / "request.json").read_text(encoding="utf-8")).get("window_title", "")
    print(f"request_folder={folder}")
    print(f"session_id={session_id}")
    print(f"window_title={title}")
    print(f"state={state}")
    if state == "queued":
        print("The dashboard is not running, so the window has not opened yet. Open the dashboard (Open Dashboard.cmd): "
              "it opens queued handoffs from the last 30 minutes as soon as it starts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
