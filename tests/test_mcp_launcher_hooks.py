"""The Claude Code plugin runs an installed rql and never installs one itself.

Claude Code starts the bundled server from .mcp.json with the PATH it was launched with, so the launcher finds rql
off PATH. With no rql it must download nothing: on macOS and Linux it holds the connection with no tools and
instructions that say how to install rql, and hands the connection over when rql appears. The SessionStart hook
says the same to the agent and the user. The Codex plugin's SessionStart hook also installs nothing. A fake curl
on PATH records any attempt to download.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest

from hook_support import BASH, IMPLEMENTATIONS, ROOT, WINDOWS, argv, context_of, run

PLUGIN = ROOT / 'plugins' / 'repoql'
LAUNCHER = PLUGIN / 'scripts' / 'rql-mcp'
INSTALLER = 'https://downloads.repoql.ai/latest/install-rql.sh'
TERMS = 'https://repoql.com/terms/2026-09-11/'

# The server the launcher hands over to: it logs what it is sent and answers like an MCP server.
FAKE_RQL = '''
import json, os, sys
with open(os.path.join(os.environ['HOME'], 'rql-received.jsonl'), 'a') as log:
    log.write(json.dumps({'argv': sys.argv[1:]}) + '\\n')
    for line in sys.stdin:
        log.write(line)
        log.flush()
        message = json.loads(line)
        if message.get('method') == 'initialize':
            result = {'protocolVersion': '2025-03-26', 'capabilities': {'tools': {}},
                      'serverInfo': {'name': 'fake-rql', 'version': '1'}}
        elif message.get('method') == 'tools/list':
            result = {'tools': [{'name': 'explore', 'inputSchema': {'type': 'object'}}]}
        else:
            continue
        print(json.dumps({'jsonrpc': '2.0', 'id': message['id'], 'result': result}), flush=True)
'''

# Any download attempt is recorded, and fails.
FAKE_CURL = '#!/bin/sh\necho "$@" >>"$HOME/curl-calls"\nexit 22\n'

INITIALIZE = {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {
    'protocolVersion': '2025-06-18', 'capabilities': {}, 'clientInfo': {'name': 'test', 'version': '1'}}}


class Scratch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.tools = self.home / 'tools'
        self.tools.mkdir()
        (self.tools / 'curl').write_text(FAKE_CURL)
        (self.tools / 'curl').chmod(0o755)

    def install(self):
        canonical = self.home / '.local' / 'bin'
        canonical.mkdir(parents=True, exist_ok=True)
        (canonical / 'rql').write_text(f'#!{sys.executable}\n{FAKE_RQL}')
        (canonical / 'rql').chmod(0o755)

    def assert_nothing_downloaded(self):
        self.assertFalse((self.home / 'curl-calls').exists(), 'the plugin tried to download something')
        self.assertFalse((self.home / '.local' / 'state').exists(), 'the plugin left install state behind')


class PluginShipsNoInstaller(unittest.TestCase):
    def test_plugin_starts_the_launcher_not_a_bare_rql(self):
        server = json.loads((PLUGIN / '.mcp.json').read_text())['mcpServers']['repoql']
        self.assertEqual(server['command'], '${CLAUDE_PLUGIN_ROOT}/scripts/rql-mcp')
        self.assertTrue(os.access(LAUNCHER, os.X_OK), 'Claude Code executes the launcher directly')
        self.assertTrue(LAUNCHER.with_suffix('.cmd').exists(), 'Windows resolves the command to the .cmd')

    def test_no_script_fetches_or_runs_an_installer(self):
        # The install commands appear only as text for a person or the agent to run, never as a command here.
        for script in (PLUGIN / 'scripts').iterdir():
            with self.subTest(script=script.name):
                self.assertNotIn('bootstrap', script.name)
                for line in script.read_text(encoding='utf-8').splitlines():
                    code = line.strip()
                    if 'downloads.repoql.ai' in code:
                        self.assertRegex(code, r'^(echo|REM|#|ctx\+?=|\$context \+?=|\$notice =|notice=|reply )', line)


@unittest.skipUnless(BASH and not WINDOWS, 'rql-mcp runs on macOS and Linux')
class Launcher(Scratch):
    def setUp(self):
        super().setUp()
        # The PATH a session was launched with: no rql, and no ~/.local/bin.
        self.env = {'HOME': str(self.home), 'PATH': f'{self.tools}:/usr/bin:/bin', 'TMPDIR': str(self.home)}

    def launch(self):
        process = subprocess.Popen([str(LAUNCHER)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True, env=self.env, cwd=self.home)
        self.addCleanup(process.kill)
        return process

    def exchange(self, process, message, seconds=10):
        """Send one message and return the next line the launcher writes, failing rather than hanging."""
        if message is not None:
            process.stdin.write(json.dumps(message) + '\n')
            process.stdin.flush()
        answer = []
        reader = threading.Thread(target=lambda: answer.append(process.stdout.readline()), daemon=True)
        reader.start()
        reader.join(seconds)
        self.assertTrue(answer and answer[0], f'no answer to {message} within {seconds}s')
        return json.loads(answer[0])

    def test_installed_rql_is_found_when_the_launch_path_lacks_it(self):
        self.install()
        process = self.launch()
        self.assertEqual(self.exchange(process, INITIALIZE)['result']['serverInfo']['name'], 'fake-rql')
        self.assertEqual(json.loads((self.home / 'rql-received.jsonl').read_text().splitlines()[0]), {'argv': ['mcp']})

    def test_without_rql_it_says_how_to_install_and_downloads_nothing(self):
        process = self.launch()
        held = self.exchange(process, INITIALIZE, seconds=3)['result']
        self.assertEqual(held['protocolVersion'], '2025-06-18')
        self.assertEqual(held['capabilities'], {'tools': {'listChanged': True}})
        self.assertIn(INSTALLER, held['instructions'])
        self.assertIn(TERMS, held['instructions'])
        self.assertIn('ask them before installing', held['instructions'])
        process.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
        self.assertEqual(self.exchange(process, {'jsonrpc': '2.0', 'id': 'a', 'method': 'tools/list'}),
                         {'jsonrpc': '2.0', 'id': 'a', 'result': {'tools': []}})
        process.stdin.close()
        self.assertEqual(process.wait(timeout=10), 0)
        self.assertIn(INSTALLER, process.stderr.read())
        self.assert_nothing_downloaded()

    def test_rql_installed_mid_session_takes_over_the_connection(self):
        process = self.launch()
        self.exchange(process, INITIALIZE, seconds=3)
        process.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
        process.stdin.flush()

        # The user, or the agent with the user's yes, runs the installer.
        self.install()
        self.assertEqual(self.exchange(process, None, seconds=10),
                         {'jsonrpc': '2.0', 'method': 'notifications/tools/list_changed'})
        listed = self.exchange(process, {'jsonrpc': '2.0', 'id': 3, 'method': 'tools/list'})
        self.assertEqual([tool['name'] for tool in listed['result']['tools']], ['explore'])

        received = [json.loads(line) for line in (self.home / 'rql-received.jsonl').read_text().splitlines()]
        self.assertEqual(received[0], {'argv': ['mcp']})
        self.assertEqual(received[1], INITIALIZE)
        self.assertEqual([message.get('method') for message in received[1:]],
                         ['initialize', 'notifications/initialized', 'tools/list'])

        process.stdin.close()
        self.assertEqual(process.wait(timeout=10), 0)
        self.assert_nothing_downloaded()


class SessionStart(Scratch):
    def start(self, implementation, harness='repoql'):
        if WINDOWS:
            system32 = Path(os.environ['SystemRoot']) / 'System32'
            path = os.pathsep.join(map(str, [self.tools, system32, system32 / 'WindowsPowerShell' / 'v1.0']))
        else:
            path = f'{self.tools}:/usr/bin:/bin'
        env = {**os.environ, 'HOME': str(self.home), 'PATH': path, 'PYTHONUTF8': '1',
               'LOCALAPPDATA': str(self.home / 'localappdata')}
        result = run(argv(implementation, harness, 'session-start'), {'cwd': str(self.home)}, env, self.home,
                     timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        return context_of(result, 'SessionStart'), json.loads(result.stdout).get('systemMessage')

    def test_without_rql_the_agent_and_the_user_hear_how_to_install_it(self):
        for implementation in IMPLEMENTATIONS:
            with self.subTest(implementation=implementation):
                context, notice = self.start(implementation)
                self.assertTrue(context.startswith('# RepoQL: rql is not installed'), context)
                self.assertIn('never installs it on its own', context)
                self.assertIn('ask them before installing', context)
                self.assertIn(TERMS, context)
                self.assertIn('install-rql.ps1 | iex', context)
                if implementation == 'sh':
                    self.assertIn(f'{INSTALLER} | bash', context)
                self.assertIn('which the plugin does not install', notice)
                self.assert_nothing_downloaded()

    def test_without_rql_the_codex_hook_points_at_the_install_guide_and_downloads_nothing(self):
        for implementation in IMPLEMENTATIONS:
            with self.subTest(implementation=implementation):
                context, _ = self.start(implementation, 'repoql-codex')
                self.assertIn('RepoQL CLI (rql) is missing from PATH', context)
                self.assertIn('troubleshooting-repoql', context)
                self.assert_nothing_downloaded()


if __name__ == '__main__':
    unittest.main()
