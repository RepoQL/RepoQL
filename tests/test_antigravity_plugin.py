"""Verify the Antigravity plugin's packaging, parity with the exemplar, and live hook behavior.

Antigravity loads plugins from plugin.json, mcp_config.json, hooks.json, rules/AGENTS.md,
skills/<name>/SKILL.md, and agents/<name>.md at the plugin root. Hooks execute with their
working directory set to the plugin root, receive camelCase JSON on stdin, and must exit 0
with a single JSON object on stdout (and empty stderr).
"""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading
import time
import unittest

from hook_support import BASH, ROOT, WINDOWS, install_fake

PLUGIN = ROOT / 'plugins' / 'repoql-antigravity'
EXEMPLAR = ROOT / 'plugins' / 'repoql'
SCRIPTS = PLUGIN / 'scripts'

# Official Antigravity plugin manifest schema top-level keys (https://antigravity.google/schemas/v1/plugin.json).
ALLOWED_MANIFEST_KEYS = {
    '$schema', 'name', 'displayName', 'description', 'version', 'disabled',
    'logo', 'suggestedPrompts', 'skills', 'author', 'homepage', 'repository',
    'license', 'keywords', 'extensions',
}

EXCLUDED_SKILLS = {'statusline-builder'}
SKIP_SKILL_DIRS = {'meta'}

# Shared scripts that must stay byte-for-byte identical to the Claude Code exemplar.
SHARED_SCRIPTS = ('rql-mcp', 'bootstrap-rql.sh', 'json.sh', 'json-leaves.awk')

FAKE_RQL = '''
import json, os, sys
stdin = '' if sys.stdin.isatty() else sys.stdin.buffer.read().decode('utf-8')
args = sys.argv[1:]
with open(os.environ['HOOK_CALLS'], 'a', encoding='utf-8') as log:
    log.write(json.dumps({
        'args': args,
        'cwd': os.getcwd(),
        'workspace_pin': os.environ.get('REPOQL_CWD'),
        'stdin': stdin,
    }) + '\\n')
mode = os.environ.get('HOOK_MODE', 'normal')
if args[:1] == ['query']:
    if mode == 'host_down':
        sys.exit(1)
    print('kind\\tline')
    print('import\\tgithub://acme/widgets')
    sys.exit(0)
if args[:1] == ['uplinks']:
    if mode == 'host_down':
        sys.exit(1)
    print('Accessible uplinks: acme-gcp')
    sys.exit(0)
if args[:2] == ['concept', 'hints']:
    if mode == 'failure':
        print('host unavailable', file=sys.stderr)
        sys.exit(1)
    if mode == 'malformed':
        print('not hints')
        sys.exit(0)
    if mode != 'empty':
        sys.stdout.buffer.write(
            'concept:///Rule.md\\tPreserve the contract \\u2014 always.\\n  why: Callers depend on it.\\n'.encode('utf-8')
        )
    sys.exit(0)
if args[:2] == ['vocabulary', 'hints']:
    if mode == 'failure':
        sys.exit(1)
    if mode != 'empty':
        print('DirtySweep [engine] - The dirty-file actor.')
    sys.exit(0)
if args[:2] == ['worktree', 'check']:
    if mode == 'failure':
        sys.exit(1)
    if mode != 'empty':
        print('RepoQL worktree notice: mounted at worktree:///feat.')
    sys.exit(0)
if args[:2] == ['worktree', 'track']:
    sys.exit(0)
print('unexpected command', file=sys.stderr)
sys.exit(2)
'''

# Stands where jq would be found first, so any hook that reaches for it fails loudly.
FAKE_JQ = '''#!/bin/sh
: > "$HOME/jq-was-called"
exit 1
'''

TOOLS = (
    'awk', 'basename', 'bash', 'cat', 'cut', 'date', 'dirname', 'env', 'find', 'grep', 'head',
    'iconv', 'id', 'mkdir', 'mktemp', 'mv', 'pkill', 'python3', 'rm', 'rmdir', 'sed', 'sh',
    'sleep', 'sort', 'tail', 'tr', 'uname', 'wc',
)


def files_under(directory, skip_top=()):
    result = {}
    for path in directory.rglob('*'):
        if not path.is_file():
            continue
        rel = path.relative_to(directory)
        if rel.parts and rel.parts[0] in skip_top:
            continue
        result[rel.as_posix()] = path.read_bytes()
    return result


def skill_names(plugin):
    return {path.name for path in (plugin / 'skills').iterdir() if path.is_dir()}


def split_frontmatter(text):
    parts = text.split('---\n', 2)
    if len(parts) != 3 or parts[0] != '':
        return None, text
    return parts[1], parts[2]


class AntigravityManifestTests(unittest.TestCase):
    def test_plugin_json_conforms_to_antigravity_schema(self):
        manifest = json.loads((PLUGIN / 'plugin.json').read_text(encoding='utf-8'))
        self.assertTrue(set(manifest).issubset(ALLOWED_MANIFEST_KEYS), set(manifest) - ALLOWED_MANIFEST_KEYS)
        self.assertEqual(manifest['name'], 'repoql')
        self.assertRegex(manifest['name'], r'^[a-z0-9]+(-[a-z0-9]+)*$')
        self.assertEqual(manifest['displayName'], 'RepoQL')
        self.assertRegex(manifest['version'], r'^\d+\.\d+\.\d+$')
        self.assertTrue(manifest['description'])
        self.assertEqual(manifest['logo'], 'assets/icon.svg')
        self.assertTrue((PLUGIN / manifest['logo']).is_file())
        self.assertLessEqual(len(manifest['suggestedPrompts']), 3)
        self.assertEqual(len(manifest['suggestedPrompts']), 3)
        for prompt in manifest['suggestedPrompts']:
            self.assertTrue(prompt.strip())
        self.assertEqual(manifest['author']['name'], 'Clanker Gear Limited')
        self.assertTrue(manifest['author']['url'].startswith('https://'))
        self.assertTrue(manifest['homepage'].startswith('https://'))
        self.assertEqual(manifest['repository'], 'https://github.com/RepoQL/RepoQL')
        self.assertEqual(manifest['license'], 'MIT')

    def test_assets_and_license_match_exemplar(self):
        self.assertEqual((PLUGIN / 'LICENSE').read_bytes(), (EXEMPLAR / 'LICENSE').read_bytes())
        for name in ('icon.svg', 'icon.png'):
            with self.subTest(asset=name):
                self.assertEqual((PLUGIN / 'assets' / name).read_bytes(), (EXEMPLAR / 'assets' / name).read_bytes())

    def test_mcp_config_launches_bundled_rql_mcp(self):
        config = json.loads((PLUGIN / 'mcp_config.json').read_text(encoding='utf-8'))
        servers = config['mcpServers']
        self.assertEqual(list(servers), ['repoql'])
        server = servers['repoql']
        self.assertEqual(server['command'], 'bash')
        self.assertEqual(server['args'], ['${PLUGIN_ROOT}/scripts/rql-mcp'])
        self.assertEqual(server['env']['REPOQL_RECOVERY_HINT'], 'Read the troubleshooting-repoql skill.')
        self.assertNotIn('PLUGIN_ROOT', server['env'])
        self.assertNotIn('PLUGIN_DATA', server['env'])

    def test_hooks_json_lives_at_plugin_root_and_uses_relative_script_paths(self):
        self.assertFalse((PLUGIN / 'hooks').exists(), 'native plugins must place hooks.json at plugin root')
        hooks = json.loads((PLUGIN / 'hooks.json').read_text(encoding='utf-8'))
        self.assertTrue(hooks)
        flat_events = {'SessionStart', 'PreInvocation', 'PostInvocation', 'Stop'}
        grouped_events = {'PreToolUse', 'PostToolUse'}
        for group_name, group_spec in hooks.items():
            for event, entries in group_spec.items():
                if event == 'enabled':
                    continue
                with self.subTest(group=group_name, event=event):
                    self.assertIn(event, flat_events | grouped_events)
                    if event in flat_events:
                        handlers = entries
                    else:
                        handlers = []
                        for matcher_group in entries:
                            self.assertIn('matcher', matcher_group)
                            handlers.extend(matcher_group['hooks'])
                    self.assertTrue(handlers)
                    for handler in handlers:
                        cmd = handler['command']
                        self.assertNotIn('${PLUGIN_ROOT}', cmd)
                        self.assertTrue(cmd.startswith('./scripts/'), cmd)
                        target = PLUGIN / cmd[2:]
                        self.assertTrue(target.is_file(), target)
                        if not WINDOWS:
                            self.assertTrue(os.access(target, os.X_OK), target)

    def test_rules_agents_md_is_plain_markdown_without_frontmatter(self):
        text = (PLUGIN / 'rules' / 'AGENTS.md').read_text(encoding='utf-8')
        self.assertFalse(text.startswith('---'))
        self.assertIn('repoql_repoql', text)

    def test_shared_scripts_match_exemplar_byte_for_byte(self):
        for name in SHARED_SCRIPTS:
            with self.subTest(script=name):
                self.assertEqual((SCRIPTS / name).read_bytes(), (EXEMPLAR / 'scripts' / name).read_bytes())

    def test_scripts_are_executable_valid_bash_without_jq_or_personal_paths(self):
        for path in sorted(SCRIPTS.iterdir()):
            text = path.read_text(encoding='utf-8')
            with self.subTest(script=path.name):
                self.assertNotRegex(text.replace('without jq', ''), r'\bjq\b')
                self.assertNotRegex(text, r'/Users/[^/\s]+')
                if path.suffix == '.sh' or path.name == 'rql-mcp':
                    if not WINDOWS:
                        self.assertTrue(os.access(path, os.X_OK), path.name)
                    if BASH:
                        check = subprocess.run([BASH, '-n', str(path)], capture_output=True, text=True)
                        self.assertEqual(check.returncode, 0, check.stderr)
        for path in PLUGIN.rglob('*'):
            if path.is_file() and path.suffix not in {'.png', '.jpg', '.jpeg', '.webp'}:
                text = path.read_text(encoding='utf-8')
                self.assertNotRegex(text, r'/Users/[^/\s]+', str(path.relative_to(PLUGIN)))

    def test_skills_match_portable_exemplar_skills(self):
        self.assertEqual(skill_names(PLUGIN), skill_names(EXEMPLAR) - EXCLUDED_SKILLS)
        adapted = {'monitoring-repoql', 'research', 'skill-builder', 'troubleshooting-repoql'}
        for name in sorted(skill_names(PLUGIN)):
            with self.subTest(skill=name):
                self.assertFalse((PLUGIN / 'skills' / name / 'meta').exists())
                front, body = split_frontmatter((PLUGIN / 'skills' / name / 'SKILL.md').read_text(encoding='utf-8'))
                self.assertIsNotNone(front)
                names = [line.split(':', 1)[1].strip().strip('"') for line in front.splitlines() if line.startswith('name:')]
                self.assertEqual(names, [name])
                if name not in adapted:
                    self.assertEqual(
                        files_under(PLUGIN / 'skills' / name),
                        files_under(EXEMPLAR / 'skills' / name, skip_top=SKIP_SKILL_DIRS),
                    )
                else:
                    # Non-SKILL.md files (e.g. references/) must match byte-for-byte; SKILL.md body must match too.
                    plugin_files = files_under(PLUGIN / 'skills' / name)
                    exemplar_files = files_under(EXEMPLAR / 'skills' / name, skip_top=SKIP_SKILL_DIRS)
                    self.assertEqual(set(plugin_files), set(exemplar_files))
                    for rel in sorted(set(plugin_files) - {'SKILL.md'}):
                        self.assertEqual(plugin_files[rel], exemplar_files[rel])
                    _, exemplar_body = split_frontmatter(exemplar_files['SKILL.md'].decode('utf-8'))
                    self.assertEqual(body, exemplar_body)

    def test_agents_keep_exemplar_bodies_with_antigravity_frontmatter(self):
        exemplar_agents = sorted(path.name for path in (EXEMPLAR / 'agents').glob('*.md'))
        plugin_agents = sorted(path.name for path in (PLUGIN / 'agents').glob('*.md'))
        self.assertEqual(plugin_agents, exemplar_agents)
        for name in plugin_agents:
            with self.subTest(agent=name):
                front, body = split_frontmatter((PLUGIN / 'agents' / name).read_text(encoding='utf-8'))
                _, exemplar_body = split_frontmatter((EXEMPLAR / 'agents' / name).read_text(encoding='utf-8'))
                self.assertIsNotNone(front)
                self.assertIn('subagent: true', front)
                self.assertIn('mainAgent: false', front)
                self.assertIn('tools:', front)
                self.assertNotIn('$ARGUMENTS', body)
                self.assertEqual(body, exemplar_body)


@unittest.skipUnless(BASH, 'Antigravity hook scripts run under bash on macOS and Linux')
class AntigravityHookTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.workspace = self.home / 'workspace with spaces'
        self.workspace.mkdir()
        self.plugin_data = self.home / 'plugin data'
        self.plugin_data.mkdir()
        self.bin_dir = self.home / '.local' / 'bin'
        self.bin_dir.mkdir(parents=True)
        install_fake(self.bin_dir, 'rql', FAKE_RQL)
        (self.bin_dir / 'jq').write_text(FAKE_JQ, encoding='utf-8')
        (self.bin_dir / 'jq').chmod(0o755)
        self.log = self.home / 'calls.jsonl'
        self.state = self.home / 'state'
        self.env = {
            **os.environ,
            'HOME': str(self.home),
            'HOOK_CALLS': str(self.log),
            'PATH': f'{self.bin_dir}{os.pathsep}{os.environ["PATH"]}',
            'PYTHONUTF8': '1',
            'REPOQL_NO_BOOTSTRAP': '1',
            'REPOQL_STATE_DIR': str(self.state),
            'PLUGIN_ROOT': str(PLUGIN),
            'PLUGIN_DATA': str(self.plugin_data),
        }

    def run_hook(self, script_name, payload, cwd=None, timeout=15, **extra):
        stdin = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
        result = subprocess.run(
            [BASH, str(SCRIPTS / script_name)],
            input=stdin,
            text=True,
            encoding='utf-8',
            capture_output=True,
            env={**self.env, **extra},
            cwd=cwd or PLUGIN,
            timeout=timeout,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, '')
        lines = result.stdout.strip().splitlines()
        self.assertEqual(len(lines), 1, result.stdout)
        self.assertFalse((self.home / 'jq-was-called').exists(), 'hook must not call jq')
        return json.loads(lines[0])

    def calls(self, prefix=None):
        if not self.log.exists():
            return []
        entries = [json.loads(line) for line in self.log.read_text(encoding='utf-8').splitlines()]
        if prefix is None:
            return entries
        return [entry for entry in entries if entry['args'][:len(prefix)] == prefix]

    def session_payload(self, **overrides):
        payload = {
            'conversationId': 'conv-123',
            'workspacePaths': [str(self.workspace)],
            'cwd': str(self.workspace),
            'hookEventName': 'SessionStart',
        }
        payload.update(overrides)
        return payload

    def write_concepts_readme(self):
        concepts = self.workspace / '.repoql' / 'concepts'
        concepts.mkdir(parents=True, exist_ok=True)
        (concepts / 'README.md').write_text('# Concepts\n- Rule — invariant\n', encoding='utf-8')

    def injected_messages(self, output):
        return [step['systemMessage']['systemMessage'] for step in output.get('injectSteps', [])]

    def injected_notices(self, output):
        return [
            step['systemMessage'].get('metadata', {}).get('user_markdown')
            for step in output.get('injectSteps', [])
            if step['systemMessage'].get('metadata', {}).get('user_markdown')
        ]

    # SessionStart

    def test_session_start_orients_and_injects_concepts_index(self):
        self.write_concepts_readme()
        output = self.run_hook('session-start.sh', self.session_payload())
        text = '\n'.join(self.injected_messages(output))
        self.assertIn('# RepoQL: Repository Orientation', text)
        self.assertIn(f'Workspace: {self.workspace}', text)
        self.assertIn('github://acme/widgets', text)
        self.assertIn('Accessible uplinks: acme-gcp', text)
        self.assertIn('## Repository Concepts Index (.repoql/concepts/', text)
        self.assertIn('- Rule — invariant', text)
        query_calls = self.calls(['query'])
        self.assertTrue(query_calls)
        self.assertTrue(os.path.samefile(query_calls[0]['cwd'], self.workspace))
        self.assertEqual(query_calls[0]['workspace_pin'], str(self.workspace))

    def test_session_start_defers_concepts_to_agents_or_gemini_md_but_not_claude_md(self):
        self.write_concepts_readme()
        # CLAUDE.md is not loaded by Antigravity, so concepts must still be injected.
        (self.workspace / 'CLAUDE.md').write_text('@.repoql/concepts/README.md\n', encoding='utf-8')
        output = self.run_hook('session-start.sh', self.session_payload())
        self.assertIn('Repository Concepts Index', '\n'.join(self.injected_messages(output)))

        for doc in ('AGENTS.md', 'GEMINI.md'):
            with self.subTest(doc=doc):
                (self.workspace / doc).write_text('@.repoql/concepts/README.md\n', encoding='utf-8')
                output = self.run_hook('session-start.sh', self.session_payload())
                self.assertNotIn('Repository Concepts Index', '\n'.join(self.injected_messages(output)))
                (self.workspace / doc).unlink()

    def test_session_start_without_rql_and_no_bootstrap_returns_empty_json(self):
        output = self.run_hook('session-start.sh', self.session_payload(), PATH='/usr/bin:/bin', HOME=str(self.workspace))
        self.assertEqual(output, {})

    def test_session_start_bootstrap_states_emit_model_context_and_user_notice(self):
        tools = self.home / 'tools'
        tools.mkdir()
        for tool in TOOLS:
            found = shutil.which(tool)
            if found:
                (tools / tool).symlink_to(found)
        empty_home = self.home / 'empty-home'
        empty_home.mkdir()
        base_env = {**self.env, 'HOME': str(empty_home), 'PATH': str(tools)}
        base_env.pop('REPOQL_NO_BOOTSTRAP', None)

        # Missing curl -> honest failure reason + user_markdown notice.
        result = subprocess.run(
            [BASH, str(SCRIPTS / 'session-start.sh')],
            input=json.dumps(self.session_payload()),
            text=True,
            encoding='utf-8',
            capture_output=True,
            env=base_env,
            cwd=PLUGIN,
            timeout=30,
        )
        self.assertEqual((result.returncode, result.stderr), (0, ''))
        output = json.loads(result.stdout)
        self.assertIn('curl not found on PATH', '\n'.join(self.injected_messages(output)))
        self.assertTrue(any('curl not found on PATH' in n for n in self.injected_notices(output)))

        # Active lock -> install in progress + user_markdown notice.
        install_fake(tools, 'curl', 'import sys\nsys.exit(22)\n')
        (self.state / 'bootstrap.lock').mkdir(parents=True)
        result = subprocess.run(
            [BASH, str(SCRIPTS / 'session-start.sh')],
            input=json.dumps(self.session_payload()),
            text=True,
            encoding='utf-8',
            capture_output=True,
            env={**base_env, 'REPOQL_BOOTSTRAP_WAIT': '0'},
            cwd=PLUGIN,
            timeout=30,
        )
        self.assertEqual((result.returncode, result.stderr), (0, ''))
        output = json.loads(result.stdout)
        self.assertIn('# RepoQL: host install in progress', '\n'.join(self.injected_messages(output)))
        self.assertTrue(any('still downloading' in n for n in self.injected_notices(output)))

        # Another session finishes installing -> orientation + fresh install notice.
        target_bin = empty_home / '.local' / 'bin'

        def finish_install():
            install_fake(target_bin, 'rql', FAKE_RQL)
            (self.state / 'bootstrap.lock').rmdir()

        timer = threading.Timer(1.0, finish_install)
        timer.start()
        try:
            result = subprocess.run(
                [BASH, str(SCRIPTS / 'session-start.sh')],
                input=json.dumps(self.session_payload()),
                text=True,
                encoding='utf-8',
                capture_output=True,
                env={**base_env, 'REPOQL_BOOTSTRAP_WAIT': '30'},
                cwd=PLUGIN,
                timeout=30,
            )
        finally:
            timer.join()
        self.assertEqual((result.returncode, result.stderr), (0, ''))
        output = json.loads(result.stdout)
        self.assertIn('rql was just installed', '\n'.join(self.injected_messages(output)))
        self.assertTrue(any('installed `rql`' in n for n in self.injected_notices(output)))

    # PostToolUse (edit) -> PreInvocation (flush) concept hints

    def test_concept_write_queues_escaped_target_and_flush_drains_once(self):
        payload = {
            'conversationId': 'conv-edit',
            'cwd': str(self.workspace),
            'workspacePaths': [str(self.workspace)],
            'hookEventName': 'PostToolUse',
            'toolCall': {
                'id': 'tool-1',
                'name': 'edit_file',
                'args': {'Path': 'src/app/[slug]/page.tsx'},
            },
        }
        self.assertEqual(self.run_hook('concepts-write-hook.sh', payload), {})
        calls = self.calls(['concept', 'hints'])
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]['args'], ['concept', 'hints', 'src/app/%5Bslug]/page.tsx', '--session', 'conv-edit', '--limit', '5'])
        self.assertTrue(os.path.samefile(calls[0]['cwd'], self.workspace))

        flushed = self.run_hook('flush-context-hook.sh', {'conversationId': 'conv-edit', 'hookEventName': 'PreInvocation'})
        text = '\n'.join(self.injected_messages(flushed))
        self.assertIn('concept:///Rule.md\tPreserve the contract — always.', text)
        self.assertIn('why: Callers depend on it.', text)

        # Second flush finds an empty queue.
        self.assertEqual(
            self.run_hook('flush-context-hook.sh', {'conversationId': 'conv-edit', 'hookEventName': 'PreInvocation'}),
            {},
        )

    def test_concept_write_skips_errors_and_failures_gracefully(self):
        base = {
            'conversationId': 'conv-err',
            'cwd': str(self.workspace),
            'toolCall': {'name': 'write_file', 'args': {'Path': 'a.py'}},
        }
        self.assertEqual(self.run_hook('concepts-write-hook.sh', {**base, 'error': 'permission denied'}), {})
        self.assertEqual(self.calls(['concept', 'hints']), [])
        for mode in ('failure', 'malformed', 'empty'):
            with self.subTest(mode=mode):
                self.assertEqual(self.run_hook('concepts-write-hook.sh', base, HOOK_MODE=mode), {})
        self.assertEqual(self.run_hook('concepts-write-hook.sh', 'not json'), {})
        self.assertEqual(self.run_hook('flush-context-hook.sh', {'conversationId': 'conv-err'}), {})

    # PostToolUse (read) -> PreInvocation (flush) vocabulary hints

    def test_vocabulary_read_slices_file_including_large_files_above_64kib(self):
        big_file = self.workspace / 'big.py'
        # >100 KiB to verify sed | head -c 65536 does not fail under pipefail with SIGPIPE.
        lines = [f'line_{i:04d} = "DirtySweep token payload padding 0123456789"\n' for i in range(1, 2500)]
        big_file.write_text(''.join(lines), encoding='utf-8')
        payload = {
            'conversationId': 'conv-read',
            'cwd': str(self.workspace),
            'workspacePaths': [str(self.workspace)],
            'hookEventName': 'PostToolUse',
            'toolCall': {
                'name': 'read_file',
                'args': {'Path': str(big_file), 'StartLine': 10, 'EndLine': 2400},
            },
        }
        self.assertEqual(self.run_hook('vocabulary-read-hook.sh', payload), {})
        calls = self.calls(['vocabulary', 'hints'])
        self.assertEqual(len(calls), 1)
        self.assertTrue(calls[0]['stdin'].startswith('line_0010 ='))
        self.assertLessEqual(len(calls[0]['stdin'].encode('utf-8')), 65536)

        flushed = self.run_hook('flush-context-hook.sh', {'conversationId': 'conv-read'})
        self.assertIn('DirtySweep [engine]', '\n'.join(self.injected_messages(flushed)))

    def test_vocabulary_read_skips_binary_files_and_errors(self):
        png = self.workspace / 'img.png'
        png.write_bytes(b'\x89PNG\r\n\x1a\n' + b'\x00' * 32)
        nul = self.workspace / 'data.txt'
        nul.write_bytes(b'hello\x00world')
        for target in (png, nul):
            payload = {
                'conversationId': 'conv-bin',
                'cwd': str(self.workspace),
                'toolCall': {'name': 'read_file', 'args': {'Path': str(target)}},
            }
            self.assertEqual(self.run_hook('vocabulary-read-hook.sh', payload), {})
        self.assertEqual(self.calls(['vocabulary', 'hints']), [])

    # PostToolUse (worktree track + worktree command)

    def test_worktree_track_runs_in_background_and_skips_errors(self):
        target = str(self.workspace / 'src' / 'A.cs')
        payload = {
            'conversationId': 'conv-wt',
            'cwd': str(self.workspace),
            'workspacePaths': [str(self.workspace)],
            'toolCall': {'name': 'edit_file', 'args': {'Path': target}},
        }
        self.assertEqual(self.run_hook('worktree-track-hook.sh', payload), {})
        deadline = time.monotonic() + 3
        while not self.calls(['worktree', 'track']) and time.monotonic() < deadline:
            time.sleep(0.05)
        calls = self.calls(['worktree', 'track'])
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]['args'], ['worktree', 'track', target, '--session', 'conv-wt'])

        self.log.unlink(missing_ok=True)
        self.assertEqual(self.run_hook('worktree-track-hook.sh', {**payload, 'error': 'failed'}), {})
        time.sleep(0.2)
        self.assertEqual(self.calls(['worktree', 'track']), [])

    def test_worktree_command_only_calls_rql_on_worktree_add_including_multiline(self):
        ignored = {
            'conversationId': 'conv-cmd',
            'cwd': str(self.workspace),
            'workspacePaths': [str(self.workspace)],
            'toolCall': {'name': 'run_command', 'args': {'CommandLine': 'git worktree list'}},
        }
        self.assertEqual(self.run_hook('worktree-command-hook.sh', ignored), {})
        self.assertEqual(self.calls(['worktree', 'check']), [])

        cmd = 'cd repo\ngit worktree add ../wt-feat -b feat/x\n'
        added = {
            'conversationId': 'conv-cmd',
            'cwd': str(self.workspace),
            'workspacePaths': [str(self.workspace)],
            'toolCall': {'name': 'run_command', 'args': {'CommandLine': cmd}},
        }
        self.assertEqual(self.run_hook('worktree-command-hook.sh', added), {})
        calls = self.calls(['worktree', 'check'])
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]['args'], ['worktree', 'check', '--command', cmd, '--session', 'conv-cmd'])

        flushed = self.run_hook('flush-context-hook.sh', {'conversationId': 'conv-cmd'})
        self.assertIn('worktree:///feat', '\n'.join(self.injected_messages(flushed)))

    # End-to-end hooks.json launcher check from a path with spaces

    def test_every_hooks_json_command_runs_from_plugin_root_with_spaces(self):
        plugin_copy = self.home / 'plugin root with spaces' / 'repoql'
        shutil.copytree(PLUGIN / 'scripts', plugin_copy / 'scripts')
        shutil.copy2(PLUGIN / 'hooks.json', plugin_copy / 'hooks.json')
        sample_file = self.workspace / 'sample.py'
        sample_file.write_text('DirtySweep = 1\n', encoding='utf-8')
        payloads = {
            './scripts/session-start.sh': self.session_payload(),
            './scripts/worktree-track-hook.sh': {
                'conversationId': 'conv-launch',
                'cwd': str(self.workspace),
                'workspacePaths': [str(self.workspace)],
                'toolCall': {'name': 'edit_file', 'args': {'Path': str(sample_file)}},
            },
            './scripts/concepts-write-hook.sh': {
                'conversationId': 'conv-launch',
                'cwd': str(self.workspace),
                'workspacePaths': [str(self.workspace)],
                'toolCall': {'name': 'edit_file', 'args': {'Path': str(sample_file)}},
            },
            './scripts/vocabulary-read-hook.sh': {
                'conversationId': 'conv-launch',
                'cwd': str(self.workspace),
                'workspacePaths': [str(self.workspace)],
                'toolCall': {'name': 'read_file', 'args': {'Path': str(sample_file)}},
            },
            './scripts/worktree-command-hook.sh': {
                'conversationId': 'conv-launch',
                'cwd': str(self.workspace),
                'workspacePaths': [str(self.workspace)],
                'toolCall': {'name': 'run_command', 'args': {'CommandLine': 'git worktree add ../wt'}},
            },
            './scripts/flush-context-hook.sh': {
                'conversationId': 'conv-launch',
                'hookEventName': 'PreInvocation',
            },
        }
        hooks = json.loads((plugin_copy / 'hooks.json').read_text(encoding='utf-8'))
        commands = []
        for spec in hooks.values():
            for event, entries in spec.items():
                if event in {'SessionStart', 'PreInvocation', 'PostInvocation', 'Stop'}:
                    commands.extend(h['command'] for h in entries)
                elif event in {'PreToolUse', 'PostToolUse'}:
                    for group in entries:
                        commands.extend(h['command'] for h in group['hooks'])

        env = {**self.env, 'PLUGIN_ROOT': str(plugin_copy)}
        for cmd in commands:
            with self.subTest(command=cmd):
                self.assertIn(cmd, payloads)
                result = subprocess.run(
                    ['sh', '-c', cmd],
                    input=json.dumps(payloads[cmd]),
                    text=True,
                    encoding='utf-8',
                    capture_output=True,
                    env=env,
                    cwd=plugin_copy,
                    timeout=15,
                )
                self.assertEqual((result.returncode, result.stderr), (0, ''), result.stdout)
                parsed = json.loads(result.stdout)
                if cmd == './scripts/flush-context-hook.sh':
                    text = '\n'.join(self.injected_messages(parsed))
                    self.assertIn('concept:///Rule.md', text)
                    self.assertIn('DirtySweep [engine]', text)
                    self.assertIn('worktree:///feat', text)


if __name__ == '__main__':
    unittest.main()
