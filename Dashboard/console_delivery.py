"""Deliver one follow-up into its existing Codex console, with an honest receipt.

No foreground activation, global keyboard events, new agent, or session restart.
"""
from pathlib import Path
import json
import sys
import time
import os
import re
import subprocess
from datetime import datetime, timedelta

from agent_sessions import SessionManager, atomic_json


def resolve_thread(folder, data, sessions_root=None):
    """Bind only a top-level CLI rollout containing this console's launch request."""
    from uuid import UUID
    first = next(iter(sorted((folder / 'delivered').glob('*.json'))), None)
    if first is None:
        raise ValueError('The initial dashboard instruction has not been delivered yet.')
    initial = json.loads(first.read_text(encoding='utf-8'))['command'][-1]
    match = re.search(r'Requests[/\\]([^/\\\s]+)[/\\]request\.json', initial)
    if not match:
        raise ValueError('Cannot identify this console\'s initial request. Nothing sent.')
    marker = 'Requests/' + match.group(1) + '/request.json'
    sessions_root = Path(sessions_root or Path.home() / '.codex' / 'sessions')
    started = float(data['process_started'])
    day = datetime.fromtimestamp(started)
    candidates = []
    # Codex rollout directories may use local or UTC calendar dates.
    for date in (day - timedelta(days=1), day, day + timedelta(days=1)):
        for path in (sessions_root / date.strftime('%Y/%m/%d')).glob('*.jsonl'):
            with path.open(encoding='utf-8') as handle:
                meta = json.loads(handle.readline()).get('payload', {})
                if meta.get('source') != 'cli' or meta.get('thread_source', 'user') != 'user':
                    continue
                if os.path.normcase(meta.get('cwd', '')) != os.path.normcase(str(folder.parent.parent)):
                    continue
                stamp = datetime.fromisoformat(meta['timestamp'].replace('Z', '+00:00')).timestamp()
                if stamp < started - 5:
                    continue
                for _ in range(80):
                    line = handle.readline(2_000_000)
                    if not line:
                        break
                    event = json.loads(line)
                    payload = event.get('payload', {})
                    if event.get('type') == 'response_item' and payload.get('role') == 'user':
                        texts = ' '.join(item.get('text', '') for item in payload.get('content', []) if isinstance(item, dict))
                        if marker in texts.replace('\\', '/'):
                            candidates.append(str(UUID(meta['id'])))
                            break
    candidates = set(candidates)
    if len(candidates) != 1:
        raise ValueError('Cannot uniquely identify the selected Codex thread. Nothing sent; do not resend until checked.')
    return candidates.pop()


def queue_message(folder, data, message, run=subprocess.run, sessions_root=None):
    from agent_sessions import console_environment
    thread = resolve_thread(folder, data, sessions_root)
    result = run([message['command'][0], 'queue', '--thread', thread,
                  '--message', message['command'][-1]], cwd=folder.parent.parent,
                 env=console_environment(), capture_output=True, text=True,
                 encoding='utf-8', errors='replace', timeout=10,
                 creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if result.returncode:
        raise ValueError('Codex did not confirm queuing the message. Check the agent before resending. ' +
                         (result.stderr or result.stdout).strip()[-500:])
    return {'state': 'queued_in_agent', 'thread_id': thread,
            'message': 'Sent to the selected Codex thread. No Enter is needed; it will process the message in its queue.'}


def submission_key(screen):
    return 'tab' if 'tab to queue message' in screen.lower() else 'enter'


def composer(screen):
    """Codex's last compose prompt, excluding footer and suggestion placeholders."""
    lines = screen.splitlines()
    starts = [i for i, line in enumerate(lines) if line.lstrip().startswith('› ')]
    if not starts:
        raise ValueError('Cannot identify the Codex input prompt. Nothing typed; check its window.')
    parts = []
    for i, line in enumerate(lines[starts[-1]:]):
        if i and ('GPT-' in line or 'tab to queue' in line.lower() or '? for shortcuts' in line):
            break
        parts.append(line.lstrip()[2:] if i == 0 else line.strip())
    return ' '.join(' '.join(parts).split())


class Console:
    def __init__(self, pid):
        import ctypes
        from ctypes import wintypes as w
        import win32console
        self.ctypes, self.w, self.api = ctypes, w, ctypes.windll.kernel32
        class Coord(ctypes.Structure):
            _fields_ = [('X', w.SHORT), ('Y', w.SHORT)]
        class Rect(ctypes.Structure):
            _fields_ = [('Left', w.SHORT), ('Top', w.SHORT), ('Right', w.SHORT), ('Bottom', w.SHORT)]
        class Info(ctypes.Structure):
            _fields_ = [('size', Coord), ('cursor', Coord), ('attr', w.WORD), ('window', Rect), ('max', Coord)]
        self.Coord, self.Info = Coord, Info
        self.api.FreeConsole()
        if not self.api.AttachConsole(pid):
            raise ValueError('Cannot attach to this agent console. Nothing sent.')
        self.api.CreateFileW.restype = w.HANDLE
        self.output = self.api.CreateFileW('CONOUT$', 0x80000000, 3, None, 3, 0, None)
        self.input = self.api.CreateFileW('CONIN$', 0xC0000000, 3, None, 3, 0, None)
        self.api.SetStdHandle(-10, self.input)
        self.handle = win32console.GetStdHandle(win32console.STD_INPUT_HANDLE)

    def read(self):
        info = self.Info()
        if not self.api.GetConsoleScreenBufferInfo(self.output, self.ctypes.byref(info)):
            raise ValueError('Cannot read this agent console. Nothing sent.')
        width = info.size.X
        top = info.window.Top
        size = width * (info.window.Bottom - top + 1)
        buffer = self.ctypes.create_unicode_buffer(size + 1)
        count = self.w.DWORD()
        if not self.api.ReadConsoleOutputCharacterW(self.output, buffer, size, self.Coord(0, top), self.ctypes.byref(count)):
            raise ValueError('Cannot read the agent input state. Nothing sent.')
        return '\n'.join(buffer.value[i:i + width] for i in range(0, size, width))

    def key(self, name):
        import win32console
        vk, char, scan = (9, '\t', 15) if name == 'tab' else (13, '\r', 28)
        records = []
        for down in (True, False):
            r = win32console.PyINPUT_RECORDType(win32console.KEY_EVENT)
            r.KeyDown, r.RepeatCount, r.Char = down, 1, char
            r.VirtualKeyCode, r.VirtualScanCode = vk, scan
            records.append(r)
        self.handle.WriteConsoleInput(records)

    def type(self, text):
        import win32console
        units = text.encode('utf-16-le', errors='surrogatepass')
        records = []
        for offset in range(0, len(units), 2):
            for down in (True, False):
                r = win32console.PyINPUT_RECORDType(win32console.KEY_EVENT)
                r.KeyDown, r.RepeatCount = down, 1
                r.Char = chr(int.from_bytes(units[offset:offset + 2], 'little'))
                records.append(r)
        for start in range(0, len(records), 256):
            self.handle.WriteConsoleInput(records[start:start + 256])


def deliver(console, text, sleep=time.sleep):
    screen = console.read()
    draft = composer(screen)
    # Suggested placeholders are dimmed by Codex but represented as text in CONOUT.
    placeholders = ('Ask Codex to do anything',)
    if draft and not draft in placeholders:
        raise ValueError('Nothing sent: the agent window already has an unsent draft. Finish or clear it in that window first.')
    console.type(text)
    sleep(.8)  # Allow the terminal paste detector to finish before submitting.
    screen = console.read()
    typed = composer(screen)
    if not typed or typed in placeholders:
        raise ValueError('The message did not appear in the input box. Nothing submitted; check the agent window.')
    action = submission_key(screen)
    console.key(action)
    for _ in range(12):
        sleep(.15)
        current = composer(console.read())
        if not current or current in placeholders:
            return {'state': 'queued_in_agent' if action == 'tab' else 'submitted',
                    'message': ('Queued in the active Codex window; it will respond after its current turn.' if action == 'tab'
                                else 'Submitted in the selected Codex window. Await its response there.')}
    raise ValueError('Message remains in the agent input box; submission was not confirmed. Check that window before resending.')


def main(folder, message_id):
    folder = Path(folder).resolve()
    if Path(message_id).name != message_id or not message_id.endswith('.json'):
        raise ValueError('Invalid message identifier')
    receipt = folder / 'receipts' / message_id
    receipt.parent.mkdir(exist_ok=True)
    item = folder / 'pending' / message_id
    try:
        data = json.loads((folder / 'session.json').read_text(encoding='utf-8'))
        if not SessionManager._alive(data) or data.get('engine') != 'codex':
            raise ValueError('The selected Codex console is unavailable. Nothing sent.')
        message = json.loads(item.read_text(encoding='utf-8'))
        outcome = queue_message(folder, data, message)
        done = folder / 'delivered'
        done.mkdir(exist_ok=True)
        item.replace(done / item.name)
    except Exception as error:
        outcome = {'state': 'failed', 'message': str(error)}
    atomic_json(receipt, outcome)


if __name__ == '__main__':
    main(*sys.argv[1:])
