"""macOS Terminal runner. Continue follow-ups in the CLI, never inject keystrokes."""
from pathlib import Path
import json
import os
import subprocess
import sys
import time

import psutil
from agent_sessions import atomic_json, console_environment


def run(folder):
    folder = Path(folder).resolve()
    data = json.loads((folder / 'session.json').read_text(encoding='utf-8'))
    data.update(pid=os.getpid(), process_started=psutil.Process().create_time())
    atomic_json(folder / 'session.json', data)
    print(data['name'] + ' — ' + data['engine'], flush=True)
    print('後續指示請直接在此視窗輸入。 / Continue this conversation directly in this Terminal window.', flush=True)
    atomic_json(folder / 'status.json', {'state': 'waiting'})
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        items = sorted((folder / 'inbox').glob('*.json'))
        if items:
            item = items[0]
            message = json.loads(item.read_text(encoding='utf-8'))
            done = folder / 'delivered'
            done.mkdir(exist_ok=True)
            item.replace(done / item.name)
            atomic_json(folder / 'status.json', {'state': 'running'})
            env = console_environment()
            env['TERM'] = os.environ.get('TERM', 'xterm-256color')
            try:
                result = subprocess.call(message['command'], cwd=folder.parent.parent, env=env)
                atomic_json(folder / 'status.json', {'state': 'closed', 'exit_code': result})
            except OSError as error:
                atomic_json(folder / 'status.json', {'state': 'error', 'message': str(error)})
                raise
            return
        time.sleep(.1)
    atomic_json(folder / 'status.json', {'state': 'error', 'message': 'No initial request received. Open a new agent window.'})


if __name__ == '__main__':
    run(sys.argv[1])
