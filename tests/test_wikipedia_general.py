"""日本語版 Wikipedia ダンプ辞書ビルダーのオフラインテスト."""
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from build_wikipedia_general import (  # noqa: E402
    extract_reading_from_abstract,
    parse_wikipedia_abstract_stream,
    parse_wikipedia_titles_stream,
)


class TestWikipediaGeneralBuilder(unittest.TestCase):
    def test_extract_reading_from_abstract(self):
        self.assertEqual(
            extract_reading_from_abstract(
                "東淀川区",
                "東淀川区（ひがしよどがわく）は、大阪市を構成する24行政区のうちの一つ。",
            ),
            "ひがしよどがわく",
        )
        self.assertEqual(
            extract_reading_from_abstract(
                "推しの子 (漫画)",
                "【推しの子】（おしのこ、英語: Oshi no Ko）は、日本の漫画作品。",
            ),
            "おしのこ",
        )
        self.assertEqual(
            extract_reading_from_abstract(
                "サブスクリプション",
                "定額制のビジネスモデル。",
            ),
            "さぶすくりぷしょん",
        )
        self.assertIsNone(
            extract_reading_from_abstract(
                "山田太郎",
                "山田太郎（1980年1月1日 - ）は、日本の人物。",
            )
        )

    def test_parse_wikipedia_abstract_stream(self):
        sample_xml = """<feed>
          <doc>
            <title>Wikipedia: 淡路駅</title>
            <abstract>淡路駅（あわじえき）は、大阪府大阪市東淀川区にある駅。</abstract>
          </doc>
          <doc>
            <title>Wikipedia: Template:Infobox</title>
            <abstract>テンプレート（てんぷれーと）です。</abstract>
          </doc>
          <doc>
            <title>Wikipedia: ブロックチェーン</title>
            <abstract>暗号技術を用いた分散型台帳。</abstract>
          </doc>
        </feed>""".encode("utf-8")

        entries = parse_wikipedia_abstract_stream(io.BytesIO(sample_xml), limit=10)
        self.assertEqual(
            entries,
            [
                ("あわじえき", "淡路駅", "名詞"),
                ("ぶろっくちぇーん", "ブロックチェーン", "名詞"),
            ],
        )

    def test_parse_wikipedia_titles_stream(self):
        titles_text = "page_title\nアジャイル開発\nメタバース\nJava\nテスト_ケース\n"
        entries = parse_wikipedia_titles_stream(io.StringIO(titles_text), limit=10)
        self.assertEqual(entries, [("めたばーす", "メタバース", "名詞")])


if __name__ == "__main__":
    unittest.main()
