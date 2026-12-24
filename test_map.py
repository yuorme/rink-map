from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import json

from update_rinks import generate, from_json, inline


class MapTests(unittest.TestCase):
    @patch.dict('os.environ', {'CARTO_API_KEY': '  example-public-key  '})
    def test_street_map_key(self):
        with TemporaryDirectory() as d:
            generate('demo', Path(d))
            page = (Path(d)/'index.html').read_text(encoding='utf-8')
            self.assertIn('"cartoKey": "example-public-key"', page)
            self.assertIn("?key='+encodeURIComponent(settings.cartoKey)", page)
            self.assertNotIn('example-public-key', (Path(d)/'rinks.json').read_text())

    @patch.dict('os.environ', {'CARTO_API_KEY': ''})
    def test_demo(self):
        with TemporaryDirectory() as d:
            generate('demo', Path(d))
            page = (Path(d)/'index.html').read_text(encoding='utf-8')
            self.assertIn('Demo Rink Map', page)
            self.assertIn('"cartoKey": ""', page)
            self.assertNotIn('Winnipeg', page)
            self.assertNotIn('__RINKS__', page)
            rows = json.loads((Path(d)/'rinks.json').read_text())['rinks']
            self.assertEqual(len(rows), 3)

    @patch('profiles.winnipeg.extras.optional_page', return_value='')
    @patch('update_rinks.fetch', return_value='fixture')
    @patch('update_rinks.from_provider', return_value=[])
    @patch.dict('os.environ', {'CARTO_API_KEY': ''})
    def test_offline_satellite(self, provider, fetch, optional):
        with TemporaryDirectory() as d:
            generate('winnipeg', Path(d))
            page = (Path(d)/'index.html').read_text(encoding='utf-8')
            self.assertIn('data:image/webp;base64,UklGR', page)
            self.assertIn('Copernicus Sentinel data', page)
            self.assertNotIn('base64', (Path(d)/'rinks.json').read_text())

    def test_untrusted_text(self):
        row = from_json('[{"name":"</script>","status":"unexpected"}]', 'Here')[0]
        self.assertEqual(row[2], 'Verify')
        self.assertNotIn('</script>', inline(row))
        self.assertIn('%3C%2Fscript%3E', row[7])

    def test_partial_point(self):
        with self.assertRaises(ValueError):
            from_json('[{"name":"A","latitude":50}]', 'Here')
