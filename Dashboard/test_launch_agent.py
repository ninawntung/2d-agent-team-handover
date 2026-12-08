"""Claude handoff for Affinity MCP steps: launch_agent.py (window launch stubbed), coordinator prompt and engine default."""
import io
import json
from datetime import datetime
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import agent_log
import app as dashboard
import launch_agent

TEMPLATE = Path(dashboard.__file__).with_name('templates') / 'index.html'


class LaunchAgentBase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.team = Path(self.temp.name)
        self.parent = self.team / 'Requests' / '20261207-100000-parent01'
        self.parent.mkdir(parents=True)
        self.project = self.team / 'Client'
        self.project.mkdir()
        (self.parent / 'request.json').write_text(json.dumps({
            'agent': 'coordinator', 'engine': 'codex', 'request': 'Banner', 'files': [],
            'project_path': str(self.project), 'save_in': str(self.project / 'Out'), 'workflow': 'image_separation',
            'coordinator_id': 'coordinator_01'}), encoding='utf-8')
        self.package = self.parent / 'layered'
        self.package.mkdir()
        self.location = self.parent / 'location.json'
        self.location.write_text('{}', encoding='utf-8')
        for target, name, value in ((dashboard, 'TEAM', self.team), (agent_log, 'TEAM', self.team),
                                    (dashboard, 'find_claude', lambda: 'claude.exe')):
            patcher = patch.object(target, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.sessions = patch.object(dashboard, 'sessions').start()
        self.addCleanup(patch.stopall)
        self.sessions.create.return_value = {'id': 'b' * 32}
        self.sessions.send.return_value = {'state': 'queued', 'message': 'queued'}
        # Unit tests open windows directly unless a test chooses the dashboard queue.
        patch.object(launch_agent, 'sandboxed', return_value=False).start()

    def run_main(self, *extra, agent='affinity_designer', engine='claude', by='coordinator_01'):
        out, err = io.StringIO(), io.StringIO()
        args = ['--agent', agent, '--engine', engine, '--from-request', str(self.parent),
                '--task', 'Assemble the layer package into a layered .af and save it', '--files',
                str(self.package), str(self.location), '--by', by, *extra]
        with redirect_stdout(out), redirect_stderr(err):
            code = launch_agent.main(args)
        return code, out.getvalue(), err.getvalue()

class LaunchAgentTests(LaunchAgentBase):
    def test_handoff_creates_request_opens_claude_window_and_sets_status(self):
        code, out, err = self.run_main()
        self.assertEqual(code, 0, err)
        lines = dict(line.split('=', 1) for line in out.strip().splitlines())
        self.assertEqual(lines['session_id'], 'b' * 32)
        folder = Path(lines['request_folder'])
        self.assertEqual(folder.parent, self.team / 'Requests')
        saved = json.loads((folder / 'request.json').read_text(encoding='utf-8'))
        self.assertEqual(saved['agent'], 'affinity_designer')
        self.assertEqual(saved['engine'], 'claude')
        self.assertEqual(saved['project_path'], str(self.project))
        self.assertEqual(saved['save_in'], str(self.project / 'Out'))
        self.assertEqual(saved['workflow'], 'image_separation')
        self.assertEqual(Path(saved['parent_request']), self.parent.resolve())
        self.assertEqual([Path(p) for p in saved['files']], [self.package.resolve(), self.location.resolve()])
        self.assertEqual(saved['role_policy']['name'], 'Affinity Designer')
        # The existing dashboard launch code opens a new Claude window for the role.
        self.sessions.create.assert_called_once_with('claude', 'affinity_designer', 'Affinity Designer')
        self.assertEqual(lines['state'], 'opened')
        send = self.sessions.send.call_args.args
        self.assertEqual(send[:3], ('b' * 32, 'claude', 'affinity_designer'))
        self.assertTrue(send[3][0].endswith('claude.exe'))
        self.assertIn('Affinity Designer (affinity_designer)', send[3][-1])
        self.assertIn(folder.relative_to(self.team).as_posix() + '/request.json', send[3][-1])
        self.assertEqual(send[4], str(self.project))
        status = json.loads((self.team / 'Live' / 'affinity_designer--coordinator_01.json').read_text(encoding='utf-8'))
        self.assertEqual((status['state'], status['by'], status['workflow'], status['project']),
                         ('working', 'coordinator_01', 'image_separation', str(self.project)))
        self.assertLessEqual(len(status['task'].split()), agent_log.MAX_TASK_WORDS)

    def test_refuses_unknown_agent_engine_and_bad_coordinator(self):
        for kwargs in ({'agent': 'painter'}, {'agent': 'coordinator'}, {'engine': 'gemini'}, {'by': 'nobody'}):
            with self.subTest(**kwargs):
                code, out, err = self.run_main(**kwargs)
                self.assertEqual(code, 1)
                self.assertIn('Not launched', err)
        self.sessions.create.assert_not_called()
        self.assertEqual(list((self.team / 'Requests').iterdir()), [self.parent])

    def test_refuses_when_claude_is_missing(self):
        with patch.object(dashboard, 'find_claude', return_value=None):
            code, out, err = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn('Claude Code (claude) was not found', err)
        self.sessions.create.assert_not_called()
        self.assertEqual(list((self.team / 'Requests').iterdir()), [self.parent])

    def test_refuses_missing_inputs_and_outside_parent(self):
        code, _, err = self.run_main()
        self.assertEqual(code, 0, err)
        self.sessions.reset_mock()
        with patch.object(launch_agent, 'parent_folder', side_effect=ValueError('outside')):
            code, _, err = self.run_main()
        self.assertEqual(code, 1)
        self.location.unlink()
        code, _, err = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn('Input not found', err)
        with self.assertRaises(ValueError):
            launch_agent.parent_folder(str(self.project))
        self.sessions.create.assert_not_called()

    def test_window_failure_reports_saved_request(self):
        self.sessions.send.side_effect = ValueError('console closed')
        code, _, err = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn('Request saved at', err)
        self.assertIn('console closed', err)


class CoordinatorAffinityPromptTests(unittest.TestCase):
    def prompt(self, engine):
        with patch.object(dashboard.shutil, 'which', return_value='codex.exe'), \
                patch.object(dashboard, 'find_claude', return_value='claude.exe'):
            return dashboard.build_command(engine, 'coordinator', dashboard.TEAM / 'Requests/test-handoff', '02',
                                           'image_separation')[-1]

    def test_codex_coordinator_hands_affinity_steps_to_claude(self):
        prompt = self.prompt('codex')
        for text in ('do not run Affinity Designer as a Codex subagent',
                     'python Dashboard/launch_agent.py --agent affinity_designer --engine claude '
                     '--from-request Requests/test-handoff', '--by coordinator_02', 'location.json',
                     'http://localhost:6767/sse', '--state waiting', 'a Claude window has opened for the Affinity step'):
            self.assertIn(text, prompt)

    def test_claude_coordinator_may_run_affinity_designer_directly(self):
        prompt = self.prompt('claude')
        self.assertIn('you may run Affinity Designer directly', prompt)
        self.assertNotIn('launch_agent.py', prompt)

    def test_open_window_reuses_launch_code(self):
        with patch.object(dashboard, 'sessions') as sessions, \
                patch.object(dashboard, 'build_command', return_value=['claude.exe', 'go']) as build:
            sessions.create.return_value = {'id': 'c' * 32}
            result = dashboard.open_window('claude', 'affinity_designer', dashboard.TEAM / 'Requests/x', '')
        build.assert_called_once_with('claude', 'affinity_designer', dashboard.TEAM / 'Requests/x')
        self.assertEqual(result[:2], ('c' * 32, 'Affinity Designer'))
        with patch.object(dashboard, 'sessions') as sessions, \
                patch.object(dashboard, 'build_command', return_value=['claude.exe', 'go']):
            dashboard.open_window('claude', 'affinity_designer', dashboard.TEAM / 'Requests/x', '', session_id='d' * 32)
            sessions.create.assert_not_called()

    def test_affinity_rules_name_the_handoff(self):
        team = dashboard.TEAM
        agents = (team / 'AGENTS.md').read_text(encoding='utf-8')
        claude = (team / 'CLAUDE.md').read_text(encoding='utf-8')
        profile = (team / '.codex/agents/affinity_designer.toml').read_text(encoding='utf-8')
        for text in ('Affinity steps run on the Claude CLI', 'python Dashboard/launch_agent.py --agent affinity_designer',
                     'parent_request', 'may run Affinity Designer directly', 'never claims a native save'):
            self.assertIn(text, agents)
        self.assertIn('launch_agent.py', claude)
        self.assertIn('Never claim a native save from Codex', profile)


class EngineDefaultTests(unittest.TestCase):
    def test_affinity_designer_defaults_to_claude_with_hint(self):
        html = TEMPLATE.read_text(encoding='utf-8')
        self.assertIn("const CLAUDE_FIRST=new Set(['affinity_designer']);", html)
        self.assertIn("function defaultEngine(){if(CLAUDE_FIRST.has(profiles[active][0])&&hasEngine('claude'))el('engine').value='claude';if((CODEX_FIRST.has(profiles[active][0])||imageSepCodex())&&hasEngine('codex'))el('engine').value='codex';installedDefault()}", html)
        self.assertIn('active=i;defaultEngine();render()', html)
        self.assertIn('id="engine-note"', html)
        self.assertIn('Affinity Designer works only on Claude (needs Affinity MCP)', html)
        # The selector stays a normal choice the user can change.
        self.assertIn('<option value="codex">Codex (ChatGPT)</option>', html)
        self.assertNotIn("el('engine').disabled=true", html)
        self.assertIn("affinityEngine:'Affinity 設計師只用 Claude（需要 Affinity MCP）'", html)
        self.assertIn("t('affinityEngine')", html)


    def test_image_separation_defaults_to_codex(self):
        """Round 10b: Team Coordinator + image separation runs on Codex unless the user changes it or Codex is missing."""
        html = TEMPLATE.read_text(encoding='utf-8')
        self.assertIn("const imageSepCodex=()=>profiles[active][0]==='coordinator'&&drafts[active].workflow==='image_separation'&&hasEngine('codex');", html)
        self.assertIn("drafts[active].workflow=box.checked?box.value:'';if(imageSepCodex())el('engine').value='codex';showEngine()", html)
        self.assertIn("imageSepEngine:'圖像分層預設用 Codex；Affinity 程式內的步驟會自動交給 Claude。'", html)
        # The choice is not stored as the user's engine preference and is not locked.
        self.assertNotIn("imageSepCodex())el('engine').value='codex';try{localStorage", html)
        self.assertNotIn("el('engine').disabled=true", html)


class SingleEngineTests(unittest.TestCase):
    """Round 9: a PC may have only Claude or only Codex."""
    def test_page_knows_the_installed_engines_and_never_defaults_to_a_missing_one(self):
        html = TEMPLATE.read_text(encoding='utf-8')
        self.assertIn('const ENGINES={{ engines|tojson }};', html)
        self.assertIn("function installedDefault(){const e=el('engine').value;if(!hasEngine(e)){", html)
        self.assertIn("catch{}\ninstalledDefault();", html)
        self.assertIn("affinityNoClaude:'這部電腦沒有 Claude Code：分層設計師照樣可以用 Codex 分層；Affinity 程式內的組合、修改和儲存要用 Claude 帳戶，或你自己在 Affinity 手動做。'", html)
        self.assertIn("engineMissing:e=>'這部電腦沒有安裝 '+e+'，請揀另一個。'", html)

    def test_home_page_reports_installed_engines(self):
        with patch.object(dashboard, 'find_claude', return_value=None), patch.object(dashboard.shutil, 'which', return_value='codex.exe'):
            self.assertEqual(dashboard.installed_engines(), {'claude': False, 'codex': True})
            page = dashboard.app.test_client().get('/', base_url=dashboard.URL).get_data(as_text=True)
        self.assertIn('const ENGINES={"claude": false, "codex": true};', page)
        with patch.object(dashboard, 'find_claude', return_value='claude.exe'), patch.object(dashboard.shutil, 'which', return_value=None):
            self.assertEqual(dashboard.installed_engines(), {'claude': True, 'codex': False})

    def test_codex_prompts_say_what_to_do_without_claude(self):
        with patch.object(dashboard.shutil, 'which', return_value='codex.exe'), patch.object(dashboard, 'find_claude', return_value='claude.exe'):
            note = dashboard.affinity_handoff_note('codex', 'Requests/x', 'coordinator_01')
        self.assertIn('Claude Code was not found, do not retry', note)
        self.assertIn('done by hand in Affinity', note)
        self.assertNotIn('do not retry', dashboard.affinity_handoff_note('claude', 'Requests/x', 'coordinator_01'))


class SelfHandoffAndQueueTests(LaunchAgentBase):
    """Affinity Designer selected directly on Codex hands itself to Claude; the sandbox uses the dashboard queue."""
    def setUp(self):
        super().setUp()
        self.attachment = self.team / 'Requests' / 'own' / 'inputs' / '1' / 'brief.png'
        self.own = self.attachment.parents[2]
        self.attachment.parent.mkdir(parents=True)
        self.attachment.write_bytes(b'png')
        (self.own / 'request.json').write_text(json.dumps({
            'agent': 'affinity_designer', 'engine': 'codex', 'request': 'can you see my affinity design?',
            'files': [str(self.attachment)], 'project_path': str(self.project), 'save_in': ''}), encoding='utf-8')

    def self_handoff(self, *extra, by='affinity_designer', engine='claude', source=None):
        out, err = io.StringIO(), io.StringIO()
        args = ['--agent', 'affinity_designer', '--engine', engine, '--from-request', str(source or self.own),
                '--task', 'List the open Affinity documents', '--by', by, *extra]
        with redirect_stdout(out), redirect_stderr(err):
            code = launch_agent.main(args)
        return code, out.getvalue(), err.getvalue()

    def test_self_handoff_carries_original_request_files_and_project(self):
        code, out, err = self.self_handoff()
        self.assertEqual(code, 0, err)
        lines = dict(line.split('=', 1) for line in out.strip().splitlines() if '=' in line)
        self.assertEqual((lines['state'], lines['window_title']), ('opened', 'Affinity Designer - Claude'))
        saved = json.loads((Path(lines['request_folder']) / 'request.json').read_text(encoding='utf-8'))
        self.assertEqual(saved['request'], 'List the open Affinity documents')
        self.assertEqual(saved['original_request'], 'can you see my affinity design?')
        self.assertEqual(saved['files'], [str(self.attachment.resolve())])
        self.assertEqual((saved['project_path'], saved['save_in'], saved['handed_off_by'], saved['handed_off_from_engine']),
                         (str(self.project), '', 'affinity_designer', 'codex'))
        self.assertEqual(Path(saved['parent_request']), self.own.resolve())
        self.sessions.create.assert_called_once_with('claude', 'affinity_designer', 'Affinity Designer - Claude')
        status = json.loads((self.team / 'Live' / 'affinity_designer.json').read_text(encoding='utf-8'))
        self.assertEqual((status['state'], status['by']), ('working', ''))

    def test_self_handoff_refusals(self):
        for kwargs in ({'engine': 'codex'}, {'source': self.parent}, {'by': 'layer_designer'}):
            with self.subTest(**{k: str(v) for k, v in kwargs.items()}):
                code, _, err = self.self_handoff(**kwargs)
                self.assertEqual(code, 1)
                self.assertIn('Not launched', err)
        self.sessions.create.assert_not_called()

    def test_sandboxed_handoff_goes_through_dashboard_queue(self):
        original = launch_agent.wait_receipt

        def dashboard_turn(item, timeout=None):
            self.assertTrue(item.is_file())
            receipts = launch_agent.process_queue()   # what the dashboard thread does
            self.assertEqual(receipts[0]['state'], 'opened')
            return original(item, timeout=1)

        with patch.object(launch_agent, 'sandboxed', return_value=True), \
                patch.object(launch_agent, 'wait_receipt', side_effect=dashboard_turn), \
                patch.object(launch_agent.app, 'open_window', wraps=dashboard.open_window) as opened:
            code, out, err = self.self_handoff()
        self.assertEqual(code, 0, err)
        self.assertIn('state=opened', out)
        self.assertEqual(opened.call_args.kwargs['name'], 'Affinity Designer - Claude')
        queue = self.team / 'Requests' / launch_agent.QUEUE_NAME
        self.assertEqual([p.name.split('.', 1)[1] for p in sorted(queue.iterdir())], ['json.done', 'result.json'])
        self.assertTrue((self.team / 'Live' / 'affinity_designer.json').is_file())

    def test_queued_without_dashboard_reports_queued(self):
        with patch.object(launch_agent, 'sandboxed', return_value=True), \
                patch.object(launch_agent, 'RECEIPT_WAIT', 0):
            code, out, err = self.self_handoff()
        self.assertEqual(code, 0, err)
        self.assertIn('state=queued', out)
        self.assertIn('Open Dashboard.cmd', out)
        self.sessions.create.assert_not_called()
        self.assertFalse((self.team / 'Live' / 'affinity_designer.json').exists())

    def test_queue_rejects_stale_foreign_and_mismatched_items(self):
        queue = self.team / 'Requests' / launch_agent.QUEUE_NAME
        queue.mkdir(parents=True)
        now = 1_000_000.0
        cases = {'stale': dict(request_folder=str(self.own), agent='affinity_designer', engine='claude', queued=now - 3600),
                 'foreign': dict(request_folder=str(self.project), agent='affinity_designer', engine='claude', queued=now),
                 'noparent': dict(request_folder=str(self.own), agent='affinity_designer', engine='codex', queued=now)}
        for name, entry in cases.items():
            (queue / f'{name}.json').write_text(json.dumps(entry), encoding='utf-8')
        results = launch_agent.process_queue(now=now)
        self.assertEqual([r['state'] for r in results], ['failed'] * 3)
        self.sessions.create.assert_not_called()

    def test_heartbeat_marks_dashboard_running(self):
        self.assertFalse(launch_agent.dashboard_running())
        launch_agent.write_heartbeat(now=500.0)
        self.assertTrue(launch_agent.dashboard_running(now=505.0))
        self.assertFalse(launch_agent.dashboard_running(now=600.0))


class EngineHandoffPromptTests(unittest.TestCase):
    def test_codex_affinity_designer_opens_its_own_claude_window(self):
        with patch.object(dashboard.shutil, 'which', return_value='codex.exe'):
            prompt = dashboard.build_command('codex', 'affinity_designer', dashboard.TEAM / 'Requests/test-self')[-1]
        for text in ('python Dashboard/launch_agent.py --agent affinity_designer --engine claude --from-request Requests/test-self',
                     '--by affinity_designer', 'Do not ask', 'to resend the request', "titled 'Affinity Designer - Claude'",
                     'please continue in that Claude window', 'state=queued', 'Never claim a native save from Codex'):
            self.assertIn(text, prompt)
        with patch.object(dashboard.shutil, 'which', return_value='codex.exe'):
            other = dashboard.build_command('codex', 'layer_designer', dashboard.TEAM / 'Requests/test-self')[-1]
        self.assertNotIn('launch_agent.py', other)

    def test_handoff_window_starts_working(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(dashboard, 'TEAM', Path(temp)), \
                patch.object(dashboard, 'find_claude', return_value='claude.exe'):
            folder = Path(temp) / 'Requests' / 'child'
            folder.mkdir(parents=True)
            (folder / 'request.json').write_text(json.dumps({'parent_request': 'P', 'handed_off_by': 'affinity_designer'}), encoding='utf-8')
            prompt = dashboard.build_command('claude', 'affinity_designer', folder)[-1]
            plain = Path(temp) / 'Requests' / 'plain'
            plain.mkdir()
            ordinary = dashboard.build_command('claude', 'affinity_designer', plain)[-1]
        for text in ('opened by a handoff (affinity_designer)', 'Start now without waiting', 'original_request',
                     'continue the task with the Affinity MCP', 'any questions here in this window'):
            self.assertIn(text, prompt)
        self.assertNotIn('opened by a handoff', ordinary)

    def test_rules_name_the_self_handoff(self):
        team = dashboard.TEAM
        for path in ('AGENTS.md', '.codex/agents/affinity_designer.toml'):
            text = (team / path).read_text(encoding='utf-8')
            with self.subTest(path=path):
                self.assertIn('--by affinity_designer', text)
                self.assertIn('Affinity Designer - Claude', text)
        self.assertIn('self-handoff', (team / '.codex/role-policy.json').read_text(encoding='utf-8'))


class HandoverCopyGuardTests(unittest.TestCase):
    def test_dashboard_refuses_to_start_in_the_handover_folder(self):
        message = dashboard.handover_copy_message(Path('C:/Users/x/Desktop/2D Agent Team/Handover Package'))
        for text in ('這是交接用的副本', '改名為「2D Agent Team」', 'This is the handover copy', 'rename it "2D Agent Team" first'):
            self.assertIn(text, message)
        self.assertEqual(dashboard.handover_copy_message(Path('C:/Users/x/Desktop/2D Agent Team')), '')
        source = Path(dashboard.__file__).read_text(encoding='utf-8')
        main = source[source.index('if __name__ == "__main__":'):]
        self.assertLess(main.index('handover_copy_message()'), main.index('make_server'))
        self.assertIn('raise SystemExit(1)', main[:main.index('urlopen')])
        import setup_check
        self.assertIn('請幫我完成第一次設定', setup_check.handover_copy_guard(Path('C:/x/Handover Package')))
        self.assertEqual(setup_check.handover_copy_guard(Path('C:/x/2D Agent Team')), '')


class LayerDesignerSplitTests(unittest.TestCase):
    """Round 11: Layer Designer separates (Codex by default); Affinity Designer works only inside Affinity, on Claude."""
    def test_roles_profiles_and_config(self):
        team = dashboard.TEAM
        policy = json.loads((team / '.codex/role-policy.json').read_text(encoding='utf-8'))
        self.assertIn('layer_designer', policy)
        self.assertNotIn('svg_designer', policy)
        self.assertEqual(len(policy), 9)
        self.assertEqual(policy['layer_designer']['name'], 'Layer Designer')
        self.assertIn('Claude only', policy['affinity_designer']['scope'])
        self.assertFalse((team / '.codex/agents/svg_designer.toml').exists())
        layer = (team / '.codex/agents/layer_designer.toml').read_text(encoding='utf-8')
        for text in ('Layer Designer (layer_designer', 'location.json', 'editable-svg-reconstruction', 'never claim a native save',
                     'You run on Codex by default'):
            self.assertIn(text, layer)
        affinity = (team / '.codex/agents/affinity_designer.toml').read_text(encoding='utf-8')
        for text in ('You do no image separation', 'do no work there', '--by affinity_designer', 'Never claim a native save from Codex'):
            self.assertIn(text, affinity)
        self.assertNotIn('finish the separation', affinity)
        config = (team / '.codex/config.toml').read_text(encoding='utf-8')
        self.assertIn('[role_defaults.layer_designer]', config)
        self.assertNotIn('svg_designer', config)

    def test_prompts_route_separation_to_layer_designer(self):
        with patch.object(dashboard.shutil, 'which', return_value='codex.exe'), \
                patch.object(dashboard, 'find_claude', return_value='claude.exe'):
            coordinator = dashboard.build_command('codex', 'coordinator', dashboard.TEAM / 'Requests/test-split', '02',
                                                  'image_separation')[-1]
            claude_coordinator = dashboard.build_command('claude', 'coordinator', dashboard.TEAM / 'Requests/test-split', '02',
                                                         'image_separation')[-1]
            designer = dashboard.build_command('codex', 'affinity_designer', dashboard.TEAM / 'Requests/test-split')[-1]
            layer = dashboard.build_command('codex', 'layer_designer', dashboard.TEAM / 'Requests/test-split')[-1]
        for text in ('run Layer Designer here for image separation', 'Once the layer package and location.json exist',
                     'layered for Affinity', 'or editable SVG (Layer Designer only)', 'assembles the native .af on Claude'):
            self.assertIn(text, coordinator)
        self.assertIn('run Layer Designer for image separation', claude_coordinator)
        for prompt in (coordinator, claude_coordinator, designer, layer):
            self.assertNotIn('SVG Designer', prompt)
            self.assertNotIn('svg_designer', prompt)
        self.assertIn('Do no work here: at once run', designer)
        self.assertIn("image separation is Layer Designer's work", designer)
        self.assertNotIn('unless the task is MCP-only', designer)
        self.assertIn('Layer Designer: you do image separation and editable SVG only', layer)
        self.assertNotIn('launch_agent.py', layer)

    def test_rules_split_the_roles(self):
        team = dashboard.TEAM
        agents = (team / 'AGENTS.md').read_text(encoding='utf-8')
        for text in ('## Layer Designer separates images', '## Affinity Designer works inside Affinity', '**layered for Affinity**',
                     '**editable SVG** (Layer Designer only)', 'It does no separation', 'Use layer_designer'):
            self.assertIn(text, agents)
        for path in ('AGENTS.md', 'CLAUDE.md', 'START HERE.md', 'Memory/MEMORY.md'):
            text = (team / path).read_text(encoding='utf-8')
            with self.subTest(path=path):
                self.assertNotIn('svg_designer', text)
                self.assertNotIn('SVG Designer', text)

    def test_dashboard_lists_layer_designer_and_its_engine(self):
        html = TEMPLATE.read_text(encoding='utf-8')
        self.assertIn("['layer_designer','Layer Designer'", html)
        self.assertNotIn("['svg_designer'", html)
        self.assertIn("const CODEX_FIRST=new Set(['layer_designer']);", html)
        self.assertIn('Layer Designer runs on Codex by default (Claude also works).', html)

    def test_historical_svg_designer_records_get_a_label(self):
        import consult_digest
        import live_status
        self.assertEqual(live_status.RETIRED_ROLES['svg_designer'], 'SVG Designer (merged into Layer Designer)')
        self.assertEqual(consult_digest.label('svg_designer'), 'svg_designer (SVG Designer (merged into Layer Designer))')
        self.assertEqual(consult_digest.label('layer_designer'), 'layer_designer')
        with tempfile.TemporaryDirectory() as temp:
            team = Path(temp)
            (team / '.codex').mkdir()
            (team / '.codex/role-policy.json').write_text(json.dumps({'layer_designer': {'name': 'Layer Designer'}}), encoding='utf-8')
            (team / 'Logs/2026-12').mkdir(parents=True)
            (team / 'Logs/2026-12/old.jsonl').write_text(json.dumps({'t': '2026-12-08T09:00', 'agent': 'svg_designer', 'act': 'rebuilt',
                                                                   'result': 'ok'}) + '\n', encoding='utf-8')
            feed = live_status.board(team, now=datetime(2026, 12, 8, 10, 0))['feed']
        self.assertEqual(feed[0]['name'], 'SVG Designer (merged into Layer Designer)')
        html = TEMPLATE.read_text(encoding='utf-8')
        self.assertIn('SVG Designer (merged into Layer Designer)', html)
        self.assertIn('SVG 設計師（已併入分層設計師）', html)


if __name__ == '__main__':
    unittest.main()
