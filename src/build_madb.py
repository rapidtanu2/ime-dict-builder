#!/usr/bin/env python3
"""文化庁 メディア芸術データベース (MADB) SPARQL (CC BY 4.0) から作品名・読みを収集する."""
import argparse
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    DictEntry,
    clean_word_label,
    is_valid_reading,
    normalize_reading,
    write_tsv,
)

USER_AGENT = "ime-dict-builder/0.1 (https://github.com/rapidtanu2/ime-dict-builder)"
MADB_SPARQL_ENDPOINTS: Tuple[str, ...] = (
    "https://mediaarts-db.artmuseums.go.jp/sparql",
    "https://mediag.bunka.go.jp/sparql",
)

CATEGORY_CLASS_URIS: Dict[str, Optional[str]] = {
    "all": None,
    "anime": "https://mediaarts-db.bunka.go.jp/data/class/AnimationWork",
    "manga": "https://mediaarts-db.bunka.go.jp/data/class/MangaWork",
    "game": "https://mediaarts-db.bunka.go.jp/data/class/GameWork",
}

_KANA_CHAR_RE = re.compile(r"[ぁ-ゖァ-ヶ]")
_PURE_HIRAGANA_RE = re.compile(r"^[ぁ-ゖー]+$")


def build_madb_sparql(category: str = "all", limit: int = 3000) -> str:
    """MADB SPARQL クエリ文字列を生成する."""
    class_uri = CATEGORY_CLASS_URIS[category]
    type_clause = f"  ?item a <{class_uri}> .\n" if class_uri else ""
    return (
        "PREFIX schema: <https://schema.org/>\n"
        "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n"
        "SELECT DISTINCT ?title ?kana WHERE {\n"
        f"{type_clause}"
        "  ?item rdfs:label ?title .\n"
        "  ?item schema:alternateName ?kana .\n"
        '  FILTER(LANG(?title) = "ja" || LANG(?title) = "")\n'
        "}\n"
        f"LIMIT {limit}\n"
    )


def _normalize_madb_kana(raw: str) -> Optional[str]:
    if not raw or not _KANA_CHAR_RE.search(raw):
        return None
    reading = normalize_reading(raw)
    if not reading or not _PURE_HIRAGANA_RE.match(reading) or not is_valid_reading(reading):
        return None
    return reading


def parse_madb_bindings(bindings: Iterable[Dict[str, Any]]) -> List[DictEntry]:
    """MADB SPARQL の results.bindings から (読み, 作品名, 品詞) を抽出する."""
    entries: List[DictEntry] = []
    for row in bindings:
        raw_title = (row.get("title") or row.get("label") or {}).get("value", "")
        raw_kana = (row.get("kana") or row.get("yomi") or {}).get("value", "")
        word = clean_word_label(raw_title)
        reading = _normalize_madb_kana(raw_kana)
        if not word or not reading:
            continue
        entries.append((reading, word, "名詞"))
    return entries


def fetch_madb_entries(
    category: str = "all",
    limit: int = 3000,
    endpoints: Tuple[str, ...] = MADB_SPARQL_ENDPOINTS,
) -> List[DictEntry]:
    """MADB SPARQL エンドポイントへ問い合わせて作品名と読みを取得する."""
    sparql = build_madb_sparql(category=category, limit=limit)
    last_exc: Optional[Exception] = None

    for endpoint in endpoints:
        url = endpoint + "?" + urllib.parse.urlencode(
            {"query": sparql, "format": "json"}
        )
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/sparql-results+json, application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            bindings = data.get("results", {}).get("bindings", [])
            return parse_madb_bindings(bindings)
        except Exception as exc:
            last_exc = exc

    if last_exc is not None:
        raise last_exc
    return []


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--category",
        choices=sorted(CATEGORY_CLASS_URIS.keys()),
        default="all",
        help="取得対象カテゴリ",
    )
    p.add_argument("--limit", type=int, default=3000, help="取得上限件数")
    p.add_argument("--out", required=True, help="出力先 TSV ファイルパス")
    args = p.parse_args()

    entries = fetch_madb_entries(category=args.category, limit=args.limit)
    count = write_tsv(entries, Path(args.out))
    print(f"Wrote {count} entries to {args.out} (category={args.category})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
