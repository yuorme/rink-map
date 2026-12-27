import time
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

# Largest response body accepted from a source, in bytes.
MAX_BYTES = 10 * 1024 * 1024


class HTTPSOnlyRedirectHandler(HTTPRedirectHandler):
    """Refuse redirects that leave HTTPS."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl).scheme != 'https':
            raise URLError('Redirect to a non-HTTPS address refused: ' + newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, attempts=3):
    if urlsplit(url).scheme != 'https':
        raise URLError('Only HTTPS sources are allowed: ' + url)
    opener = build_opener(HTTPSOnlyRedirectHandler)
    for attempt in range(attempts):
        try:
            req = Request(url, headers={'User-Agent': 'rink-map/1.0 (daily public rink listings)'})
            with opener.open(req, timeout=20) as response:
                data = response.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    raise URLError(f'Response larger than {MAX_BYTES} bytes: ' + url)
                return data.decode('utf-8-sig')
        except OSError:
            if attempt + 1 == attempts:
                raise
            time.sleep(3 * (attempt + 1))
