"""Verify the Antigravity uplink plugin's packaging and remote-only parity with plugins/repoql-uplink."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent.parent
UPLINK_EXEMPLAR = ROOT / 'plugins' / 'repoql-uplink'
AGY_LOCAL = ROOT / 'plugins' / 'repoql-antigravity'
PLUGIN = ROOT / 'plugins' / 'repoql-uplink-antigravity'

# Official Antigravity plugin manifest schema top-level keys (https://antigravity.google/schemas/v1/plugin.json).
ALLOWED_MANIFEST_KEYS = {
    '$schema', 'name', 'displayName', 'description', 'version', 'disabled',
    'logo', 'suggestedPrompts', 'skills', 'author', 'homepage', 'repository',
    'license', 'keywords', 'extensions',
}

# Skills whose frontmatter/content is adapted for Antigravity rather than copied verbatim from repoql-uplink.
ADAPTED_FROM_AGY_LOCAL = {'research', 'skill-builder'}
OWNED_SKILLS = {'troubleshooting-repoql'}

# Tools only a local host serves; the remote uplink connection never offers them.
LOCAL_ONLY_TOOLS = ('import(', 'execute(', 'command(', 'capture_concept(', 'capture_vocabulary(')


def files_under(directory):
    return {
        path.relative_to(directory).as_posix(): path.read_bytes()
        for path in directory.rglob('*')
        if path.is_file()
    }


def skill_names(plugin):
    return {path.name for path in (plugin / 'skills').iterdir() if path.is_dir()}


def split_frontmatter(text):
    parts = text.split('---\n', 2)
    if len(parts) != 3 or parts[0] != '':
        return None, text
    return parts[1], parts[2]


class AntigravityUplinkPluginTests(unittest.TestCase):
    def test_plugin_json_conforms_to_antigravity_schema(self):
        manifest = json.loads((PLUGIN / 'plugin.json').read_text(encoding='utf-8'))
        exemplar_manifest = json.loads((UPLINK_EXEMPLAR / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))
        self.assertTrue(set(manifest).issubset(ALLOWED_MANIFEST_KEYS), set(manifest) - ALLOWED_MANIFEST_KEYS)
        self.assertEqual(manifest['name'], 'repoql-uplink')
        self.assertRegex(manifest['name'], r'^[a-z0-9]+(-[a-z0-9]+)*$')
        self.assertEqual(manifest['displayName'], 'RepoQL Uplink')
        self.assertEqual(manifest['version'], exemplar_manifest['version'])
        self.assertTrue(manifest['description'])
        self.assertEqual(manifest['logo'], 'assets/icon.svg')
        self.assertTrue((PLUGIN / manifest['logo']).is_file())
        self.assertEqual(len(manifest['suggestedPrompts']), 3)
        for prompt in manifest['suggestedPrompts']:
            self.assertTrue(prompt.strip())
        self.assertEqual(manifest['author']['name'], 'Clanker Gear Limited')
        self.assertTrue(manifest['author']['url'].startswith('https://'))
        self.assertTrue(manifest['homepage'].startswith('https://'))
        self.assertEqual(manifest['repository'], 'https://github.com/RepoQL/RepoQL')
        self.assertEqual(manifest['license'], 'MIT')

    def test_connects_to_one_remote_endpoint_and_starts_nothing(self):
        config = json.loads((PLUGIN / 'mcp_config.json').read_text(encoding='utf-8'))
        servers = config['mcpServers']
        self.assertEqual(list(servers), ['repoql-uplink'])
        self.assertEqual(servers['repoql-uplink'], {'url': 'https://mcp.repoql.com/uplink'})
        self.assertFalse((PLUGIN / 'hooks.json').exists())
        self.assertFalse((PLUGIN / 'hooks').exists())
        self.assertFalse((PLUGIN / 'scripts').exists())

    def test_assets_and_license_match_uplink_exemplar(self):
        self.assertEqual((PLUGIN / 'LICENSE').read_bytes(), (UPLINK_EXEMPLAR / 'LICENSE').read_bytes())
        # The Claude directory reads the exemplar's PNG from .claude-plugin; its SVG stays in assets.
        for name, exemplar in (('icon.svg', 'assets/icon.svg'), ('icon.png', '.claude-plugin/icon.png')):
            with self.subTest(asset=name):
                self.assertEqual(
                    (PLUGIN / 'assets' / name).read_bytes(),
                    (UPLINK_EXEMPLAR / exemplar).read_bytes(),
                )

    def test_rules_agents_md_is_plain_markdown_and_teaches_remote_uplink_workflow(self):
        text = (PLUGIN / 'rules' / 'AGENTS.md').read_text(encoding='utf-8')
        self.assertFalse(text.startswith('---'))
        self.assertIn('uplinks()', text)
        self.assertIn('uplink="', text)
        for call in LOCAL_ONLY_TOOLS:
            with self.subTest(call=call):
                self.assertNotIn(call, text)

    def test_skills_match_uplink_exemplar_with_antigravity_frontmatter(self):
        self.assertEqual(skill_names(PLUGIN), skill_names(UPLINK_EXEMPLAR))
        for name in sorted(skill_names(PLUGIN)):
            with self.subTest(skill=name):
                self.assertFalse((PLUGIN / 'skills' / name / 'meta').exists())
                text = (PLUGIN / 'skills' / name / 'SKILL.md').read_text(encoding='utf-8')
                front, _ = split_frontmatter(text)
                self.assertIsNotNone(front)
                self.assertNotIn('tags:', front)
                names = [line.split(':', 1)[1].strip().strip('"') for line in front.splitlines() if line.startswith('name:')]
                self.assertEqual(names, [name])
                if name in ADAPTED_FROM_AGY_LOCAL:
                    self.assertEqual(
                        files_under(PLUGIN / 'skills' / name),
                        files_under(AGY_LOCAL / 'skills' / name),
                    )
                elif name not in OWNED_SKILLS:
                    self.assertEqual(
                        files_under(PLUGIN / 'skills' / name),
                        files_under(UPLINK_EXEMPLAR / 'skills' / name),
                    )

    def test_owned_troubleshooting_skill_is_self_contained_and_targets_antigravity(self):
        text = (PLUGIN / 'skills' / 'troubleshooting-repoql' / 'SKILL.md').read_text(encoding='utf-8')
        self.assertNotIn('## Load', text)
        self.assertNotIn('help:///skills/', text)
        self.assertFalse((PLUGIN / 'skills' / 'troubleshooting-repoql' / 'references').exists())
        self.assertIn('Antigravity', text)
        self.assertIn('https://mcp.repoql.com/uplink', text)

    def test_agents_keep_uplink_bodies_with_antigravity_frontmatter(self):
        exemplar_agents = sorted(path.name for path in (UPLINK_EXEMPLAR / 'agents').glob('*.md'))
        plugin_agents = sorted(path.name for path in (PLUGIN / 'agents').glob('*.md'))
        self.assertEqual(plugin_agents, exemplar_agents)
        self.assertEqual(
            (PLUGIN / 'agents' / 'researcher.md').read_bytes(),
            (AGY_LOCAL / 'agents' / 'researcher.md').read_bytes(),
        )
        for name in plugin_agents:
            with self.subTest(agent=name):
                front, body = split_frontmatter((PLUGIN / 'agents' / name).read_text(encoding='utf-8'))
                _, exemplar_body = split_frontmatter((UPLINK_EXEMPLAR / 'agents' / name).read_text(encoding='utf-8'))
                self.assertIsNotNone(front)
                self.assertIn('subagent: true', front)
                self.assertIn('mainAgent: false', front)
                self.assertIn('tools:', front)
                self.assertNotIn('model:', front)
                self.assertNotIn('$ARGUMENTS', body)
                self.assertEqual(body, exemplar_body)

        dora = (PLUGIN / 'agents' / 'dora-the-codebase-explorer.md').read_text(encoding='utf-8')
        self.assertIn('uplinks()', dora)
        self.assertIn('uplink="', dora)
        for call in LOCAL_ONLY_TOOLS:
            with self.subTest(call=call):
                self.assertNotIn(call, dora)

    def test_no_symlinks_or_personal_paths(self):
        for path in PLUGIN.rglob('*'):
            self.assertFalse(path.is_symlink(), str(path.relative_to(PLUGIN)))
            if path.is_file() and path.suffix not in {'.png', '.jpg', '.jpeg', '.webp'}:
                text = path.read_text(encoding='utf-8')
                self.assertNotRegex(text, r'/Users/[^/\s]+', str(path.relative_to(PLUGIN)))


if __name__ == '__main__':
    unittest.main()
