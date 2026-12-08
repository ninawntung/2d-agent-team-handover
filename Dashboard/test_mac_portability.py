"""Portable branch tests; native macOS/Finder smoke testing is still required."""
import json
from pathlib import Path
import shlex
import tempfile
import unittest
from unittest.mock import patch, Mock

import app
import mac_console
from agent_sessions import SessionManager, atomic_json


class MacPortabilityTests(unittest.TestCase):
    def test_mac_cli_discovery_uses_unix_name(self):
        with patch('app.sys.platform', 'darwin'), patch('app.shutil.which', side_effect=lambda name: '/opt/homebrew/bin/codex' if name == 'codex' else None):
            self.assertTrue(app.installed_engines()['codex'])
            command = app.launch('codex', 'agent_upgrade', 'hello')
            self.assertEqual(command[0], '/opt/homebrew/bin/codex')

    def test_mac_path_validation_rejects_relative_and_windows_paths(self):
        with patch('app.sys.platform', 'darwin'):
            for value in ('relative', 'C:\\Clients', '/Users/name\x00'):
                with self.assertRaises(ValueError):
                    app.folder_path(value, 'Project')
            self.assertTrue(app.folder_path('/Users/name/Client A', 'Project'))

    def test_mac_terminal_handshake_and_shell_quoting(self):
        with tempfile.TemporaryDirectory(prefix="team space '") as root:
            manager = SessionManager(root)
            def terminal(command, **kwargs):
                self.assertEqual(command[:3], ['open', '-a', 'Terminal'])
                script = Path(command[-1])
                lines = script.read_text(encoding='utf-8').splitlines()
                args = shlex.split(lines[-1].removeprefix('exec '))
                self.assertEqual(Path(args[-1]), script.parent)
                data = json.loads((script.parent / 'session.json').read_text())
                data.update(pid=123, process_started=1)
                atomic_json(script.parent / 'session.json', data)
            with patch('agent_sessions.sys.platform', 'darwin'), patch('agent_sessions.subprocess.run', side_effect=terminal), patch.object(SessionManager, '_alive', return_value=True):
                data = manager.create('codex', 'agent_upgrade', 'Upgrade')
                self.assertEqual(data['pid'], 123)
                result = manager.send(data['id'], 'codex', 'agent_upgrade', ['codex', 'first'], '')
                self.assertEqual(result['state'], 'queued')
                with self.assertRaisesRegex(ValueError, 'Terminal'):
                    manager.send(data['id'], 'codex', 'agent_upgrade', ['codex', 'second'], '')

    def test_mac_runner_executes_saved_argv_without_shell(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / '.agent-sessions' / ('a' * 32)
            (folder / 'inbox').mkdir(parents=True)
            atomic_json(folder / 'session.json', {'name':'Upgrade','engine':'codex'})
            argv = ['codex', 'literal $(not-a-command) 中文']
            atomic_json(folder / 'inbox' / 'first.json', {'command':argv})
            with patch('mac_console.subprocess.call', return_value=0) as call, patch('builtins.print'):
                mac_console.run(folder)
            self.assertEqual(call.call_args.args[0], argv)
            self.assertNotIn('shell', call.call_args.kwargs)
            self.assertEqual(json.loads((folder / 'status.json').read_text())['state'], 'closed')

    def test_mac_dashboard_discloses_terminal_followups(self):
        with patch('app.sys.platform', 'darwin'):
            response = app.app.test_client().get('/', base_url=app.URL)
            self.assertEqual(response.status_code, 200)
            self.assertIn(b'Native Mac smoke test pending', response.data)


if __name__ == '__main__':
    unittest.main()
