import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from profiles.winnipeg.extras import conditions, dakota, scheduled_status, sessions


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

    def test_winter_rollover(self):
        page = """<table><tr><td>Saturday, Jan 2</td><td>South Rink</td>
        <td>11:20 AM - 12:20 PM</td></tr></table>"""
        self.assertEqual(dakota(page, datetime(2026,12,24).date()),
                         {'2027-01-02':['11:20-12:20']})
