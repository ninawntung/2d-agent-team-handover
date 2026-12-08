import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import app as dashboard
import setup_check

REAL = {name: getattr(setup_check, name) for name in ('has_affinity_mcp', 'add_affinity_mcp', 'affinity_mcp_running')}

class LocalPathsTests(unittest.TestCase):
    def setUp(self):
        # Never run the real "claude mcp" commands or probe Affinity from tests.
        for name, value in (('has_affinity_mcp', True), ('add_affinity_mcp', True), ('affinity_mcp_running', True)):
            patcher = patch.object(setup_check, name, return_value=value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_paths_file_has_the_keys_and_no_shared_skills(self):
        data = json.loads(dashboard.LOCAL_PATHS.read_text(encoding='utf-8'))
        for key in dashboard.LOCAL_PATH_KEYS:
            self.assertIn(key, data)
        self.assertNotIn('shared_skills', data)
        self.assertNotIn('shared_skills', dashboard.LOCAL_PATH_KEYS)

    def test_default_folders_are_bundled_inside_the_team_folder(self):
        paths = dashboard.local_paths()
        self.assertEqual(Path(paths['logo_tool_root']), dashboard.TEAM / 'Logo Agent')
        self.assertEqual(Path(paths['affinity_skills']), dashboard.TEAM / 'Skills' / 'Affinity')
        self.assertEqual(dashboard.LOGO_TOOL_ROOT, dashboard.TEAM / 'Logo Agent')
        self.assertTrue((dashboard.LOGO_TOOL_ROOT / 'logo-layout-tool.html').is_file())
        self.assertTrue((dashboard.LOGO_TOOL_ROOT / 'runtime' / 'node.exe').is_file())
        self.assertTrue(setup_check.skill_folders(paths['affinity_skills']))

    def test_user_profile_is_expanded_and_empty_stays_empty(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / 'local-paths.json'
            file.write_text(json.dumps({'logo_tool_root': '%USERPROFILE%/Logo', 'affinity_skills': ''}), encoding='utf-8')
            with patch.object(dashboard, 'LOCAL_PATHS', file):
                paths = dashboard.local_paths()
                note = dashboard.local_paths_note()
        self.assertEqual(paths['logo_tool_root'], os.path.normpath(os.path.expandvars('%USERPROFILE%/Logo')))
        self.assertEqual(paths['affinity_skills'], '')
        self.assertIn('affinity_skills=(not set)', note)

    def test_launch_prompts_name_the_local_paths(self):
        with patch.object(dashboard.shutil, 'which', return_value='codex.exe'):
            prompt = dashboard.build_command('codex', 'logo_agent', dashboard.TEAM / 'Requests/test-paths')[-1]
        self.assertIn('from .codex/local-paths.json', prompt)
        self.assertIn('logo_tool_root=', prompt)
        self.assertNotIn('shared_skills', prompt)

    def test_package_has_no_cad_bridge_setting(self):
        bridge = 'omni' + 'bridge'  # the CAD/3D bridge was removed from the handover package and must not come back
        for path in (dashboard.CODEX_CONFIG, dashboard.LOCAL_PATHS, Path(setup_check.__file__), Path(dashboard.__file__)):
            self.assertNotIn(bridge, path.read_text(encoding='utf-8').lower(), path)

    def run_check(self, *args, listed=False, added=True, running=True, claude='claude.exe', codex='codex.exe'):
        output = io.StringIO()
        with patch.object(setup_check, 'find_claude', return_value=claude), \
                patch.object(setup_check, 'find_codex', return_value=codex), \
                patch.object(setup_check, 'has_affinity_mcp', side_effect=lambda exe: listed or self.added) as has, \
                patch.object(setup_check, 'add_affinity_mcp', side_effect=lambda exe: setattr(self, 'added', added) or added) as add, \
                patch.object(setup_check, 'affinity_mcp_running', return_value=running), redirect_stdout(output):
            self.added = False
            code = setup_check.main(['--no-log', *args])
        return code, output.getvalue(), add

    def test_already_connected_ends_with_all_done(self):
        code, text, add = self.run_check('--no-write', listed=True)
        add.assert_not_called()
        self.assertEqual(code, 0)
        self.assertIn('✅ 全部完成，可以雙擊 Open Dashboard.cmd 開始。', text)
        self.assertNotIn('❌', text)
        self.assertNotIn('⚠️', text)

    def test_default_run_connects_affinity_without_questions(self):
        with patch('builtins.input', side_effect=AssertionError('no questions by default')):
            code, text, add = self.run_check()
        add.assert_called_once_with('claude.exe')
        self.assertIn('正在連接 Claude 和 Affinity…', text)
        self.assertIn('全部完成', text)

    def test_no_write_never_connects(self):
        code, text, add = self.run_check('--no-write')
        add.assert_not_called()
        self.assertEqual(code, 1)
        self.assertIn('還有 1 件事要做：', text)
        self.assertIn('1. 未能連接 Claude 和 Affinity', text)

    def test_ask_mode_asks_before_connecting(self):
        with patch.object(setup_check.sys.stdin, 'isatty', return_value=True), \
                patch('builtins.input', return_value='n') as asked:
            code, text, add = self.run_check('--ask')
        asked.assert_called()
        add.assert_not_called()

    def test_affinity_closed_is_a_reminder_not_an_error(self):
        code, text, _ = self.run_check('--no-write', listed=True, running=False)
        self.assertEqual(code, 0)
        self.assertIn('全部完成', text)
        self.assertIn('提醒：做 Affinity 工作時，要先打開 Affinity 並開啟 MCP（見指南第 2A 節）。', text)
        self.assertNotIn('❌', text)

    def test_codex_only_is_ok_and_skips_the_claude_steps(self):
        """Round 9: Claude OR Codex. Without Claude, skills and the Affinity connection are skipped with a note."""
        with tempfile.TemporaryDirectory() as folder, patch.object(setup_check, 'CLAUDE_SKILLS', Path(folder) / 'skills'):
            code, text, add = self.run_check(claude=None, running=False)
            self.assertFalse((Path(folder) / 'skills').exists())
        add.assert_not_called()
        self.assertEqual(code, 0)
        self.assertIn('全部完成', text)
        self.assertNotIn('正在連接 Claude 和 Affinity', text)
        self.assertNotIn('正在安裝 Affinity 技能', text)
        self.assertIn('這部電腦只有 Codex。Affinity 程式內的組合、修改和儲存要用 Claude 帳戶', text)
        self.assertNotIn('要先打開 Affinity', text)

    def test_claude_only_is_ok_with_a_note(self):
        code, text, add = self.run_check('--no-write', listed=True, codex=None)
        self.assertEqual(code, 0)
        self.assertIn('全部完成', text)
        self.assertIn('這部電腦只有 Claude', text)
        self.assertNotIn('件事要做', text)

    def test_neither_engine_is_the_only_engine_todo(self):
        code, text, add = self.run_check('--no-write', claude=None, codex=None)
        self.assertEqual(code, 1)
        self.assertIn('還有 1 件事要做：', text)
        self.assertIn('1. 請安裝 Claude Code 或 Codex CLI（最少一個），並用你的帳戶登入一次（見指南第 2 步）', text)
        self.assertIn('做好後跟 Claude 或 Codex 說「請幫我檢查設定」。', text)

    def test_setup_is_cross_platform(self):
        self.assertEqual(setup_check.CLAUDE_SKILLS, Path.home() / '.claude' / 'skills')
        with patch.object(setup_check, 'WINDOWS', False):
            code, text, _ = self.run_check('--no-write', listed=True)
        self.assertEqual(code, 0)
        self.assertNotIn('Open Dashboard.cmd 開始', text)
        self.assertIn('Open Dashboard.command', text)
        requirements = (dashboard.TEAM / 'Dashboard' / 'requirements.txt').read_text(encoding='utf-8')
        self.assertIn('pywin32>=306; sys_platform == "win32"', requirements)

    def test_details_go_to_the_log_not_the_screen(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(setup_check, 'LOG_DIR', Path(folder)):
            output = io.StringIO()
            with patch.object(setup_check, 'find_claude', return_value='claude.exe'), \
                    patch.object(setup_check, 'find_codex', return_value='codex.exe'), \
                    patch.object(setup_check, 'has_affinity_mcp', return_value=True), \
                    patch.object(setup_check, 'affinity_mcp_running', return_value=True), redirect_stdout(output):
                setup_check.main(['--no-write'])
            logs = list(Path(folder).glob('setup-check-*.txt'))
            self.assertEqual(len(logs), 1)
            log = logs[0].read_text(encoding='utf-8')
        screen = output.getvalue()
        self.assertIn('Python 3.', log)
        self.assertIn('Codex CLI:', log)
        self.assertNotIn('Python 3.', screen)
        self.assertNotIn(str(setup_check.TEAM), screen.replace('（詳細記錄', ''))
        self.assertIn('（詳細記錄：', screen)
        self.assertLessEqual(len(screen.strip().splitlines()), 10)

    def test_add_command_is_exact_and_runs_through_a_stub(self):
        with patch.object(setup_check.subprocess, 'run') as run:
            run.return_value.returncode = 0
            run.return_value.stdout, run.return_value.stderr = '', ''
            self.assertTrue(REAL['add_affinity_mcp']('claude.exe'))
        self.assertEqual(run.call_args.args[0], ['claude.exe', 'mcp', 'add', '--transport', 'sse', '--scope', 'user',
                                                 'affinity', 'http://localhost:6767/sse'])

    def test_mcp_list_parsing(self):
        with patch.object(setup_check, 'run_claude', return_value=(0, 'affinity: http://localhost:6767/sse (SSE) - ✓ Connected')):
            self.assertTrue(REAL['has_affinity_mcp']('claude.exe'))
        with patch.object(setup_check, 'run_claude', return_value=(0, 'No MCP servers configured.')):
            self.assertFalse(REAL['has_affinity_mcp']('claude.exe'))
        with patch.object(setup_check, 'run_claude', return_value=(None, '')):
            self.assertFalse(REAL['has_affinity_mcp']('claude.exe'))

    def test_affinity_probe_needs_an_event_stream(self):
        self.assertFalse(REAL['affinity_mcp_running']('http://127.0.0.1:9/sse'))

    def test_missing_affinity_skills_folder_is_one_plain_todo(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / 'local-paths.json'
            file.write_text(json.dumps({'affinity_skills': ''}), encoding='utf-8')
            output = io.StringIO()
            with patch.object(setup_check, 'LOCAL_PATHS', file), patch.object(setup_check, 'find_codex', return_value='codex.exe'), \
                    redirect_stdout(output):
                code = setup_check.main(['--no-write', '--no-log'])
        self.assertEqual(code, 1)
        self.assertIn('團隊資料夾不完整：請把整個資料夾重新複製一次（見指南第 1 步）', output.getvalue())

    def test_setup_check_installs_skills_into_claude_folder_and_is_safe_to_rerun(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'skills'
            for _ in range(2):
                output = io.StringIO()
                with patch.object(setup_check, 'CLAUDE_SKILLS', target), redirect_stdout(output):
                    setup_check.main(['--no-log'])
            bundled = setup_check.skill_folders(dashboard.TEAM / 'Skills' / 'Affinity')
            for skill in bundled:
                self.assertTrue((target / skill.name / 'SKILL.md').is_file())
                self.assertTrue(setup_check.same_tree(skill, target / skill.name))
        self.assertNotIn('Affinity 技能未能安裝', output.getvalue())
        self.assertNotIn('正在安裝 Affinity 技能', output.getvalue())   # second run: nothing left to install


class LauncherFileTests(unittest.TestCase):
    """cmd.exe reads .cmd files in the console code page: Chinese text there breaks lines into commands."""
    TEAM = Path(__file__).resolve().parent.parent

    def test_cmd_files_are_ascii_and_check_python_by_running_it(self):
        for name in ('Tools/Setup Check.cmd', 'Open Dashboard.cmd'):
            data = (self.TEAM / name).read_bytes()
            self.assertTrue(all(byte < 128 for byte in data), name)
            text = data.decode('ascii')
            self.assertIn('python -c', text, name)          # the Store alias stub passes "where python"
            self.assertIn(r'messages\python-missing.txt', text, name)
            self.assertNotIn('chcp', text, name)

    def test_setup_check_is_a_maintainer_backup_in_tools(self):
        self.assertFalse((self.TEAM / 'Setup Check.cmd').exists())
        text = (self.TEAM / 'Tools' / 'Setup Check.cmd').read_text(encoding='ascii')
        self.assertIn('cd /d "%~dp0.."', text)
        self.assertIn(r'python "Dashboard\setup_check.py"', text)


class ClaudeSetupTests(unittest.TestCase):
    """Round 8/9: colleagues type 「請幫我完成第一次設定」 in Claude Code or Codex instead of running a .cmd."""
    TEAM = Path(__file__).resolve().parent.parent

    def test_claude_md_and_agents_md_point_the_sentence_at_the_setup_file(self):
        for name in ('CLAUDE.md', 'AGENTS.md'):
            text = (self.TEAM / name).read_text(encoding='utf-8')
            for phrase in ('請幫我完成第一次設定', '請幫我檢查設定', 'SETUP.md'):
                self.assertIn(phrase, text, name)
        self.assertFalse((self.TEAM / 'SETUP-FOR-CLAUDE.md').exists())
        for path in self.TEAM.rglob('*'):
            if path.is_file() and path.suffix in ('.md', '.txt', '.html', '.py', '.cmd', '.json', '.toml') \
                    and path.name != 'HANDOVER-MANIFEST.json' and '__pycache__' not in path.parts and path.name != 'test_local_paths.py':
                self.assertNotIn('SETUP-FOR-CLAUDE', path.read_text(encoding='utf-8', errors='replace'), path)

    def test_setup_file_covers_every_step(self):
        text = (self.TEAM / 'SETUP.md').read_text(encoding='utf-8')
        for phrase in ('# 第一次設定', 'Handover Package', 'claude mcp add --transport sse --scope user affinity http://localhost:6767/sse',
                       'Skills/Affinity/', '~/.claude/skills/', 'Installers/wheels', 'python3', 'macOS', 'codex --version',
                       'Dashboard/setup_check.py', 'Never read, move or change client data', '還有 1 件事要做',
                       'at least one', 'only if Claude Code is installed', 'sandbox', 'Codex cannot use'):
            self.assertIn(phrase, text)

    def test_guide_main_flow_has_no_setup_check(self):
        html = (self.TEAM / '交接 SOP.html').read_text(encoding='utf-8')
        self.assertEqual(html.count('Setup Check'), 1)
        self.assertLess(html.index('refzone'), html.index('Setup Check'))
        self.assertIn('請幫我完成第一次設定', html)
        # Version label: hero meta and footer carry the same round number (any round).
        import re
        rounds = re.findall(r'第 (\d+) 輪更新', html)
        self.assertEqual(len(rounds), 2)
        self.assertEqual(len(set(rounds)), 1)
        self.assertIn('最少一個', html)
        self.assertNotIn('第 6 輪更新', html)

    def test_python_missing_message_is_utf8_and_names_the_installer(self):
        text = (self.TEAM / 'Dashboard' / 'messages' / 'python-missing.txt').read_text(encoding='utf-8-sig')
        self.assertIn('python-3.11.9-amd64.exe', text)
        self.assertIn('Add python.exe to PATH', text)
        self.assertIn('找不到 Python', text)
        self.assertTrue((self.TEAM / 'Installers').is_dir())


if __name__ == '__main__':
    unittest.main()
