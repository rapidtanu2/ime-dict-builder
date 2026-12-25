"""NOTICE.md 自動生成のオフラインテスト."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from generate_notice import generate_notice_markdown  # noqa: E402


class TestGenerateNotice(unittest.TestCase):
    def test_generate_notice_markdown_includes_all_licenses(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            dist = Path(tmpdir)
            (dist / "musicbrainz_artists.tsv").write_text("あ\tA\t名詞\n", encoding="utf-8")
            (dist / "madb_works.tsv").write_text("い\tB\t名詞\nう\tC\t名詞\n", encoding="utf-8")
            (dist / "wikipedia_general.tsv").write_text("え\tD\t名詞\n", encoding="utf-8")
            (dist / "postal_jp.tsv").write_text("5330033\t大阪府\t名詞\n", encoding="utf-8")

            md = generate_notice_markdown(dist, generated_at="2026-12-25 00:00:00Z")
            self.assertIn("2026-12-25 00:00:00Z", md)
            self.assertIn("CC0 1.0", md)
            self.assertIn("CC BY 4.0", md)
            self.assertIn("CC BY-SA 4.0", md)
            self.assertIn("著作権主張なし", md)
            self.assertIn("`madb_works.tsv` | 2 |", md)


if __name__ == "__main__":
    unittest.main()
