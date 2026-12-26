import unittest
from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

from profiles.winnipeg.extras import conditions, dakota, keith_bodley, listings, scheduled_status, sessions


class SessionTests(unittest.TestCase):
    def test_special_hours_and_expiry(self):
        zone = ZoneInfo('America/Winnipeg')
        schedule = sessions(dict(start='2026-12-01', end='2027-01-31',
                                 weekly={'Mon': '11:00-12:00'},
                                 skip=['2026-12-14'],
                                 special={'2026-12-28': '11:00-13:00'}), zone)
        for when, expected in [('2026-12-07 11:00', 'Open'),
                               ('2026-12-07 12:00', 'Closed'),
                               ('2026-12-14 11:30', 'Closed'),
                               ('2026-12-28 12:30', 'Open'),
                               ('2027-02-01 11:30', 'Verify')]:
            now = datetime.fromisoformat(when).replace(tzinfo=zone)
            self.assertEqual(scheduled_status(schedule, now.timestamp()*1000), expected)
        self.assertEqual(scheduled_status({}, 0), 'Verify')

    def test_separate_forks_surfaces(self):
        page = """<h3 class="trail-heading">Skating rinks</h3><ul>
        <li><svg class="svg-icon check"></svg>Canopy</li>
        <li><svg class="svg-icon closed"></svg>Stage</li>
        <li>Other</li></ul>"""
        self.assertEqual(conditions(page), {'canopy':'Open','stage':'Closed','other':'Verify'})
        self.assertEqual(conditions(''), {})

    @patch('profiles.winnipeg.extras.optional_page', return_value='')
    def test_distinct_south_winnipeg_sites(self, page):
        sites = {r[1]: r for r in listings(datetime.now(ZoneInfo('America/Winnipeg')))
                 if r[0].startswith('South Winnipeg')}
        self.assertEqual(sites['1885 Chancellor Dr'][2:4], ('Verify', 'Community'))
        self.assertEqual(sites['666 Silverstone Ave'][3], 'Indoor')
        self.assertNotEqual(sites['1885 Chancellor Dr'][4:6], sites['666 Silverstone Ave'][4:6])

        kings = sites['666 Silverstone Ave'][-1]
        self.assertTrue(kings['free'])
        self.assertEqual(len(kings['slots']), 12)
        self.assertEqual(kings['slots'][0][2], 'Sat Dec 26 · 1:00 pm–2:00 pm')
        self.assertEqual(kings['slots'][-1][2], 'Sat Mar 13 · 1:00 pm–2:00 pm')

    @patch('profiles.winnipeg.extras.optional_page', return_value='')
    def test_closures_and_city_sundays(self, page):
        stamp = datetime(2027, 1, 10, 12, 30, tzinfo=ZoneInfo('America/Winnipeg'))
        sites = {r[0]: r for r in listings(stamp)}
        self.assertEqual(sites['Kirkfield Westwood · McBey'][2], 'Closed')
        for name, count in [('St. Vital Centennial Arena', 12),
                            ('Transcona East End Community Club', 10)]:
            meta = sites[name][-1]
            self.assertTrue(meta['free'])
            self.assertEqual(len(meta['slots']), count)
            self.assertFalse(any('Dec 27' in s or 'Jan 03' in s for _, _, s in meta['slots']))
        self.assertEqual(sites['St. Vital Centennial Arena'][2], 'Open')

    def test_keith_bodley(self):
        page = '''SAT, Dec 5, 2026, 2:15 - 3:15 PM - Public Skate
                  SUN, Dec 13, 2026, 1:00 - 2:00 PM - Skate with Santa
                  SAT, Jan 9, 2027, 11:00 AM - 12:00 PM - Public Skate'''
        self.assertEqual(keith_bodley(page), {})
        self.assertEqual(keith_bodley(page+' NO CHARGE for Public Skate'),
                         {'2026-12-05': ['14:15-15:15'], '2027-01-09': ['11:00-12:00']})

    def test_winter_rollover(self):
        page = """<table><tr><td>Saturday, Jan 2</td><td>South Rink</td>
        <td>11:20 AM - 12:20 PM</td></tr></table>"""
        self.assertEqual(dakota(page, datetime(2026,12,24).date()),
                         {'2027-01-02':['11:20-12:20']})
