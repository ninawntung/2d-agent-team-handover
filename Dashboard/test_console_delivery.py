import unittest
from console_delivery import deliver, submission_key, resolve_thread, queue_message
from pathlib import Path
from datetime import datetime, timezone
import json
import tempfile
from unittest.mock import Mock


class FakeConsole:
    def __init__(self, busy=False, draft='Ask Codex to do anything', stuck=False):
        self.busy, self.draft, self.stuck = busy, draft, stuck
        self.keys, self.typed = [], []

    def read(self):
        return '\n› ' + self.draft + '\n\nGPT-6.1-Sol\n' + ('tab to queue message' if self.busy else '? for shortcuts')

    def type(self, text):
        self.typed.append(text)
        self.draft = text

    def key(self, key):
        self.keys.append(key)
        if not self.stuck:
            self.draft = 'Ask Codex to do anything'


class DeliveryTests(unittest.TestCase):
    def test_busy_uses_tab_and_reports_queue_not_model_response(self):
        console = FakeConsole(busy=True)
        receipt = deliver(console, 'Labelled test', sleep=lambda _: None)
        self.assertEqual(console.keys, ['tab'])
        self.assertEqual(receipt['state'], 'queued_in_agent')

    def test_idle_uses_enter(self):
        console = FakeConsole()
        self.assertEqual(deliver(console, 'Labelled test', sleep=lambda _: None)['state'], 'submitted')
        self.assertEqual(console.keys, ['enter'])

    def test_preserves_user_draft_even_if_starts_with_write(self):
        console = FakeConsole(draft='Write a new layout for me')
        with self.assertRaisesRegex(ValueError, 'unsent draft'):
            deliver(console, 'Labelled test')
        self.assertEqual(console.typed, [])

    def test_stuck_input_is_not_reported_as_delivered(self):
        with self.assertRaisesRegex(ValueError, 'not confirmed'):
            deliver(FakeConsole(stuck=True), 'Labelled test', sleep=lambda _: None)


class NativeQueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.folder=self.root/'.agent-sessions'/'selected'
        (self.folder/'delivered').mkdir(parents=True)
        (self.folder/'delivered'/'first.json').write_text(json.dumps({'command':['codex','Read Requests/launch-one/request.json']}))
        self.started=datetime(2026,12,7,12,0).timestamp()
        self.data={'process_started':self.started}
        self.sessions=self.root/'sessions'
        self.day=self.sessions/'2026/12/07';self.day.mkdir(parents=True)
        self.thread='12345678-1234-1234-1234-123456789abc'
        self.rollout('matching',self.thread)

    def rollout(self,name,thread,source='cli',marker='launch-one',cwd=None,stamp=None):
        meta={'id':thread,'source':source,'cwd':str(cwd or self.root),
              'timestamp':datetime.fromtimestamp(stamp or self.started+2,timezone.utc).isoformat()}
        user={'type':'response_item','payload':{'role':'user','content':[{'text':f'Read Requests/{marker}/request.json'}]}}
        (self.day/(name+'.jsonl')).write_text(json.dumps({'payload':meta})+'\n'+json.dumps(user)+'\n')

    def test_binds_exact_launch_excluding_other_sessions(self):
        self.rollout('subagent','22345678-1234-1234-1234-123456789abc',source={'subagent':'parent'})
        self.rollout('other','32345678-1234-1234-1234-123456789abc',marker='other-request')
        self.rollout('older','42345678-1234-1234-1234-123456789abc',stamp=self.started-60)
        self.assertEqual(resolve_thread(self.folder,self.data,self.sessions),self.thread)

    def test_ambiguous_target_is_never_sent(self):
        self.rollout('duplicate','22345678-1234-1234-1234-123456789abc')
        run=Mock()
        with self.assertRaisesRegex(ValueError,'uniquely'):
            queue_message(self.folder,self.data,{'command':['codex','hello']},run,self.sessions)
        run.assert_not_called()

    def test_native_queue_sends_exact_text_without_console_keys(self):
        run=Mock(return_value=Mock(returncode=0))
        text='Read Requests/next/request.json — 剪取工具'
        receipt=queue_message(self.folder,self.data,{'command':['codex',text]},run,self.sessions)
        self.assertEqual(run.call_args.args[0],['codex','queue','--thread',self.thread,'--message',text])
        self.assertEqual(receipt['state'],'queued_in_agent')

    def test_failed_queue_is_not_reported_as_success_or_retried(self):
        run=Mock(return_value=Mock(returncode=1,stderr='Unavailable',stdout=''))
        with self.assertRaisesRegex(ValueError,'did not confirm'):
            queue_message(self.folder,self.data,{'command':['codex','hello']},run,self.sessions)
        self.assertEqual(run.call_count,1)


if __name__ == '__main__':
    unittest.main()
