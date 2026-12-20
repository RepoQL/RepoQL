"""The ChatGPT package of RepoQL Uplink meets the limits OpenAI's plugin directory publishes.

The limits are the ones stated at https://developers.openai.com/plugins/deploy/submission and
https://developers.openai.com/plugins/build/plugins. The directory checks them again on upload; these tests
fail first, and name the field.
"""
import json
from pathlib import Path
import re
import struct
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / 'plugins' / 'repoql-uplink-chatgpt'
MANIFEST = json.loads((PLUGIN / 'plugin.json').read_text(encoding='utf-8'))
OPENAI = MANIFEST['extensions']['com.openai']
INTERFACE = OPENAI['interface']
SERVERS = json.loads((PLUGIN / 'mcp.json').read_text(encoding='utf-8'))['mcpServers']
LISTING_URLS = ('websiteURL', 'supportURL', 'privacyPolicyURL', 'termsOfServiceURL')
# The tools the shared uplink endpoint serves; every one is read-only.
TOOLS = {'uplinks', 'explore', 'read', 'query', 'explain', 'discover_vocabulary'}


def luminance(color):
    channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(left, right):
    lighter, darker = sorted((luminance(left), luminance(right)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def is_public_https(url, limit):
    return url.startswith('https://') and len(url) <= limit and '@' not in url and '#' not in url


class Manifest(unittest.TestCase):
    def test_identity_is_portable_and_versioned(self):
        self.assertEqual(MANIFEST['$schema'], 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json')
        self.assertRegex(MANIFEST['name'], r'^[a-z0-9]+(-[a-z0-9]+)*$')
        self.assertLessEqual(len(MANIFEST['name']), 64)
        self.assertRegex(MANIFEST['version'], r'^\d+\.\d+\.\d+$')
        self.assertLessEqual(len(MANIFEST['description']), 4000)
        self.assertLessEqual(len(MANIFEST['author']['name']), 120)
        self.assertLessEqual(len(MANIFEST['keywords']), 25)
        # The directory reads the portable manifest; a second one in .codex-plugin would be ignored, not merged.
        self.assertFalse((PLUGIN / '.codex-plugin').exists())

    def test_listing_text_fits_its_limits(self):
        self.assertLessEqual(len(INTERFACE['displayName']), 30)
        self.assertLessEqual(len(INTERFACE['shortDescription']), 30)
        self.assertLessEqual(len(INTERFACE['longDescription']), 4000)
        self.assertLessEqual(len(INTERFACE['developerName']), 80)
        self.assertTrue(INTERFACE['category'])
        self.assertLessEqual(len(INTERFACE['capabilities']), 20)
        for capability in INTERFACE['capabilities']:
            self.assertLessEqual(len(capability), 120)
        prompts = INTERFACE['defaultPrompt']
        self.assertLessEqual(len(prompts), 3)
        self.assertEqual(len(set(prompts)), len(prompts))
        for prompt in prompts:
            self.assertLessEqual(len(prompt), 128)
            self.assertNotIn('@', prompt)

    def test_name_does_not_append_what_the_directory_forbids(self):
        for name in (MANIFEST['name'], INTERFACE['displayName']):
            self.assertNotRegex(name.lower(), r'(mcp|plugin|server)$')

    def test_every_listing_link_an_mcp_review_needs_is_a_public_https_url(self):
        for field in LISTING_URLS:
            with self.subTest(field=field):
                self.assertTrue(is_public_https(INTERFACE[field], 1024), INTERFACE.get(field))

    def test_brand_colors_meet_the_contrast_the_directory_asks_for(self):
        self.assertRegex(INTERFACE['brandColor'], r'^#[0-9A-Fa-f]{6}$')
        self.assertRegex(INTERFACE['brandColorDark'], r'^#[0-9A-Fa-f]{6}$')
        self.assertGreaterEqual(contrast(INTERFACE['brandColor'], '#ffffff'), 2)
        self.assertGreaterEqual(contrast(INTERFACE['brandColorDark'], '#212121'), 2)

    def test_icons_ship_in_the_package_and_are_square(self):
        for field in ('logo', 'composerIcon'):
            with self.subTest(field=field):
                self.assertTrue(INTERFACE[field].startswith('./'))
                path = PLUGIN / INTERFACE[field]
                self.assertTrue(path.is_file(), path)
                self.assertLessEqual(path.stat().st_size, 5 * 1024 * 1024)
                if path.suffix == '.png':
                    width, height = struct.unpack('>II', path.read_bytes()[16:24])
                else:
                    box = re.search(r'viewBox="0 0 (\d+) (\d+)"', path.read_text(encoding='utf-8'))
                    width, height = int(box.group(1)), int(box.group(2))
                self.assertEqual(width, height)
                self.assertGreaterEqual(width, 48)
                self.assertLessEqual(width, 4096)


class Package(unittest.TestCase):
    def test_carries_nothing_the_public_directory_refuses(self):
        for refused in ('hooks', 'scripts', '.app.json', '.mcp.json', 'agents'):
            self.assertFalse((PLUGIN / refused).exists(), refused)
        self.assertNotIn('hooks', OPENAI)
        self.assertNotIn('apps', OPENAI)
        text = (PLUGIN / 'plugin.json').read_text(encoding='utf-8')
        self.assertNotIn('test_credentials', text)
        self.assertNotIn('reviewer_instructions', text)

    def test_connects_to_one_remote_server_with_oauth_and_no_fixed_credential(self):
        self.assertEqual(list(SERVERS), ['repoql-uplink'])
        server = SERVERS['repoql-uplink']
        self.assertEqual(server['type'], 'streamable-http')
        self.assertEqual(server['url'], 'https://mcp.repoql.com/uplink')
        self.assertFalse(server.get('headers'))
        auth = server['extensions']['com.openai']['auth']
        self.assertEqual(auth['type'], 'oauth')
        self.assertEqual(auth['client'], {'mode': 'dcr'})
        for field in ('authorizationUrl', 'tokenUrl', 'registrationUrl'):
            with self.subTest(field=field):
                self.assertTrue(is_public_https(auth[field], 2048), auth.get(field))
        self.assertNotIn('secret', json.dumps(server).lower())

    def test_every_skill_is_named_for_its_folder_and_fetches_nothing(self):
        skills = sorted(path for path in (PLUGIN / 'skills').iterdir() if path.is_dir())
        self.assertTrue(skills)
        for skill in skills:
            with self.subTest(skill=skill.name):
                text = (skill / 'SKILL.md').read_text(encoding='utf-8')
                front = text.split('---', 2)[1]
                self.assertEqual(re.findall(r'^name: (.+)$', front, re.M), [skill.name])
                self.assertRegex(front, r'(?m)^description: .+$')
                self.assertNotIn('help:///skills/', text)
                for other in ('Claude', 'claude.ai', 'Cursor'):
                    self.assertNotIn(other, text)

    def test_shared_connector_uses_the_issuer_authorization_endpoint_and_links_the_guide(self):
        guide = 'https://repoql.com/uplink/'
        auth = SERVERS['repoql-uplink']['extensions']['com.openai']['auth']
        self.assertEqual(MANIFEST['homepage'], guide)
        self.assertEqual(INTERFACE['websiteURL'], guide)
        self.assertEqual(auth['authorizationUrl'], auth['authorizationServerBase'] + '/oauth2/authorize')
        self.assertEqual(auth['authorizationServerBase'], 'https://login.repoql.ai')
        self.assertEqual(auth['registrationUrl'], 'https://login.repoql.ai/oauth2/register')
        self.assertEqual(auth['tokenUrl'], 'https://login.repoql.ai/oauth2/token')
        self.assertEqual(auth['resource'], SERVERS['repoql-uplink']['url'])

    def test_the_onboarding_skill_is_in_the_package(self):
        self.assertTrue((PLUGIN / OPENAI['onboardingSkill']).is_file())


class Review(unittest.TestCase):
    def test_carries_the_cases_an_mcp_review_asks_for(self):
        cases = OPENAI['review']['test_cases']
        self.assertEqual(len(cases['positive']), 5)
        self.assertEqual(len(cases['negative']), 3)
        for case in cases['positive']:
            with self.subTest(prompt=case['prompt']):
                self.assertTrue(case['description'] and case['expected_behavior'])
                self.assertIsInstance(case['tools_triggered'], str)
                names = {name.strip() for name in case['tools_triggered'].split(',')}
                self.assertLessEqual(names, TOOLS)
        for case in cases['negative']:
            with self.subTest(prompt=case['prompt']):
                self.assertTrue(case['description'] and case['prompt'])
        prompts = [case['prompt'] for case in cases['positive'] + cases['negative']]
        self.assertEqual(len(set(prompts)), len(prompts))

    def test_package_does_not_promise_a_sign_in_default(self):
        paths = [PLUGIN / 'plugin.json', PLUGIN / 'README.md', *(PLUGIN / 'skills').glob('*/SKILL.md')]
        for path in paths:
            with self.subTest(file=path.name):
                self.assertNotRegex(path.read_text(encoding='utf-8'), r'(?i)\b(default uplink|sign-in default|default chosen at sign-in)\b')

    def test_declares_no_commerce(self):
        self.assertIs(OPENAI['review']['commerce'], False)


if __name__ == '__main__':
    unittest.main()
