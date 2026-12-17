import unittest
from unittest.mock import Mock, patch
import runpy

import requests
import sync_octopus_tado as sync


def page(values, next_url=None, status=200):
    result = Mock(status_code=status)
    result.json.return_value = {
        "results": [{"consumption": value} for value in values],
        "next": next_url,
    }
    return result


class OctopusReadTests(unittest.TestCase):
    args = ("mock-key", "mock-meter", "mock-serial")

    @patch.object(sync.requests, "get")
    def test_all_pages_are_summed(self, get):
        get.side_effect = [
            page([1.25, 2.5], "https://example.invalid/page2"),
            page([3]),
        ]
        self.assertEqual(sync.get_meter_reading_total_consumption(*self.args), 6.75)
        self.assertEqual(get.call_count, 2)
        self.assertEqual(get.call_args.kwargs["timeout"], 30)

    @patch("PyTado.interface.Tado")
    @patch.object(sync.requests, "get")
    def test_second_page_failure_never_logs_in_to_tado(self, get, tado):
        get.side_effect = [
            page([42], "https://example.invalid/page2"),
            page([], status=503),
        ]
        flags = [
            "--tado-email",
            "dummy",
            "--tado-password",
            "dummy",
            "--mprn",
            "dummy",
            "--gas-serial-number",
            "dummy",
            "--octopus-api-key",
            "dummy",
        ]
        with patch("sys.argv", ["sync_octopus_tado.py", *flags]):
            with self.assertRaisesRegex(RuntimeError, "HTTP 503"):
                runpy.run_module("sync_octopus_tado", run_name="__main__")
        tado.assert_not_called()

    @patch.object(sync.requests, "get")
    def test_timeout_stops_import(self, get):
        get.side_effect = requests.Timeout()
        with self.assertRaisesRegex(RuntimeError, "no reading sent"):
            sync.get_meter_reading_total_consumption(*self.args)

    @patch.object(sync.requests, "get")
    def test_invalid_totals_rejected(self, get):
        for readings in ([], [float("nan")], [-1]):
            with self.subTest(readings=readings):
                get.return_value = page(readings)
                with self.assertRaisesRegex(RuntimeError, "Invalid or empty"):
                    sync.get_meter_reading_total_consumption(*self.args)

    @patch.object(sync.requests, "get")
    def test_zero_is_valid_when_meter_readings_exist(self, get):
        get.return_value = page([0.0])
        self.assertEqual(sync.get_meter_reading_total_consumption(*self.args), 0)
