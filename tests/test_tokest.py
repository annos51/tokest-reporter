import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import report as report_mod
import tokest


class ReportTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "a.py").write_text("print('hello')\n", encoding="utf-8")
        (self.root / "b.md").write_text("# notes\n\nsome words here\n", encoding="utf-8")
        (self.root / "skip.bin").write_bytes(b"\x00\x01\x02\x03")

    def tearDown(self):
        self._tmp.cleanup()

    def test_extension_filter_skips_binaries(self):
        rep = report_mod.build_report([self.root])
        names = sorted(Path(row.path).name for row in rep.rows)
        self.assertEqual(names, ["a.py", "b.md"])

    def test_include_all_picks_up_every_file(self):
        rep = report_mod.build_report([self.root], include_all=True)
        self.assertEqual(len(rep.rows), 3)

    def test_rows_sorted_by_token_count(self):
        rep = report_mod.build_report([self.root])
        tokens = [row.estimate.tokens for row in rep.sorted_rows()]
        self.assertEqual(tokens, sorted(tokens, reverse=True))

    def test_totals_match_rows(self):
        rep = report_mod.build_report([self.root])
        self.assertEqual(rep.total_tokens, sum(r.estimate.tokens for r in rep.rows))
        self.assertGreater(rep.total_tokens, 0)

    def test_dict_payload_shape(self):
        payload = report_mod.build_report([self.root]).as_dict()
        self.assertEqual(payload["model"], "heuristic-v1")
        self.assertEqual(payload["totals"]["files"], 2)

    def test_table_has_header_and_total(self):
        table = report_mod.format_table(report_mod.build_report([self.root]))
        lines = table.splitlines()
        self.assertIn("tokens", lines[0])
        self.assertIn("total", lines[-1])

    def test_missing_path_yields_empty_report(self):
        rep = report_mod.build_report([self.root / "nope"])
        self.assertEqual(rep.rows, [])


class CliTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "doc.md").write_text("alpha beta gamma\n", encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def run_cli(self, argv):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = tokest.main(argv)
        return code, buffer.getvalue()

    def test_json_report(self):
        code, out = self.run_cli([str(self.root), "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["totals"]["files"], 1)

    def test_top_flag_limits_rows(self):
        code, out = self.run_cli([str(self.root), "--top", "1"])
        self.assertEqual(code, 0)
        self.assertEqual(len(out.strip().splitlines()), 4)

    def test_no_match_exits_one(self):
        code, _ = self.run_cli([str(self.root), "--min-tokens", "9999"])
        self.assertEqual(code, 1)

    def test_negative_top_exits_two(self):
        code, _ = self.run_cli([str(self.root), "--top", "-1"])
        self.assertEqual(code, 2)

    def test_parse_extensions_adds_dot(self):
        self.assertEqual(tokest.parse_extensions("md,py"), (".md", ".py"))
        self.assertEqual(tokest.parse_extensions(None), report_mod.DEFAULT_EXTENSIONS)


if __name__ == "__main__":
    unittest.main()
