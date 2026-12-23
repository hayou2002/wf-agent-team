"""Exercise the distributed checker with an isolated home, no installation or network."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class TeamRecipe(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = Path(home.name)
        self.env = dict(os.environ, HOME=home.name, USERPROFILE=home.name, PYTHONUTF8='1')

    def check_status(self, *args, blocked):
        result = subprocess.run([sys.executable, '-B', str(ROOT/'scripts/check_deps.py'),
                                 '--no-run', '--json', *args], env=self.env,
                                capture_output=True, encoding='utf8', timeout=30)
        self.assertEqual(result.returncode, int(bool(blocked)), result.stderr)
        rows = json.loads(result.stdout)['dependencies']
        self.assertEqual({r['name'] for r in rows if r['blocked']}, set(blocked))
        return {r['name']:r for r in rows}

    def record(self, name, blocked, stage='verified'):
        proof = self.home/name
        proof.write_text('simulated '+stage, encoding='utf8')
        return self.check_status('--record', name, '--stage', stage, '--fingerprint',
                                 self.rows[name]['fingerprint'], '--evidence', str(proof), blocked=blocked)

    def test_missing_role_and_denied_write(self):
        self.rows = self.check_status('--bootstrap', blocked=['dispatch','collect'])
        self.record('dispatch', ['dispatch','collect'], 'failed')
        self.record('dispatch', ['collect'])
        self.record('collect', [])
        self.record('scoped-write', [], 'failed')
        self.check_status('--need', 'scoped-write', blocked=['scoped-write'])
        self.check_status('--need', 'oil-plan', blocked=['oil-plan'])
        self.check_status('--need', 'oil-delegate', blocked=[])
        self.check_status('--full', blocked=['scoped-write','oil-explore','oil-code-review','oil-plan','oil-bug-fix'])

    def test_selective_expiry_and_new_host(self):
        self.rows = self.check_status('--status', blocked=['dispatch','collect'])
        self.record('dispatch',['collect'])
        self.record('collect',[])
        self.check_status('--host','other',blocked=['dispatch','collect'])
        (self.home/'collect').write_text('changed',encoding='utf8')
        rows = self.check_status('--status',blocked=['collect'])
        self.assertTrue(rows['dispatch']['verified'])
        self.assertEqual(rows['collect']['stage'],'stale')
        self.env['WF_HOST_REVISION']='new-permissions'
        self.check_status('--status',blocked=['dispatch','collect'])

    def test_templates_keep_review_and_consultation(self):
        import re
        expected = {'Explorer', 'Artisan', 'Designer', 'Programer'}
        templates = list((ROOT/'agents').glob('*.toml'))
        self.assertEqual({p.stem for p in templates}, expected)
        for p in templates:
            text = p.read_text(encoding='utf8')
            self.assertIn('name = "'+p.stem+'"', text)
            instructions = text.split('developer_instructions = """', 1)[1].lower()
            for term in ('review', 'consult', 'read-only', 'do not spawn subagents'):
                self.assertIn(term, instructions, p.stem)
        for doc in [ROOT/'SKILL.md', ROOT/'README.md', *(ROOT/'references').rglob('*.md')]:
            for role in re.findall(r'agents/([A-Za-z]+)\.toml', doc.read_text(encoding='utf8')):
                self.assertIn(role, expected)

    def test_templates_are_not_runtime_dependencies(self):
        self.rows = self.check_status('--bootstrap', blocked=['dispatch', 'collect'])
        self.record('dispatch', ['collect'])
        self.record('collect', [])
        self.assertFalse({'Explorer', 'Artisan', 'Designer', 'Programer'} & self.rows.keys())
        self.check_status('--need', 'oil-code-review', blocked=['oil-code-review'])
        self.check_status('--status', blocked=[])

    def test_only_needed_routes_and_no_reverse_dependency(self):
        self.rows = self.check_status('--status', blocked=['dispatch','collect'])
        self.assertEqual({k for k,r in self.rows.items() if r['layer']=='core'}, {'dispatch','collect'})
        self.assertFalse(any(r['layer']=='unclassified' for r in self.rows.values()))
        self.assertFalse({'wf-maker','wf-vibecode'} & self.rows.keys())
        self.assertEqual(self.rows['oil-delegate']['layer'], 'optional')
        self.record('dispatch',['collect'])
        self.record('collect',[])
        self.record('scoped-write',[])
        self.check_status('--need','scoped-write',blocked=[])
        combined=self.check_status('--need','scoped-write','--need','oil-code-review',blocked=['oil-code-review'])
        self.assertTrue(combined['scoped-write']['verified'])
        self.assertFalse(combined['oil-plan']['blocked'])
        self.assertFalse(combined['oil-explore']['blocked'])

    def test_recipe_and_manual_agree(self):
        import re
        data=json.loads((ROOT/'sources.json').read_text(encoding='utf8'))
        manual=(ROOT/'references/playbook.md').read_text(encoding='utf8')
        expected={d['name'] for d in data['sources'] if d['dependency']=='conditional' and d['provider_type']=='skill'}
        self.assertEqual(set(re.findall(r'`(oil-[a-z-]+)`',manual)), expected)
        entry=(ROOT/'SKILL.md').read_text(encoding='utf8')
        self.assertFalse(any(name in entry for name in expected))
        self.assertIn('scoped-write',entry)

    def test_public_sources(self):
        data=json.loads((ROOT/'sources.json').read_text(encoding='utf8'))
        self.assertEqual(set(data['core_routes']), {'dispatch','collect'})
        for item in data['sources']:
            self.assertFalse({'config_status','observed'} & item.keys())
            if item['provider_type']=='skill':
                self.assertEqual(item['version_policy'],'latest')
                self.assertFalse({'commit','version'} & item['source'].keys())
        self.check_status('--portable',blocked=[])
