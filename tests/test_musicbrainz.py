"""MusicBrainz アーティスト辞書ビルダーのオフラインテスト."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import common  # noqa: E402
from build_musicbrainz import extract_kana_reading, parse_musicbrainz_artists  # noqa: E402


class TestMusicBrainzBuilder(unittest.TestCase):
    def test_extract_kana_reading_filters_romaji_and_kanji(self):
        self.assertEqual(extract_kana_reading("ヨネヅ, ケンシ"), "よねづけんし")
        self.assertEqual(extract_kana_reading("サカナクション"), "さかなくしょん")
        self.assertIsNone(extract_kana_reading("Yonezu, Kenshi"))
        self.assertIsNone(extract_kana_reading("米津玄師"))
        self.assertIsNone(extract_kana_reading(""))

    def test_parse_musicbrainz_artists_extracts_sort_name_and_ja_aliases(self):
        artists = [
            {
                "name": "米津玄師",
                "sort-name": "Yonezu, Kenshi",
                "aliases": [
                    {"name": "よねづけんし", "sort-name": "ヨネヅケンシ", "locale": "ja"},
                    {"name": "Kenshi Yonezu", "locale": "en"},
                ],
            },
            {
                "name": "サカナクション (バンド)",
                "sort-name": "サカナクション",
                "aliases": [],
            },
            {
                "name": "BUMP OF CHICKEN",
                "sort-name": "BUMP OF CHICKEN",
                "aliases": [
                    {"name": "バンプ・オブ・チキン", "locale": "ja"},
                ],
            },
        ]
        entries = parse_musicbrainz_artists(artists)
        pairs = {(r, w) for r, w, _ in entries}
        self.assertIn(("よねづけんし", "米津玄師"), pairs)
        self.assertIn(("さかなくしょん", "サカナクション"), pairs)
        self.assertIn(("ばんぷおぶちきん", "BUMP OF CHICKEN"), pairs)
        self.assertFalse(any(r == "yonezukenshi" for r, _ in pairs))

        with tempfile.TemporaryDirectory() as tmpdir:
            out = Path(tmpdir) / "musicbrainz.tsv"
            count = common.write_tsv(entries, out)
            self.assertEqual(count, 3)


if __name__ == "__main__":
    unittest.main()
