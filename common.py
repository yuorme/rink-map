import time
from urllib.request import urlopen, Request


def fetch(url, attempts=3):
    for attempt in range(attempts):
        try:
            req = Request(url, headers={'User-Agent': 'rink-map/1.0 (daily public rink listings)'})
            with urlopen(req, timeout=20) as response:
                return response.read().decode('utf-8-sig')
        except OSError:
            if attempt + 1 == attempts:
                raise
            time.sleep(3 * (attempt + 1))


