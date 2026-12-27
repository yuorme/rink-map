import io
import unittest
from unittest.mock import patch
from urllib.error import URLError
from urllib.request import Request

import common


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


class FetchTests(unittest.TestCase):
    def test_normal_page_is_decoded(self):
        body = '\ufeff<h1>Rinks \u00e9</h1>'.encode('utf-8')
        with patch.object(common, 'build_opener') as opener:
            opener.return_value.open.return_value = FakeResponse(body)
            self.assertEqual(common.fetch('https://example.org/rinks', 1), '<h1>Rinks \u00e9</h1>')
            request = opener.return_value.open.call_args[0][0]
            self.assertIsInstance(request, Request)

    def test_plain_http_source_is_refused(self):
        with patch.object(common, 'build_opener') as opener:
            with self.assertRaises(URLError):
                common.fetch('http://example.org/rinks', 1)
            opener.return_value.open.assert_not_called()

    def test_redirect_to_http_is_refused(self):
        handler = common.HTTPSOnlyRedirectHandler()
        req = Request('https://example.org/rinks')
        with self.assertRaises(URLError):
            handler.redirect_request(req, None, 302, 'Found', {}, 'http://example.org/rinks')
        moved = handler.redirect_request(req, None, 302, 'Found', {}, 'https://www.example.org/rinks')
        self.assertEqual(moved.full_url, 'https://www.example.org/rinks')

    def test_oversized_response_is_refused_without_content_length(self):
        with patch.object(common, 'MAX_BYTES', 16):
            with patch.object(common, 'build_opener') as opener:
                opener.return_value.open.return_value = FakeResponse(b'x' * 17)
                with self.assertRaises(URLError):
                    common.fetch('https://example.org/rinks', 1)
                opener.return_value.open.return_value = FakeResponse(b'x' * 16)
                self.assertEqual(common.fetch('https://example.org/rinks', 1), 'x' * 16)


if __name__ == '__main__':
    unittest.main()
