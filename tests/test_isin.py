"""Ticker.isin when the ISIN lookup request fails or succeeds.

Offline: the lookup response is mocked.
"""
import unittest
from types import SimpleNamespace
from unittest.mock import PropertyMock, patch

from tests.context import yfinance as yf
from yfinance.config import YfConfig
from yfinance.exceptions import YFDataException
from yfinance.scrapers.quote import Quote

_FOUND = '[{"Value":"AAPL|US0378331005|AAPL||AAPL","Key":"AAPL"}]'


class TestIsin(unittest.TestCase):
    def setUp(self):
        self._hide = YfConfig.debug.hide_exceptions
        info = patch.object(Quote, 'info', new_callable=PropertyMock, return_value={'shortName': 'Apple Inc.'})
        info.start()
        self.addCleanup(info.stop)

    def tearDown(self):
        YfConfig.debug.hide_exceptions = self._hide

    def _isin(self, status, text):
        t = yf.Ticker('AAPL')
        response = SimpleNamespace(status_code=status, text=text)
        with patch.object(t._data, 'cache_get', return_value=response) as get:
            return t, t.isin, get

    def test_found(self):
        t, isin, _ = self._isin(200, _FOUND)
        self.assertEqual(isin, 'US0378331005')

    def test_not_in_results(self):
        t, isin, _ = self._isin(200, '[]')
        self.assertEqual(isin, '-')

    def test_http_error_is_not_dash(self):
        YfConfig.debug.hide_exceptions = True
        with self.assertLogs('yfinance', level='ERROR') as logs:
            t, isin, _ = self._isin(404, 'Not Found')
        self.assertIsNone(isin)
        self.assertIn('HTTP 404', logs.output[0])

    def test_http_error_not_kept(self):
        YfConfig.debug.hide_exceptions = True
        with self.assertLogs('yfinance', level='ERROR'):
            t, isin, _ = self._isin(404, 'Not Found')
        response = SimpleNamespace(status_code=200, text=_FOUND)
        with patch.object(t._data, 'cache_get', return_value=response):
            self.assertEqual(t.isin, 'US0378331005')

    def test_http_error_raises(self):
        YfConfig.debug.hide_exceptions = False
        with self.assertRaises(YFDataException):
            self._isin(404, 'Not Found')


if __name__ == '__main__':
    unittest.main()
