"""Winnipeg municipal listings and civic address lookup."""
import json
import re
from urllib.parse import urlencode
from bs4 import BeautifulSoup, Comment
from common import fetch


def clean(value):
    return ' '.join(value.split()).strip().rstrip('.')


def key(s):
    return re.sub(r'[^a-z0-9]', '', s.lower())


def read_status(node):
    badge = node.select_one('.english') or node.select_one('.badge') or node
    text = clean(badge.get_text(' ', strip=True)).lower()
    if text == 'open':
        return 'Open'
    if text.startswith('closed') or text.startswith('temporarily closed'):
        return 'Closed'
    return 'Verify'


def parse(html):
    doc = BeautifulSoup(html, 'html.parser')
    for item in doc.find_all(string=lambda t: isinstance(t, Comment)):
        item.extract()
    for node in doc.select('style,script,.french'):
        node.decompose()
    headings = {key(h.get_text()): h for h in doc.select('h2')}
    if not {'parkskatingponds', 'pleasurerinks'} <= headings.keys():
        raise ValueError('Missing City rink sections')
    text = doc.get_text(' ', strip=True)
    seasonal = bool(re.search(r'all ponds and rinks are closed for the season', text, re.I))
    # A visible City notice can supersede older badges. Match the scope of
    # each notice, keeping parking-lot ice independent of a pond closure.
    closed = r'(?:is|are) (?:temporarily )?closed\b'
    pleasure_closed = bool(re.search(r'\ball pleasure (?:skating )?rinks '+closed, text, re.I))
    all_ponds = bool(re.search(r'\ball (?:skating )?ponds '+closed, text, re.I))
    named_ponds = set()
    for match in re.finditer(r'\b(?:skating )?ponds? at (.{1,120}?) '+closed, text, re.I):
        names = match[1].lower().replace('st.', 'st')
        if re.search(r'[.!?;]', names):
            continue
        for park in ('harbourview', 'st vital', 'kildonan'):
            if park in names:
                named_ponds.add(park)
    conflict = bool(re.search(r'duck pond rink is not open yet', text, re.I))
    entries = []
    previous = None
    for h in (headings['parkskatingponds'], headings['pleasurerinks']):
        is_pond = h == headings['parkskatingponds']
        area = 'Pond' if is_pond else 'Winnipeg'
        for el in h.find_all_next(['h2', 'h3', 'p', 'tr']):
            if el.name == 'h2':
                break
            if el.name == 'h3' and not is_pond:
                area = re.sub(r' area$', '', el.get_text(strip=True), flags=re.I)
            if el.name == 'tr':
                cells = el.find_all('td')
                if not cells or not el.get_text(strip=True):
                    continue
                if len(cells) < 3:
                    if el.select_one('.badge'):
                        raise ValueError('Unrecognized status row')
                    continue
                name, address = [c.get_text(' ', strip=True) for c in cells[:2]]
                if name.lower() == 'name':
                    continue
                status = read_status(cells[2])
                note = ''
            elif is_pond and el.name == 'p' and el.select_one('.badge,.english'):
                parts = list(el.stripped_strings)
                status = read_status(el)
                name = parts[0]
                address = next((clean(t) for t in parts[1:] if re.match(r'^\d+\s', t)), '')
                note = ''
                if re.search('additional skating surface', name, re.I) and previous:
                    note = 'Additional skating surface. Check the City page for access details.'
                    if 'Duck Pond Pavilion' in name:
                        name = 'St. Vital Park · Parking Lot'
                        note = 'Main parking lot south of the Duck Pond Pavilion.'
                        address = '190 River Rd'
                    else:
                        name = previous[0] + ' · Additional surface'
                        address = previous[1]
                else:
                    previous = (name, address)
                if 'southwest parking lot' in el.get_text(' ', strip=True).lower():
                    note = 'Skating relocated to the southwest parking lot.'
                if 'st. vital' in name.lower() and 'duck pond' in name.lower() and conflict and status == 'Open':
                    status = 'Verify'
                    note = 'The City badge says “Open”, but its note says the duck pond rink has not opened yet. Confirm before skating.'
            else:
                continue
            if not name:
                raise ValueError('Empty rink name')
            if seasonal:
                status, note = 'Closed', 'Seasonal closure announced by the City.'
            elif not is_pond and pleasure_closed:
                status, note = 'Closed', 'The City has closed all pleasure rinks.'
            elif is_pond and 'parking lot' not in name.lower() and 'additional surface' not in name.lower():
                park_name = name.lower().replace('st.', 'st')
                if all_ponds or any(park in park_name for park in named_ponds):
                    status = 'Closed'
                    note = 'The City has announced a pond closure.'
            entries.append([name, address, status, area, note])
    if not entries and not seasonal:
        raise ValueError('No recognizable listings')
    if not any(row[3] != 'Pond' for row in entries) and not seasonal:
        if not pleasure_closed and not re.search(r'no pleasure rinks', text, re.I):
            raise ValueError('No recognizable pleasure rink table')
    return entries


APOSTROPHES = str.maketrans("", "", "\u0027\u2019\u2018\u02bc")


def geocode(address):
    """Accept only one unique point for the exact City civic address."""
    # The City data has no apostrophes, so drop straight and curly ones for the lookup only.
    addr = clean(address).upper().replace('.', '').translate(APOSTROPHES)
    if not re.match(r'^\d+\s', addr):
        return None
    aliases = {'STREET':'ST','ROAD':'RD','AVENUE':'AVE','BOULEVARD':'BLVD',
               'DRIVE':'DR','CRESCENT':'CRES','PLACE':'PL','HIGHWAY':'HWY'}
    words = addr.split()
    words[-1] = aliases.get(words[-1], words[-1])
    url = 'https://data.winnipeg.ca/resource/cam2-ii3u.json?' + urlencode({'full_address':' '.join(words)})
    try:
        points = set()
        for entry in json.loads(fetch(url, 1)):
            lon, lat = entry['point']['coordinates']
            if 49.68 < lat < 50.07 and -97.46 < lon < -96.84:
                points.add((round(lat, 6), round(lon, 6)))
        if len(points) == 1:
            return points.pop()
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print('Address lookup unavailable:', type(exc).__name__)
    return None


