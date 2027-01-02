import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from build_brands_companies import build_brands_companies  # noqa: E402
from common import write_tsv  # noqa: E402


class TestBrandsCompanies(unittest.TestCase):
    def test_seed_contains_jins_and_common_brands(self) -> None:
        entries = build_brands_companies(limit=500, skip_remote=True)
        pairs = {(reading, word) for reading, word, _ in entries}
        self.assertIn(("じんず", "JINS"), pairs)
        self.assertIn(("ゆにくろ", "UNIQLO"), pairs)
        self.assertIn(("じーゆー", "GU"), pairs)
        self.assertIn(("むじるし", "MUJI"), pairs)

    def test_write_tsv_roundtrip(self) -> None:
        entries = build_brands_companies(limit=500, skip_remote=True)
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = Path(tmpdir) / "brands_companies.tsv"
            count = write_tsv(entries, out_path)
            self.assertGreater(count, 50)
            content = out_path.read_text(encoding="utf-8")
            self.assertIn("じんず\tJINS\t名詞", content)


if __name__ == "__main__":
    unittest.main()
