import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from build_kaomoji_emoji import build_curated_kaomoji_entries, parse_cldr_annotations
from common import write_tsv


class TestKaomojiEmojiBuilder(unittest.TestCase):
    def test_parse_cldr_annotations_extracts_kana_and_kanji_map(self) -> None:
        sample_xml = """<?xml version="1.0" encoding="UTF-8" ?>
        <ldml>
          <annotations>
            <annotation cp="🤭">くすくす | 口に手 | 笑い</annotation>
            <annotation cp="🤭" type="tts">口に手を当てた笑顔</annotation>
            <annotation cp="🐱">ネコ | 猫の顔</annotation>
          </annotations>
        </ldml>
        """.encode("utf-8")

        entries = parse_cldr_annotations(sample_xml)
        pairs = {(r, w) for r, w, _ in entries}

        self.assertIn(("くすくす", "🤭"), pairs)
        self.assertIn(("くす", "🤭"), pairs)
        self.assertIn(("えがお", "🤭"), pairs)
        self.assertIn(("ねこ", "🐱"), pairs)

    def test_curated_kaomoji_includes_kusu_and_tanuki(self) -> None:
        entries = build_curated_kaomoji_entries()
        pairs = {(r, w) for r, w, _ in entries}

        self.assertIn(("くす", "( ´艸｀)"), pairs)
        self.assertIn(("たぬき", "ᐢ⓿ᴥ⓿ᐢ"), pairs)

    def test_write_tsv_deduplicates_kaomoji_entries(self) -> None:
        entries = build_curated_kaomoji_entries()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "kaomoji_emoji.tsv"
            count = write_tsv(entries, out)
            self.assertGreater(count, 50)
            content = out.read_text(encoding="utf-8")
            self.assertIn("くす\t( ´艸｀)\t顔文字", content)


if __name__ == "__main__":
    unittest.main()
