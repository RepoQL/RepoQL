"""Hold the hook that surfaces concepts after a tool call to literal Claude Code payloads and a fake CLI."""
import json
from pathlib import Path
import re
import socket
import subprocess
import tempfile
import unittest

from hook_support import BASH, Cases, IMPLEMENTATIONS, ROOT, argv, context_of, hook_env, install_fake, run, same_path

FAKE_RQL = '''
import json, os, stat, sys
if stat.S_ISSOCK(os.fstat(0).st_mode):
    print('a socket is not read', file=sys.stderr)
    sys.exit(2)
content = sys.stdin.buffer.read().decode('utf-8')
with open(os.environ['HOOK_CALLS'], 'a') as log:
    log.write(json.dumps({'args': sys.argv[1:], 'cwd': os.getcwd(), 'workspace_pin': os.environ.get('REPOQL_CWD'), 'content': content}) + '\\n')
if os.environ['HOOK_MODE'] == 'failure':
    print('host unavailable', file=sys.stderr)
    sys.exit(1)
if os.environ['HOOK_MODE'] != 'empty':
    sys.stdout.buffer.write('concept:///Rule.md\\tPreserve the contract \\u2014 always.\\n  why: Callers depend on it.\\n'.encode('utf-8'))
'''
CONTEXT = 'concept:///Rule.md\tPreserve the contract \u2014 always.\n  why: Callers depend on it.'


class ConceptContactHooksTests(Cases, unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.project = self.root / 'project with spaces'
        self.project.mkdir()
        self.bin = self.root / 'bin'
        install_fake(self.bin, 'rql', FAKE_RQL)
        self.log = self.root / 'calls.jsonl'
        self.env = hook_env(self.bin, HOOK_CALLS=str(self.log), HOOK_MODE='normal', REPOQL_CWD='/wrong-workspace',
                            CLAUDE_PROJECT_DIR=str(self.project))

    def payload(self, command):
        return {'hook_event_name': 'PostToolUse', 'session_id': 's1', 'cwd': str(self.root), 'tool_name': 'Bash',
                'tool_input': {'command': command}, 'tool_response': {'stdout': 'src/A.cs:1:a', 'stderr': ''}}

    def run_hook(self, implementation, payload):
        result = run(argv(implementation, 'repoql', 'concepts-contact-hook'), payload, self.env, self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def calls(self):
        return [json.loads(line) for line in self.log.read_text(encoding='utf-8').splitlines()] if self.log.exists() else []

    def test_hands_rql_the_whole_payload_and_the_model_its_answer(self):
        command = 'python3 - <<\'E\'\nprint("a\\tb $HOME `x` %PATH% \u2014")\nE'
        for implementation in IMPLEMENTATIONS:
            with self.case(implementation=implementation):
                payload = self.payload(command)
                result = self.run_hook(implementation, payload)
                self.assertEqual(result.stderr, '')
                self.assertEqual(context_of(result, 'PostToolUse'), CONTEXT)
                call = self.calls()[-1]
                self.assertEqual(call['args'], ['concept', 'contact', '--limit', '3'])
                self.assertEqual(json.loads(call['content']), payload)

    @unittest.skipUnless(BASH, 'Claude Code hands a hook a socket on macOS and Linux')
    def test_reads_a_payload_that_arrives_on_a_socket(self):
        ours, theirs = socket.socketpair()
        with ours, theirs:
            process = subprocess.Popen(argv('sh', 'repoql', 'concepts-contact-hook'), stdin=theirs, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, env=self.env, cwd=self.root)
            theirs.close()
            ours.sendall(json.dumps(self.payload('cat src/A.cs')).encode('utf-8'))
            ours.shutdown(socket.SHUT_WR)
            stdout, stderr = process.communicate(timeout=30)
        self.assertEqual(stderr, b'')
        self.assertEqual(json.loads(stdout)['hookSpecificOutput']['additionalContext'], CONTEXT)

    def test_asks_the_host_of_the_project_and_never_of_the_folder_the_shell_is_in(self):
        for implementation in IMPLEMENTATIONS:
            with self.case(implementation=implementation):
                self.run_hook(implementation, self.payload('cat src/A.cs'))
                call = self.calls()[-1]
                self.assertTrue(same_path(call['cwd'], self.project), call['cwd'])
                self.assertEqual(call['workspace_pin'], str(self.project))

    def test_asks_nothing_without_a_project_folder(self):
        for project in (None, str(self.root / 'gone')):
            self.env.pop('CLAUDE_PROJECT_DIR', None)
            if project:
                self.env['CLAUDE_PROJECT_DIR'] = project
            for implementation in IMPLEMENTATIONS:
                with self.case(implementation=implementation, project=project):
                    self.assertEqual(self.run_hook(implementation, self.payload('cat src/A.cs')).stdout, '')
                    self.assertEqual(self.calls(), [])

    def test_says_nothing_when_no_concept_applies(self):
        self.env['HOOK_MODE'] = 'empty'
        for implementation in IMPLEMENTATIONS:
            with self.case(implementation=implementation):
                result = self.run_hook(implementation, self.payload('git status'))
                self.assertEqual((result.stdout, result.stderr), ('', ''))

    def test_a_failure_never_disturbs_the_call(self):
        self.env['HOOK_MODE'] = 'failure'
        for implementation in IMPLEMENTATIONS:
            with self.case(implementation=implementation):
                result = self.run_hook(implementation, self.payload('cat src/A.cs'))
                self.assertEqual(result.stdout, '')
                self.assertIn('CLI failed', result.stderr)

    def test_runs_after_every_way_claude_code_reads_or_searches(self):
        hooks = json.loads((ROOT / 'plugins/repoql/hooks/hooks.json').read_text(encoding='utf-8'))['hooks']['PostToolUse']
        matcher = next(group['matcher'] for group in hooks if 'concepts-contact-hook' in group['hooks'][0]['command'])
        for tool in ('Bash', 'Read', 'Grep'):
            self.assertRegex(tool, re.compile(matcher))
        for tool in ('Edit', 'Write', 'BashOutput', 'mcp__repoql__read'):
            self.assertNotRegex(tool, re.compile(matcher))


if __name__ == '__main__':
    unittest.main()
