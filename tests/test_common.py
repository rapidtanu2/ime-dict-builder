import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import build_postal  # noqa: E402
import common  # noqa: E402
import commoncrawl_titles_poc  # noqa: E402


class TestCommonAndParsers(unittest.TestCase):
    def test_normalize_reading_and_clean_word(self):
        self.assertEqual(common.normalize_reading("バンドリ・マイゴ"), "ばんどりまいご")
        self.assertEqual(common.clean_word_label("那由他 (漫画)"), "那由他")
        self.assertTrue(common.is_valid_reading("ばんどりー"))
        self.assertFalse(common.is_valid_reading("漢字"))

    def test_write_tsv_deduplicates_and_sorts(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dict.tsv"
            count = common.write_tsv(
                [
                    ("あぎー", "AGY", "固有名詞"),
                    ("あぎー", "AGY", "名詞"),
                    ("いぬ", "犬", "名詞"),
                ],
                out,
            )
            self.assertEqual(count, 2)
            lines = out.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines, ["あぎー\tAGY\t固有名詞", "いぬ\t犬\t名詞"])

    def test_parse_postal_csv(self):
        sample_csv = (
            '27104,"533  ","5330033","ｵｵｻｶﾌ","ｵｵｻｶｼﾋｶﾞｼﾖﾄﾞｶﾞﾜｸ","ﾋｶﾞｼﾅｶｼﾞﾏ",'
            '"大阪府","大阪市東淀川区","東中島",0,0,0,0,0,0\n'
            '27104,"533  ","5330000","ｵｵｻｶﾌ","ｵｵｻｶｼﾋｶﾞｼﾖﾄﾞｶﾞﾜｸ","ｲｶﾆｹｲｻｲｶﾞﾅｲﾊﾞｱｲ",'
            '"大阪府","大阪市東淀川区","以下に掲載がない場合",0,0,0,0,0,0\n'
        )
        entries = build_postal.parse_postal_csv(sample_csv)
        self.assertEqual(
            entries,
            [
                ("5330033", "大阪府大阪市東淀川区東中島", "名詞"),
                ("5330000", "大阪府大阪市東淀川区", "名詞"),
            ],
        )

    def test_parse_dict_title(self):
        nico = "BanG Dream! MyGO!!!!! // Ave Mujicaとは (バンドリマイゴアヴェムジカとは) [単語記事] - ニコニコ大百科"
        self.assertEqual(
            commoncrawl_titles_poc.parse_dict_title(nico),
            ("ばんどりまいごあゔぇむじか", "BanG Dream! MyGO!!!!! // Ave Mujica", "名詞"),
        )
        pixiv = "ファム・スール (ふぁむすーる)とは【ピクシブ百科事典】"
        self.assertEqual(
            commoncrawl_titles_poc.parse_dict_title(pixiv),
            ("ふぁむすーる", "ファム・スール", "名詞"),
        )


if __name__ == "__main__":
    unittest.main()
