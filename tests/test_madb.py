"""文化庁 MADB 辞書ビルダーのオフラインテスト."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from build_madb import build_madb_sparql, parse_madb_bindings  # noqa: E402


class TestMadbBuilder(unittest.TestCase):
    def test_build_madb_sparql_includes_category_class(self):
        q_all = build_madb_sparql(category="all", limit=100)
        self.assertIn("LIMIT 100", q_all)
        self.assertNotIn("AnimationWork", q_all)

        q_anime = build_madb_sparql(category="anime", limit=50)
        self.assertIn("AnimationWork", q_anime)
        self.assertIn("LIMIT 50", q_anime)

    def test_parse_madb_bindings_extracts_valid_entries(self):
        bindings = [
            {
                "title": {"value": "新世紀エヴァンゲリオン (アニメ)"},
                "kana": {"value": "シンセイキエヴァンゲリオン"},
            },
            {
                "title": {"value": "ゼルダの伝説"},
                "kana": {"value": "ぜるだのでんせつ"},
            },
            {
                "title": {"value": "無効な漢字読み"},
                "kana": {"value": "漢字"},
            },
        ]
        entries = parse_madb_bindings(bindings)
        self.assertEqual(
            entries,
            [
                ("しんせいきえゔぁんげりおん", "新世紀エヴァンゲリオン", "名詞"),
                ("ぜるだのでんせつ", "ゼルダの伝説", "名詞"),
            ],
        )


if __name__ == "__main__":
    unittest.main()
