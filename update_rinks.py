"""Compile a source profile into an independently downloadable map and JSON."""
import argparse
from base64 import b64encode
import html
import json
import re
from datetime import datetime
from importlib import import_module
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

from common import fetch

ROOT = Path(__file__).resolve().parent
COLUMNS = ('name', 'address', 'status', 'area', 'latitude', 'longitude', 'note', 'google_maps', 'details')


def read(path):
    return path.read_text(encoding='utf-8')


def config(folder):
    return json.loads(read(folder/'config.json'))


def record(name, addr, status, area, lat, lon, note, locality):
    if not isinstance(name, str) or not name.strip():
        raise ValueError('Missing rink name')
    if not all(isinstance(v, str) for v in (addr, area, note)):
        raise ValueError('Invalid address, area or note')
    if status not in ('Open', 'Closed', 'Verify'):
        status = 'Verify'
    if lat is None and lon is None:
        query = ', '.join(filter(None, [name, addr, locality]))
    elif isinstance(lat, (float,int)) and isinstance(lon, (float,int)) and -85 <= lat <= 85 and -180 <= lon <= 180:
        query = f'{lat},{lon}'
    else:
        raise ValueError(f'Invalid coordinates for {name}')
    link = 'https://www.google.com/maps/search/?api=1&query=' + quote(query, safe='')
    return [name, addr, status, area, lat, lon, note, link]


def from_provider(folder, text, lookup=None):
    provider = import_module(f'profiles.{folder.name}.provider')
    lookup = lookup or provider.geocode
    locality = config(folder)['locality']
    key = provider.key
    locations = folder/'locations.json'
    known = {(key(n), key(a)): (y, x, note) for n, a, y, x, note in
             (json.loads(read(locations)) if locations.exists() else [])}
    cache = {}
    rows = []
    for name, addr, status, area, note in provider.parse(text):
        match = known.get((key(name), key(addr)))
        lat = lon = None
        if match:
            lat, lon, extra = match
            note = ' '.join(filter(None, [note, extra]))
        elif addr:
            if addr not in cache:
                cache[addr] = lookup(addr)
            if cache[addr]:
                lat, lon = cache[addr]
                note = (note + ' Approximate civic address location.').strip()
        rows.append(record(name, addr, status, area, lat, lon, note, locality))
    return rows


def from_json(text, locality):
    data = json.loads(text)
    if isinstance(data, dict):
        data = data['rinks']
    if not isinstance(data, list):
        raise ValueError('Expected a list of rinks')
    return [record(r['name'], r.get('address', ''), r.get('status'),
                   'Pond' if r.get('type') == 'pond' else r.get('area', 'Local'),
                   r.get('latitude'), r.get('longitude'), r.get('note', ''), locality)
            for r in data]


def inline(obj):
    return json.dumps(obj, ensure_ascii=True).replace('<', r'\u003c')


def write_site(folder, rows, stamp, output):
    opts = config(folder)
    geometry = folder/'geometry.json'
    settings = dict(zoom=11, minZoom=2, bounds=None, labels=[], pairs=[], origin=[0,0],
                    credits='© <a href="https://osm.org/copyright">OpenStreetMap contributors</a>')
    settings.update(opts)
    if settings.get('satellite'):
        image = (folder/'satellite.webp').read_bytes()
        settings['satellite']['image'] = 'data:image/webp;base64,' + b64encode(image).decode('ascii')
    settings['geometry'] = json.loads(read(geometry)) if geometry.exists() else [[] for _ in range(5)]
    # Generate calendar labels in the source time zone even on devices with old zone data.
    settings['timeOffset'] = int(stamp.utcoffset().total_seconds()*1000)
    for row in rows:
        if row[3] != 'Indoor' or len(row) < 9:
            continue
        details = row[8]
        details['calendar'] = []
        for a, b, _ in details.get('slots', []):
            start, end = (datetime.fromtimestamp(t/1000, stamp.tzinfo) for t in (a, b))
            local_hours = '–'.join(t.strftime('%I:%M %p').lower().lstrip('0') for t in (start, end))
            details['calendar'].append([start.date().isoformat(), local_hours])
    source = opts.get('source', '')
    if source and not source.startswith('https://'):
        raise ValueError('Use an HTTPS source')
    vendor = ROOT/'vendor'
    js = read(vendor/'leaflet.js').split('//# sourceMappingURL')[0]
    values = dict(SETTINGS=inline(settings), RINKS=inline(rows), ISO=stamp.isoformat(),
                  SHORTDATE=stamp.strftime('%b %d · ')+stamp.strftime('%I:%M %p').lstrip('0').lower(),
                  DATE=stamp.strftime('%b %d, %Y · %I:%M %p %Z'),
                  TITLE=html.escape(opts['title']), SOURCE=html.escape(source, quote=True),
                  CSS=read(vendor/'leaflet.css'),
                  CALCSS=read(ROOT/'calendar.css'), CALJS=read(ROOT/'calendar.js'),
                  LEAFLET='/*'+read(ROOT/'LICENSE')+read(vendor/'Leaflet-LICENSE')+'*/'+js)
    template = read(ROOT/'template.html')
    if not source:
        template = template.replace('<a target="_blank" rel="noopener" href="__SOURCE__">Source updates →</a>', '')
        template = template.replace('Snapshot details and source updates', 'Snapshot details')
        template = template.replace('Check Source updates before skating.', 'Confirm conditions before skating.')
    page = re.sub(r'__([A-Z]+)__', lambda m: values[m[1]], template)
    report = dict(checked_at=stamp.isoformat(), source=source,
                  rinks=[dict(zip(COLUMNS, r)) for r in rows])
    output.mkdir(exist_ok=True, parents=True)
    (output/'rinks.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    (output/'index.html').write_text(page, encoding='utf-8')
    print(len(rows), 'listings,', sum(r[4] is not None for r in rows), 'pins')


def generate(profile, output):
    if not re.fullmatch('[a-z][a-z0-9_]*', profile):
        raise ValueError('Invalid profile name')
    folder = ROOT/'profiles'/profile
    cfg = config(folder)
    url = cfg.get('source')
    if url and not url.startswith('https://'):
        raise ValueError('Use an HTTPS source')
    text = fetch(url) if url else read(folder/'rinks.json')
    stamp = datetime.now(ZoneInfo(cfg['timezone']))
    rows = (from_provider(folder, text) if (folder/'provider.py').exists()
            else from_json(text, cfg['locality']))
    if (folder/'extras.py').exists():
        extras = import_module(f'profiles.{profile}.extras')
        for *fields, details in extras.listings(stamp):
            rows.append(record(*fields, cfg['locality']) + [details])
    write_site(folder, rows, stamp, output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--profile', default=read(ROOT/'profile.txt').strip())
    parser.add_argument('--output', type=Path, default=ROOT/'site')
    args = parser.parse_args()
    generate(args.profile, args.output)
