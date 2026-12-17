"""Offline checks for HubSoft. With a pinned siboot X ZIP, also check the web adapter."""
from pathlib import Path
import hashlib
import json
import os
import re
import runpy
import subprocess
import tempfile
import threading
import unittest
import zipfile
from types import SimpleNamespace

root = Path(__file__).resolve().parents[1]
loader = root / 'assets/hubsoft-engine-start.py'
launch = runpy.run_path(str(loader))
browser = (root / 'assets/hubsoft-engine-install.js').read_text()

class GuideTests(unittest.TestCase):
    def test_artifacts_match(self):
        digest = hashlib.sha256(loader.read_bytes()).hexdigest()
        self.assertIn(digest, browser)
        self.assertIn('?v=' + digest[:12], browser)
        self.assertLess(loader.stat().st_size, 32768)
        app = next(a for a in json.loads((root / 'source.json').read_text())['apps'] if a['bundleIdentifier'] == launch['ENGINE_ID'])
        version = app['versions'][0]
        self.assertEqual(launch['ENGINE'], (version['downloadURL'], version['size'], version['sha256']))
        for file in re.findall("guide:'([a-z]+)'", browser):
            self.assertTrue((root / ('assets/guide-' + file + '.mp4')).is_file())

    def test_trust_requires_completed_install(self):
        opened = []
        app = SimpleNamespace(lock=threading.Lock(), i={'run': {}}, open_app=lambda url: opened.append(url) or True)
        web = SimpleNamespace(action=lambda *args: 'original', pkgutil=None)
        launch['enable_pairing_settings'](web)
        def dispatch(key):
            return web.action(app, {'action': key, 'url': 'https://example.invalid'}, None)
        self.assertEqual(dispatch('check'), 'original')
        for action in ('hubsoft_pairing_settings', 'hubsoft_trust', 'hubsoft_engine', 'hubsoft_developer'):
            self.assertFalse(dispatch(action)['ok'])
        self.assertEqual(opened, [])
        app.i['pairing'] = {'code': None}
        self.assertTrue(dispatch('hubsoft_pairing_settings')['ok'])
        app.i['pairing'] = None
        app.i['run']['done'] = {'hubsoft': True}
        for action in ('hubsoft_trust','hubsoft_engine'):
            self.assertTrue(dispatch(action)['ok'])
        self.assertEqual(opened, ['settings-navigation://com.apple.Settings.PrivacyAndSecurity/DEVELOPER_MODE',
                                  'settings-navigation://com.apple.Settings.General/ManagedConfigurationList',
                                  'hubsoftengine://dashboard'])

    def test_unsupported_settings_link(self):
        opened = []
        app = SimpleNamespace(lock=threading.Lock(), i={'pairing': {'code':None}},
                              open_app=lambda url: opened.append(url) or False)
        web = SimpleNamespace(action=None, pkgutil=None)
        launch['enable_pairing_settings'](web)
        result = web.action(app, {'action':'hubsoft_pairing_settings'}, None)
        self.assertFalse(result['ok'])
        self.assertIn('Privacy e sicurezza', result['message'])
        self.assertTrue(all('App-prefs' not in url and '.Apps' not in url for url in opened))

    def test_bad_zip_does_not_replace_previous_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            original = Path(tmp) / 'Engine.ipa'
            original.write_bytes(b'old')
            other = Path(tmp) / 'broken'
            other.write_bytes(b'new')
            with self.assertRaises(ValueError):
                launch['obtain'](original, (other.as_uri(), 3, '0' * 64))
            self.assertEqual(original.read_bytes(), b'old')
            self.assertEqual(len(list(Path(tmp).iterdir())), 2)

    @unittest.skipUnless(os.getenv('SIBOOTX_ZIP'), 'Set SIBOOTX_ZIP to the pinned runtime')
    def test_guide_matches_upstream(self):
        runtime = Path(os.environ['SIBOOTX_ZIP'])
        self.assertTrue(launch['verify'](runtime, *launch['RUNTIME'][1:]))
        with zipfile.ZipFile(runtime) as z:
            html = launch['pairing_page'](z.read('sibootx/web.html').decode())
        self.assertEqual(html.count('id="pipvid"'), 1)
        self.assertIn('hubsoft_trust', html)
        self.assertIn('S?.pairing?.code', html)
        self.assertNotIn('S?.question?.code', html)
        subprocess.run(['node', '--check'], input=html.split('<script>')[-1].split('</script>')[0], text=True, check=True)

if __name__ == '__main__':
    unittest.main()
