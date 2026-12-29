#!/usr/bin/env python3
"""日本の鉄道駅・路線・空港・ランドマークの読み付き変換辞書を生成する."""
import argparse
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DictEntry, clean_word_label, is_valid_reading, normalize_reading, write_tsv  # noqa: E402

USER_AGENT = "ime-dict-builder/0.1 (https://github.com/rapidtanu2/ime-dict-builder)"

SEED_STATIONS_LANDMARKS: List[Tuple[str, str]] = [
    ("にしなかじまみなみがた", "西中島南方"),
    ("しのおおさか", "新大阪"),
    ("しんおおさか", "新大阪"),
    ("じゅうそう", "十三"),
    ("あわじ", "淡路"),
    ("そうぜんじ", "崇禅寺"),
    ("くにじま", "柴島"),
    ("はなてん", "放出"),
    ("うめだ", "梅田"),
    ("なんば", "難波"),
    ("てんのうじ", "天王寺"),
    ("あべのはるかす", "あべのハルカス"),
    ("かんさいくうこう", "関西国際空港"),
    ("かんくう", "関空"),
    ("いたみくうこう", "伊丹空港"),
    ("はねだくうこう", "羽田空港"),
    ("なりたくうこう", "成田空港"),
    ("とうきょうすかいつりー", "東京スカイツリー"),
    ("とうきょうどーむ", "東京ドーム"),
    ("きょうせらどーむ", "京セラドーム"),
    ("こうしえん", "甲子園"),
    ("おおさかじょう", "大阪城"),
    ("きよみずでら", "清水寺"),
    ("ふしみいなり", "伏見稲荷"),
    ("さんのみや", "三宮"),
    ("しぶや", "渋谷"),
    ("しんじゅく", "新宿"),
    ("いけぶくろ", "池袋"),
    ("あきはばら", "秋葉原"),
    ("おだいば", "お台場"),
    ("みどりのまどぐち", "みどりの窓口"),
    ("みどうすじせん", "御堂筋線"),
    ("はんきゅうでんしゃ", "阪急電車"),
    ("きょうとせん", "京都線"),
    ("こうべせん", "神戸線"),
    ("たからづかせん", "宝塚線"),
]


def fetch_wikidata_stations(limit: int = 3000) -> List[DictEntry]:
    """Wikidata SPARQL (CC0) から日本の鉄道駅・空港・路線の読み付き表記を取得する."""
    entries: List[DictEntry] = []
    for class_id in ("wd:Q55488", "wd:Q1248784", "wd:Q728937"):
        sparql = f"""
        SELECT ?itemLabel ?yomi WHERE {{
          ?item wdt:P17 wd:Q17 .
          ?item wdt:P31/wdt:P279* {class_id} .
          ?item wdt:P1814 ?yomi .
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "ja". }}
        }}
        LIMIT {limit}
        """
        url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode(
            {"query": sparql, "format": "json"}
        )
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/sparql-results+json",
            },
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        for row in data.get("results", {}).get("bindings", []):
            raw_label = row.get("itemLabel", {}).get("value", "")
            raw_yomi = row.get("yomi", {}).get("value", "")
            if not raw_label or raw_label.startswith("Q"):
                continue
            word = clean_word_label(raw_label)
            reading = normalize_reading(raw_yomi)
            if not word or not is_valid_reading(reading):
                continue
            entries.append((reading, word, "名詞"))
    return entries


def build_stations_landmarks(limit: int = 5000, skip_remote: bool = False) -> List[DictEntry]:
    """シード語彙と Wikidata 鉄道駅・空港データを統合して返す."""
    entries: List[DictEntry] = []
    for raw_reading, word in SEED_STATIONS_LANDMARKS:
        reading = normalize_reading(raw_reading)
        if word and is_valid_reading(reading):
            entries.append((reading, word, "名詞"))

    if not skip_remote:
        try:
            entries.extend(fetch_wikidata_stations(limit=max(500, limit // 3)))
        except Exception as exc:
            print(f"Warning: Wikidata stations fetch skipped ({exc})", file=sys.stderr)

    dedup: Dict[Tuple[str, str, str], DictEntry] = {}
    for entry in entries:
        dedup[entry] = entry
    return list(dedup.values())[:limit] if limit > 0 else list(dedup.values())


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--limit", type=int, default=5000)
    p.add_argument("--skip-remote", action="store_true")
    p.add_argument("--out", required=True, help="出力先 TSV ファイルパス")
    args = p.parse_args()

    entries = build_stations_landmarks(limit=args.limit, skip_remote=args.skip_remote)
    count = write_tsv(entries, Path(args.out))
    print(f"Wrote {count} entries to {args.out} (stations_landmarks)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
