"""Run the page's freshness check (stale) in Node with a controlled clock."""
from pathlib import Path
import json
import shutil
import subprocess
import unittest

TEMPLATE = Path(__file__).with_name('template.html')
ISO = '2026-12-27T12:00:00+00:00'
BASE = 1798372800000  # Date.parse(ISO)
HOUR = 3600000

SCRIPT = r'''
const fs = require('fs');
const html = fs.readFileSync(process.argv[1], 'utf8');
const m = html.match(/function stale\(\)\{[\s\S]*?\n/);
if (!m) throw new Error('stale() not found');
const src = m[0].replace('__ISO__', process.argv[2]);
const now = Number(process.argv[3]);
const el = {hidden: true, textContent: 'Last updated over 48 hours ago. Check Source updates before skating.'};
global.document = {getElementById: () => el};
global.map = {invalidateSize() {}};
Date.now = () => now;
eval(src + ';stale();');
console.log(JSON.stringify({hidden: el.hidden, text: el.textContent}));
'''


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class FreshnessTests(unittest.TestCase):
    def run_stale(self, offset_ms):
        out = subprocess.run(
            ['node', '-e', SCRIPT, str(TEMPLATE), ISO, str(BASE + offset_ms)],
            check=True, capture_output=True, text=True,
        )
        return json.loads(out.stdout)

    def test_normal_time_shows_no_warning(self):
        self.assertTrue(self.run_stale(2 * HOUR)['hidden'])

    def test_small_clock_skew_shows_no_warning(self):
        self.assertTrue(self.run_stale(-10 * 60000)['hidden'])

    def test_future_update_shows_clock_warning(self):
        result = self.run_stale(-3 * 24 * HOUR)
        self.assertFalse(result['hidden'])
        self.assertIn('future', result['text'])

    def test_old_update_shows_stale_warning(self):
        result = self.run_stale(49 * HOUR)
        self.assertFalse(result['hidden'])
        self.assertIn('over 48 hours ago', result['text'])


if __name__ == '__main__':
    unittest.main()
