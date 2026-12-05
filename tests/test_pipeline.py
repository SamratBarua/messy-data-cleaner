import json
import tempfile
import unittest
from pathlib import Path

from cleaner.pipeline import clean_rows, run

SCHEMA = {
    "key": "id",
    "keep_latest_by": "updated",
    "columns": {"id": "text", "name": "name", "updated": "date", "status": "status"},
}


class PipelineTests(unittest.TestCase):
    def test_exact_duplicates_removed(self):
        rows = [{"id": "A1", "name": "ann lee", "updated": "2026-01-01", "status": "open"}] * 3
        res = clean_rows(rows, SCHEMA)
        self.assertEqual(res.exact_duplicates, 2)
        self.assertEqual(len(res.clean_rows), 1)

    def test_key_duplicate_keeps_latest(self):
        rows = [
            {"id": "a1", "name": "Ann Lee", "updated": "01/05/2026", "status": "open"},
            {"id": "A1", "name": "Ann Lee", "updated": "2026-02-01", "status": "done"},
        ]
        res = clean_rows(rows, SCHEMA)
        self.assertEqual(res.key_duplicates, 1)
        self.assertEqual(res.clean_rows[0]["status"], "Closed")
        self.assertEqual(res.clean_rows[0]["id"], "A1")

    def test_bad_rows_flagged_not_dropped(self):
        rows = [{"id": "B2", "name": "", "updated": "someday", "status": "open"}]
        res = clean_rows(rows, SCHEMA)
        self.assertEqual(len(res.clean_rows), 0)
        self.assertEqual(len(res.review_rows), 1)
        self.assertIn("missing name", res.review_rows[0]["issues"])
        self.assertIn("unrecognized date", res.review_rows[0]["issues"])

    def test_run_writes_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "in.csv").write_text("ID,Name,Updated,Status\nx1,bo diaz,3/1/26,WIP\n", encoding="utf-8")
            (tmp / "schema.json").write_text(json.dumps(SCHEMA), encoding="utf-8")
            run(tmp / "in.csv", tmp / "schema.json", tmp / "out")
            clean = (tmp / "out" / "clean.csv").read_text(encoding="utf-8")
            self.assertIn("X1,Bo Diaz,2026-03-01,In Progress", clean)
            self.assertIn("Rows read | 1", (tmp / "out" / "quality_report.md").read_text(encoding="utf-8"))

    def test_sample_file_end_to_end(self):
        root = Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory() as tmp:
            res = run(root / "sample_data" / "service_requests_raw.csv", root / "sample_data" / "schema.json", tmp)
        self.assertEqual(res.rows_in, 63)
        self.assertEqual(res.exact_duplicates + res.key_duplicates, 3)
        self.assertEqual(len(res.clean_rows) + len(res.review_rows), 60)
        self.assertGreaterEqual(len(res.review_rows), 6)


if __name__ == "__main__":
    unittest.main()
