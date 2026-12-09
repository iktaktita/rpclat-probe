import sqlite3
import tempfile
import unittest
from pathlib import Path

from rpclat.__main__ import main
from rpclat.probe import Endpoint, Sample, parse_endpoints
from rpclat.report import format_table, save_sqlite, summarize


class ParseEndpointsTest(unittest.TestCase):
    def test_url_and_label_forms(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "endpoints.txt"
            path.write_text(
                "# comment\n\nhttp://127.0.0.1:8545\nnode https://rpc.internal:8545\n",
                encoding="utf-8",
            )
            endpoints = parse_endpoints(path)
        self.assertEqual(
            endpoints,
            [
                Endpoint("http://127.0.0.1:8545", "http://127.0.0.1:8545"),
                Endpoint("node", "https://rpc.internal:8545"),
            ],
        )

    def test_empty_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "endpoints.txt"
            path.write_text("# nothing\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                parse_endpoints(path)


class SummarizeTest(unittest.TestCase):
    def test_ok_and_failed_samples(self):
        samples = [
            Sample("local", 1, 2.0, 100),
            Sample("local", 2, 4.0, 102),
            Sample("local", 3, 0.0, None, "timeout"),
        ]
        summaries = summarize(samples)
        self.assertEqual(len(summaries), 1)
        item = summaries[0]
        self.assertEqual((item.ok, item.failed), (2, 1))
        self.assertEqual(item.min_ms, 2.0)
        self.assertEqual(item.median_ms, 3.0)
        self.assertEqual(item.max_ms, 4.0)
        self.assertEqual(item.latest_block, 102)

    def test_table_has_header(self):
        table = format_table(summarize([Sample("a", 1, 1.5, 7)]))
        self.assertIn("endpoint", table)
        self.assertIn("block", table)
        self.assertIn("1.5", table)


class SqliteTest(unittest.TestCase):
    def test_samples_are_persisted(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "samples.db"
            save_sqlite([Sample("local", 1, 1.25, 42)], path)
            with sqlite3.connect(path) as connection:
                row = connection.execute(
                    "select endpoint, sample_index, latency_ms, block from samples"
                ).fetchone()
        self.assertEqual(row, ("local", 1, 1.25, 42))


class MainTest(unittest.TestCase):
    def test_zero_samples_is_usage_error(self):
        self.assertEqual(main(["--samples", "0", "missing.txt"]), 2)

    def test_negative_samples_is_usage_error(self):
        self.assertEqual(main(["--samples", "-1", "missing.txt"]), 2)
