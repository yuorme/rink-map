"""Cross-check the generated calendar against the indoor public skate schedule."""
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from update_rinks import generate, ROOT, write_site


class CalendarDataTests(unittest.TestCase):
    @patch('profiles.winnipeg.extras.optional_page', return_value='')
    @patch('update_rinks.fetch', return_value='fixture')
    @patch('update_rinks.from_provider', return_value=[])
    def test_session_coverage(self, *_):
        with TemporaryDirectory() as folder:
            output = Path(folder)
            generate('winnipeg', output)
            rinks = json.loads((output/'rinks.json').read_text(encoding='utf-8'))['rinks']
        regions = set()
        for rink in rinks:
            details = rink.get('details', {})
            if rink['area'] != 'Indoor':
                self.assertNotIn('calendar', details)
                continue
            sessions = details.get('slots', [])
            self.assertEqual(len(details['calendar']), len(sessions))
            for (_, _, label), (day, hours) in zip(sessions, details['calendar']):
                self.assertIn(hours, label)
                self.assertIn(datetime.fromisoformat(day).strftime('%a %b %d'), label)
                regions.add(details['region'])
        self.assertEqual(regions, {'East', 'West', 'North', 'South', 'Central'})

    def test_date_uses_local_time_across_utc_midnight(self):
        local = timezone(timedelta(hours=-5))
        stamp = datetime(2026, 12, 28, 9, tzinfo=local)
        start = int(stamp.replace(hour=19, minute=15).timestamp() * 1000)
        details = {'region': 'South', 'slots': [[start, start+3600000, 'Session']]}
        row = ['Test rink', '', 'Closed', 'Indoor', 45, -75, '', '', details]
        with TemporaryDirectory() as folder:
            output = Path(folder)
            write_site(ROOT/'profiles/demo', [row], stamp, output)
            report = json.loads((output/'rinks.json').read_text(encoding='utf-8'))
            calendar = report['rinks'][0]['details']['calendar']
            self.assertEqual(calendar, [['2026-12-28', '7:15 pm–8:15 pm']])
