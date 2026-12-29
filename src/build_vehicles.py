#!/usr/bin/env python3
"""自動車メーカー・車種・バイク名の読み付き変換辞書を生成する."""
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

SEED_VEHICLES: List[Tuple[str, str]] = [
    ("でぃーえすせぶん", "DS7"),
    ("でぃーえすせぶんくろすばっく", "DS 7 CROSSBACK"),
    ("でぃーえすおーともびる", "DSオートモビル"),
    ("しとろえん", "シトロエン"),
    ("ぷじょー", "プジョー"),
    ("るのー", "ルノー"),
    ("びーえむだぶりゅー", "BMW"),
    ("あうでぃ", "Audi"),
    ("めるせですべんつ", "メルセデス・ベンツ"),
    ("ぽるしぇ", "ポルシェ"),
    ("ふぇらーり", "フェラーリ"),
    ("らんぼるぎーに", "ランボルギーニ"),
    ("てすら", "Tesla"),
    ("びーわいでぃー", "BYD"),
    ("ぷりうす", "プリウス"),
    ("しびっく", "シビック"),
    ("あるふぁーど", "アルファード"),
    ("べるふぁいあ", "ヴェルファイア"),
    ("じむにー", "ジムニー"),
    ("えぬぼっくす", "N-BOX"),
    ("やりす", "ヤリス"),
    ("ふぃっと", "フィット"),
    ("ろーどすたー", "ロードスター"),
    ("じーてぃーあーる", "GT-R"),
    ("れぼーぐ", "レヴォーグ"),
    ("ふぉれすたー", "フォレスター"),
    ("らぶふぉー", "RAV4"),
    ("はりあー", "ハリアー"),
    ("くらうん", "クラウン"),
    ("のあ", "ノア"),
    ("ぼくしー", "ヴォクシー"),
    ("すてっぷわごん", "ステップワゴン"),
    ("せれな", "セレナ"),
    ("らんくる", "ランクル"),
    ("らんどくるーざー", "ランドクルーザー"),
    ("はいえーす", "ハイエース"),
    ("あくとりお", "アクトロス"),
]


def fetch_wikidata_vehicles(limit: int = 2000) -> List[DictEntry]:
    """Wikidata SPARQL (CC0) から自動車モデル・メーカーの読み付き表記を取得する."""
    entries: List[DictEntry] = []
    for class_id in ("wd:Q3231690", "wd:Q786820"):
        sparql = f"""
        SELECT ?itemLabel ?yomi WHERE {{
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


def build_vehicles(limit: int = 3000, skip_remote: bool = False) -> List[DictEntry]:
    """シード語彙と Wikidata 自動車データを統合して返す."""
    entries: List[DictEntry] = []
    for raw_reading, word in SEED_VEHICLES:
        reading = normalize_reading(raw_reading)
        if word and is_valid_reading(reading):
            entries.append((reading, word, "名詞"))

    if not skip_remote:
        try:
            entries.extend(fetch_wikidata_vehicles(limit=max(500, limit // 2)))
        except Exception as exc:
            print(f"Warning: Wikidata vehicles fetch skipped ({exc})", file=sys.stderr)

    dedup: Dict[Tuple[str, str, str], DictEntry] = {}
    for entry in entries:
        dedup[entry] = entry
    return list(dedup.values())[:limit] if limit > 0 else list(dedup.values())


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--limit", type=int, default=3000)
    p.add_argument("--skip-remote", action="store_true")
    p.add_argument("--out", required=True, help="出力先 TSV ファイルパス")
    args = p.parse_args()

    entries = build_vehicles(limit=args.limit, skip_remote=args.skip_remote)
    count = write_tsv(entries, Path(args.out))
    print(f"Wrote {count} entries to {args.out} (vehicles)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
