"""Every plugin ships the full text of its skills: no skill fetches its instructions at run time.

Plugin directories refuse a plugin whose instructions come from a server, because the text an agent follows was
then never in the version that was reviewed. scripts/inline-skills.mjs writes the skills from their sources; these
tests fail when a skill goes back to loading its text through RepoQL, or points at a file the plugin does not ship.
"""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parent.parent
SKILL_ROOTS = sorted([*(ROOT / 'plugins').glob('*/skills'), ROOT / 'clawdbot' / 'skills'])
ROUTES = {'findings': 'findings', 'flow': 'flow', 'north-star': 'north-star', 'plan': 'plan', 'system-design': 'design'}
# A path that leaves the file's own folder, as the skills write them: `../skill/file.md` or `../../skill/`.
LEAVING = re.compile(r'(?<![\w./])((?:\.\./)+[A-Za-z0-9_./-]*)')


def markdown_under(folder):
    return sorted(folder.rglob('*.md'))


class InlinedSkills(unittest.TestCase):
    def test_every_plugin_with_skills_is_covered(self):
        self.assertGreaterEqual(len(SKILL_ROOTS), 8, SKILL_ROOTS)

    def test_no_skill_loads_its_text_through_repoql(self):
        for root in SKILL_ROOTS:
            for path in markdown_under(root):
                with self.subTest(file=str(path.relative_to(ROOT))):
                    self.assertNotIn('help:///skills/', path.read_text(encoding='utf-8'))

    def test_every_skill_carries_a_body_of_its_own(self):
        for root in SKILL_ROOTS:
            for skill in sorted(path for path in root.iterdir() if path.is_dir()):
                with self.subTest(skill=str(skill.relative_to(ROOT))):
                    text = (skill / 'SKILL.md').read_text(encoding='utf-8')
                    body = text.split('---', 2)[2]
                    if skill.name in ROUTES:
                        self.assertIn(f'../effective-markdown/{ROUTES[skill.name]}/', body)
                    else:
                        self.assertGreater(len(body.splitlines()), 30, 'a stub, not the skill')

    def test_a_path_that_leaves_its_folder_reaches_a_file_the_plugin_ships(self):
        for root in SKILL_ROOTS:
            for path in markdown_under(root):
                for target in LEAVING.findall(path.read_text(encoding='utf-8')):
                    literal = re.split(r'[*<]', target)[0]
                    resolved = (path.parent / literal).resolve()
                    # Only paths that stay inside this plugin's skills are the skill's own references.
                    if root.resolve() not in resolved.parents and resolved != root.resolve():
                        continue
                    with self.subTest(file=str(path.relative_to(ROOT)), target=target):
                        self.assertTrue(resolved.exists(), f'{target} resolves to nothing')

    def test_no_link_leaves_the_skills_the_plugin_ships(self):
        # A help page beside the skills is named by its help:/// address; a relative link to it reaches nothing here.
        link = re.compile(r'\]\(((?:\.\./)+[^)#\s]+)')
        for root in SKILL_ROOTS:
            for path in markdown_under(root):
                text = path.read_text(encoding='utf-8')
                with self.subTest(file=str(path.relative_to(ROOT))):
                    self.assertIsNone(re.search(r'^@help:///', text, re.M), 'a transclusion only RepoQL.Core resolves')
                    for target in link.findall(text):
                        resolved = (path.parent / target).resolve()
                        self.assertIn(root.resolve(), resolved.parents, f'{target} leaves the plugin')

    def test_route_skills_reach_the_guides_they_name(self):
        for root in SKILL_ROOTS:
            for name, folder in ROUTES.items():
                if not (root / name).exists():
                    continue
                with self.subTest(skill=str((root / name).relative_to(ROOT))):
                    self.assertTrue((root / 'effective-markdown' / 'SKILL.md').is_file())
                    self.assertTrue(list((root / 'effective-markdown' / folder).glob('*.md')))


if __name__ == '__main__':
    unittest.main()
