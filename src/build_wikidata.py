#!/usr/bin/env python3
"""Wikidata SPARQL (CC0) からカテゴリ別の読み付き語彙を収集して TSV を生成する."""
import argparse
import sys
from pathlib import Path
from typing import Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    DictEntry,
    fetch_wikidata_sparql,
    parse_wikidata_yomi_bindings,
    write_tsv,
)

CATEGORY_CLASSES: Dict[str, str] = {
    "anime": "wd:Q1107",          # アニメ作品
    "artists": "wd:Q215380",      # 音楽グループ / バンド
    "singers": "wd:Q177220",      # 歌手
    "it_terms": "wd:Q7397",       # ソフトウェア
    "languages": "wd:Q9143",      # プログラミング言語
}


def fetch_wikidata_category(category: str, limit: int) -> List[DictEntry]:
    """指定カテゴリの Wikidata アイテムから (読み, 表記, 品詞) を取得する."""
    class_id = CATEGORY_CLASSES[category]
    sparql = f"""
    SELECT ?itemLabel ?yomi WHERE {{
      ?item wdt:P31/wdt:P279* {class_id} .
      ?item wdt:P1814 ?yomi .
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "ja". }}
    }}
    LIMIT {limit}
    """
    return parse_wikidata_yomi_bindings(fetch_wikidata_sparql(sparql))


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--category", choices=sorted(CATEGORY_CLASSES.keys()), required=True)
    p.add_argument("--limit", type=int, default=1000)
    p.add_argument("--out", required=True, help="出力先 TSV ファイルパス")
    args = p.parse_args()

    entries = fetch_wikidata_category(args.category, args.limit)
    count = write_tsv(entries, Path(args.out))
    print(f"Wrote {count} entries to {args.out} (category={args.category})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
