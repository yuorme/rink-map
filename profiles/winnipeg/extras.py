"""Public skate sessions, expressed in local wall time before conversion to UTC."""
import json
import re
from datetime import datetime, timedelta, date, time
from pathlib import Path

from bs4 import BeautifulSoup
from common import fetch

FORKS = 'https://www.theforks.com/events/skating-trail-and-park-conditions'


def conditions(html):
    soup = BeautifulSoup(html, 'html.parser')
    result = {}
    for h in soup.select('h3.trail-heading'):
        if h.get_text(strip=True).lower() != 'skating rinks':
            continue
        group = h.find_next_sibling('ul')
        for item in group.select('li') if group else []:
            icon = item.find('svg')
            classes = set(icon.get('class', [])) if icon else set()
            if 'closed' in classes:
                value = 'Closed'
            elif classes & {'check', 'open'}:
                value = 'Open'
            else:
                value = 'Verify'
            result[item.get_text(' ', strip=True).casefold()] = value
    return result


def dakota(html, today):
    slots = {}
    for tr in BeautifulSoup(html, 'html.parser').select('table tr'):
        cells = [c.get_text(' ', strip=True) for c in tr.select('td')]
        if len(cells) != 3 or 'rink' not in cells[1].lower():
            continue
        day = cells[0].replace('.', '').split(',')[0]
        for year in [today.year-1, today.year, today.year+1]:
            try:
                d = datetime.strptime(cells[0]+' '+str(year), '%A, %b %d %Y').date()
                start, end = [datetime.strptime(t.strip(), '%I:%M %p').strftime('%H:%M')
                              for t in re.split('[-–]', cells[2])]
            except ValueError:
                continue
            if day == d.strftime('%A') and abs((d-today).days) < 90 and start < end:
                slots.setdefault(d.isoformat(), []).append(start+'-'+end)
    return slots


def keith_bodley(html):
    """Only include dated public sessions explicitly advertised as free."""
    text = ' '.join(BeautifulSoup(html, 'html.parser').stripped_strings)
    if not re.search(r'no charge for public skat(?:e|ing)', text, re.I):
        return {}
    slots = {}
    pattern = (r'([A-Za-z]{3} \d{1,2}, \d{4}),\s*(\d{1,2}:\d{2})\s*(AM|PM)?'
               r'\s*[-–]\s*(\d{1,2}:\d{2})\s*(AM|PM)\s*[-–]\s*Public Skate\b')
    for day, start, ampm, end, suffix in re.findall(pattern, text, re.I):
        try:
            key = datetime.strptime(day, '%b %d, %Y').date().isoformat()
            a = datetime.strptime(start+(ampm or suffix), '%I:%M%p').strftime('%H:%M')
            b = datetime.strptime(end+suffix, '%I:%M%p').strftime('%H:%M')
        except ValueError:
            continue
        if a < b:
            slots.setdefault(key, []).append(a+'-'+b)
    return slots


def sessions(v, zone):
    if not v.get('start'):
        return {}
    start = date.fromisoformat(v['start'])
    end = date.fromisoformat(v['end'])
    def epoch(day, hm='00:00'):
        return int(datetime.combine(day, time.fromisoformat(hm), zone).timestamp()*1000)
    intervals = []
    d = start
    while d <= end:
        key = d.isoformat()
        times = v.get('special', {}).get(key, v.get('weekly', {}).get(d.strftime('%a'), []))
        if key not in v.get('skip', []) and not v.get('closed'):
            for slot in [times] if isinstance(times, str) else times:
                a, b = slot.split('-')
                if a >= b:
                    raise ValueError('Invalid public session')
                label = d.strftime('%a %b %d') + ' · ' + '–'.join(
                    time.fromisoformat(t).strftime('%I:%M %p').lower().lstrip('0')
                    for t in (a, b))
                intervals.append([epoch(d,a), epoch(d,b), label])
        d += timedelta(days=1)
    return dict(start=epoch(start), end=epoch(end+timedelta(days=1)), slots=sorted(intervals))


def scheduled_status(meta, now):
    if not meta.get('start', now+1) <= now < meta.get('end', now):
        return 'Verify'
    return 'Open' if any(a <= now < b for a,b,_ in meta['slots']) else 'Closed'


def optional_page(url):
    try:
        return fetch(url, 2)
    except (OSError, UnicodeError):
        print('::warning::Could not update', url)
        return ''


def listings(stamp):
    venues = json.loads(Path(__file__).with_name('indoor.json').read_text(encoding='utf8'))
    for v in venues:
        slots = {}
        if v['url'].startswith('https://kirkfieldwestwood.com/'):
            slots = keith_bodley(optional_page(v['url']))
        elif v['url'].startswith('https://dakotacc.com/'):
            slots = dakota(optional_page(v['url']), stamp.date())
        if slots:
            v.update(start=min(slots), end=max(slots), special=slots)
        meta = sessions(v, stamp.tzinfo)
        if v.get('free'):
            meta['free'] = True
        if v.get('bannerNote'):
            meta['bannerNote'] = v['bannerNote']
        status = scheduled_status(meta, stamp.timestamp()*1000)
        yield (v['name'], v['address'], status, 'Indoor', *v['point'],
               v.get('note',''), dict(meta, source=v['url'], region=v['region']))
    sites = json.loads(Path(__file__).with_name('community.json').read_text(encoding='utf8'))
    for site in sites:
        status = 'Closed' if site.get('closed') else 'Verify'
        yield (site['name'], site['address'], status, 'Community', *site['point'],
               site['note'], dict(source=site['source']))
    values = conditions(optional_page(FORKS))
    for name, lat, lon in [('Rink Under the Canopy',49.88722,-97.13058),
                           ('Rink at CN Stage',49.88945,-97.12996)]:
        yield ('The Forks · '+name,'1 Forks Market Rd',values.get(name.lower(),'Verify'),
               'The Forks',lat,lon,'Approximate location. Check ice conditions before skating.',
               dict(source=FORKS))
