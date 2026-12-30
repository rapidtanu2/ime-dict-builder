import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from build_daily_abbreviations import build_daily_abbreviations  # noqa: E402
from build_stations_landmarks import build_stations_landmarks, strip_railway_company_prefix  # noqa: E402
from build_vehicles import build_vehicles  # noqa: E402
from build_wikipedia_popular import build_entries_from_extracts  # noqa: E402


class TestNewDictionaries(unittest.TestCase):
    def test_stations_landmarks_offline(self) -> None:
        entries = build_stations_landmarks(limit=200, skip_remote=True)
        pairs = {(reading, word) for reading, word, _ in entries}
        self.assertIn(("にしなかじまみなみがた", "西中島南方"), pairs)
        self.assertIn(("かんさいくうこう", "関西国際空港"), pairs)
        self.assertEqual("新大阪駅", strip_railway_company_prefix("JR西日本新大阪駅"))
        self.assertEqual("新宿駅", strip_railway_company_prefix("東京メトロ新宿駅"))
        self.assertEqual("十三駅", strip_railway_company_prefix("阪急十三駅"))
        self.assertEqual("御堂筋線", strip_railway_company_prefix("御堂筋線"))

    def test_daily_abbreviations(self) -> None:
        entries = build_daily_abbreviations(limit=500)
        pairs = {(reading, word) for reading, word, _ in entries}
        self.assertIn(("ぴーでぃーえふ", "PDF"), pairs)
        self.assertIn(("わいふぁい", "Wi-Fi"), pairs)

    def test_vehicles_offline(self) -> None:
        entries = build_vehicles(limit=200, skip_remote=True)
        pairs = {(reading, word) for reading, word, _ in entries}
        self.assertIn(("でぃーえすせぶんくろすばっく", "DS 7 CROSSBACK"), pairs)
        self.assertIn(("ぷりうす", "プリウス"), pairs)

    def test_wikipedia_popular_extract_parser(self) -> None:
        extracts = {
            "新幹線": "新幹線（しんかんせん）は、日本の高速鉄道である。",
            "JINS": "JINS（ジンズ）は日本のアイウェアブランドである。",
        }
        entries = build_entries_from_extracts(extracts)
        pairs = {(reading, word) for reading, word, _ in entries}
        self.assertIn(("しんかんせん", "新幹線"), pairs)
        self.assertIn(("じんず", "JINS"), pairs)


if __name__ == "__main__":
    unittest.main()
