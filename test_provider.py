import unittest
from unittest.mock import patch
from profiles.winnipeg.provider import geocode
from update_rinks import from_provider, ROOT


def build(html, lookup=geocode):
    return from_provider(ROOT/'profiles/winnipeg', html, lookup)


PAGE = """<h2>Park skating ponds</h2>
<p>St. Vital Park Duck Pond <span class="english">Open</span><br>190 River Rd.</p>
<p>The St Vital Duck Pond Rink is not open yet.</p>
<h2>Pleasure rinks</h2><h3>East area</h3><table>
<tr><td>Archambault Park</td><td>224 Rutledge Cres</td><td>Open</td></tr>
{new}</table>"""
NEW = '<tr><td>Test Rink</td><td>510 Main St</td><td>Closed</td></tr>'


class Tests(unittest.TestCase):
    def test_changes(self):
        before = build(PAGE.format(new=''))
        self.assertEqual(before[0][2], 'Verify')
        self.assertEqual(before[1][4], 49.919821)
        after = build(PAGE.format(new=NEW).replace('Open','Closed'), lambda _: (49.9,-97.14))
        self.assertEqual(len(after), 3)
        self.assertEqual(after[1][2], 'Closed')
        self.assertIn('49.9%2C-97.14', after[2][7])
        self.assertEqual([r[0] for r in before], [r[0] for r in after[:2]])

    def test_city_closures_override_badges_only_when_visible(self):
        alert = ('<div class="callout callout-warning"><p>The skating ponds at Harbourview '
                 'and St. Vital are temporarily closed for maintenance.<br>'
                 'All pleasure rinks are closed.</p></div>')
        html = PAGE.format(new='').replace('<p>The St Vital Duck Pond Rink is not open yet.</p>',
             '<p>An additional skating surface south of the Duck Pond Pavilion '
             '<span class="english">Open</span></p>'
             '<p>Harbourview Recreation Complex <span class="english">Open</span></p>'
             '<p>Kildonan Park <span class="english">Open</span></p>')
        def statuses(prefix):
            return [r[2] for r in build(prefix + html, lambda _: None)]
        self.assertEqual(statuses('<!--'+alert+'-->'), ['Open']*5)
        self.assertEqual(statuses(alert), ['Closed','Open','Closed','Open','Closed'])
        self.assertEqual(statuses('<p>All ponds and rinks are closed for the season</p>'),
                         ['Closed']*5)

    def test_unknown(self):
        rows = build(PAGE.format(new=NEW), lambda _: None)
        self.assertIsNone(rows[-1][4])
        self.assertIn('Test%20Rink', rows[-1][7])

    def test_bad_source(self):
        with self.assertRaises(ValueError):
            build('<h1>Service unavailable</h1>')

    @patch('profiles.winnipeg.provider.fetch', side_effect=TimeoutError)
    def test_lookup_outage(self, fetch):
        self.assertIsNone(geocode('123 Example St'))

    @patch('profiles.winnipeg.provider.fetch', return_value='[{"point":{"coordinates":[-97,49.9]}},{"point":{"coordinates":[-97.1,49.8]}}]')
    def test_ambiguous(self, fetch):
        self.assertIsNone(geocode('123 Example St'))

    @patch('profiles.winnipeg.provider.fetch',
           return_value='[{"point":{"coordinates":[-97.1,49.8]}}]')
    def test_apostrophes_are_dropped_for_lookup_only(self, fetch):
        from urllib.parse import parse_qs, urlparse
        for address in ("580 ST ANNES RD", "580 St. Anne's Rd",
                        "580 St. Anne\u2019s Rd", "580 St. Anne\u2018s Rd"):
            with self.subTest(address=address):
                original = address
                self.assertEqual(geocode(address), (49.8, -97.1))
                self.assertEqual(address, original)
                query = parse_qs(urlparse(fetch.call_args[0][0]).query)
                self.assertEqual(query['full_address'], ['580 ST ANNES RD'])

    @patch('profiles.winnipeg.provider.fetch',
           return_value='[{"point":{"coordinates":[-97,49.9]}},{"point":{"coordinates":[-97.1,49.8]}}]')
    def test_apostrophe_lookup_keeps_unique_match_check(self, fetch):
        self.assertIsNone(geocode("580 St. Anne\u2019s Rd"))

    @patch('profiles.winnipeg.provider.fetch',
           return_value='[{"point":{"coordinates":[-97.1,45.0]}}]')
    def test_apostrophe_lookup_keeps_bounds_check(self, fetch):
        self.assertIsNone(geocode("580 St. Anne's Rd"))
