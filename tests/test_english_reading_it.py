"""IT・AI用語カタカナ読み→英字辞書ビルダーのテスト."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from build_english_reading_it import (  # noqa: E402
    build_curated_entries,
    build_dictionary,
    parse_wikidata_bindings,
    parse_wikipedia_pages,
)


class TestEnglishReadingIt(unittest.TestCase):
    def test_curated_includes_antigravity_and_modern_ai_terms(self):
        entries = build_curated_entries()
        pairs = {(r, w) for r, w, _ in entries}
        self.assertIn(("あんちぐらびてぃ", "Antigravity"), pairs)
        self.assertIn(("あんちぐらびてぃ", "antigravity"), pairs)
        self.assertIn(("じぇみに", "Gemini"), pairs)
        self.assertIn(("くろーど", "Claude"), pairs)
        self.assertIn(("まりあでぃーびー", "MariaDB"), pairs)
        self.assertIn(("ぽすぐれ", "PostgreSQL"), pairs)
        self.assertIn(("れでぃす", "Redis"), pairs)

    def test_parse_wikidata_bindings_converts_katakana_label_and_p1814(self):
        bindings = [
            {
                "enLabel": {"value": "Kubernetes (software)"},
                "yomi": {"value": "くばねてぃす"},
                "jaLabel": {"value": "クーバネティス"},
            },
            {
                "enLabel": {"value": "Docker"},
                "jaLabel": {"value": "ドッカー"},
            },
            {
                # 日本語ラベルが漢字混じりで P1814 が無いものはスキップ
                "enLabel": {"value": "Japanese Word"},
                "jaLabel": {"value": "日本語ソフトウェア"},
            },
        ]
        entries = parse_wikidata_bindings(bindings)
        pairs = {(r, w) for r, w, _ in entries}
        self.assertIn(("くばねてぃす", "Kubernetes"), pairs)
        self.assertIn(("くーばねてぃす", "Kubernetes"), pairs)
        self.assertIn(("どっかー", "Docker"), pairs)
        self.assertFalse(any(w == "Japanese Word" for _, w in pairs))

    def test_parse_wikipedia_pages_extracts_katakana_lead_and_redirects(self):
        pages = [
            {
                "title": "CURL",
                "extract": "cURL（カール）は、さまざまなプロトコルを用いてデータを転送するツールである。",
                "redirects": [{"title": "カール"}],
            },
            {
                "title": "Systemd",
                "extract": "systemdはLinuxディストリビューションのシステム管理を担うソフトウェア群。",
                "redirects": [{"title": "システムディー"}],
            },
            {
                "title": "コンテナ仮想化 (ソフトウェア)",
                "extract": "コンテナ仮想化は軽量な仮想化技術。",
                "redirects": [],
            },
        ]
        entries = parse_wikipedia_pages(pages)
        pairs = {(r, w) for r, w, _ in entries}
        self.assertIn(("かーる", "cURL"), pairs)
        self.assertIn(("しすてむでぃー", "Systemd"), pairs)
        self.assertFalse(any(w == "コンテナ仮想化" for _, w in pairs))

    def test_build_dictionary_offline_writes_valid_tsv(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            out = Path(tmpdir) / "english_reading_it.tsv"
            count = build_dictionary(out, no_network=True)
            self.assertGreater(count, 40)
            text = out.read_text(encoding="utf-8")
            self.assertIn("あんちぐらびてぃ\tAntigravity\t名詞\n", text)

    def test_wikidata_qid_filter_keeps_q_words_like_qt(self):
        from build_english_reading_it import parse_wikidata_bindings

        bindings = [
            {"enLabel": {"value": "Qt"}, "jaLabel": {"value": "キュート"}, "yomi": {"value": "きゅーと"}},
            {"enLabel": {"value": "Q12345"}, "jaLabel": {"value": "テスト"}, "yomi": {"value": "てすと"}},
        ]
        entries = parse_wikidata_bindings(bindings)
        pairs = {(r, w) for r, w, _ in entries}
        self.assertIn(("きゅーと", "Qt"), pairs)
        self.assertFalse(any(w == "Q12345" for _, w in pairs))


if __name__ == "__main__":
    unittest.main()
