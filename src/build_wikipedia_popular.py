#!/usr/bin/env python3
"""Wikimedia Pageviews API (CC0) + 日本語版 Wikipedia (CC BY-SA 4.0) から人気記事の読み付き語彙を収集する."""
import argparse
import json
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_wikipedia_general import extract_reading_from_abstract  # noqa: E402
from common import DictEntry, clean_word_label, write_tsv  # noqa: E402

USER_AGENT = "ime-dict-builder/0.1 (https://github.com/rapidtanu2/ime-dict-builder)"
SKIP_PREFIXES = ("Wikipedia:", "Portal:", "Help:", "Template:", "Category:", "File:", "Special:", "特別:", "メインページ")


def fetch_top_pageviews(days_ago: int = 2, limit: int = 1000) -> List[str]:
    """Wikimedia Pageviews API から日本語版 Wikipedia の上位閲覧記事タイトルを取得する."""
    target = datetime.now(timezone.utc) - timedelta(days=days_ago)
    url = (
        "https://wikimedia.org/api/rest_v1/metrics/pageviews/top/"
        f"ja.wikipedia/all-access/{target:%Y/%m/%d}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    titles: List[str] = []
    items = data.get("items", [])
    if not items:
        return titles
    for article in items[0].get("articles", []):
        raw_title = str(article.get("article", "")).replace("_", " ").strip()
        if not raw_title or raw_title.startswith(SKIP_PREFIXES):
            continue
        titles.append(raw_title)
        if len(titles) >= limit:
            break
    return titles


def fetch_wikipedia_extracts(titles: List[str]) -> Dict[str, str]:
    """MediaWiki API で複数タイトルの冒頭テキストを一括取得する."""
    extracts: Dict[str, str] = {}
    batch_size = 20
    for i in range(0, len(titles), batch_size):
        batch = titles[i : i + batch_size]
        params = urllib.parse.urlencode(
            {
                "action": "query",
                "format": "json",
                "prop": "extracts",
                "exintro": "1",
                "explaintext": "1",
                "exsentences": "2",
                "redirects": "1",
                "titles": "|".join(batch),
            }
        )
        url = f"https://ja.wikipedia.org/w/api.php?{params}"
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        pages = data.get("query", {}).get("pages", {})
        for page in pages.values():
            title = str(page.get("title", "")).strip()
            extract = str(page.get("extract", "")).strip()
            if title and extract:
                extracts[title] = extract
    return extracts


def build_entries_from_extracts(extracts: Dict[str, str]) -> List[DictEntry]:
    """(タイトル, 冒頭要約) マップから (読み, 表記, 名詞) エントリを構築する."""
    dedup: Dict[Tuple[str, str, str], DictEntry] = {}
    for title, extract in extracts.items():
        word = clean_word_label(title)
        if not word or ":" in word:
            continue
        reading = extract_reading_from_abstract(word, extract)
        if reading:
            entry = (reading, word, "名詞")
            dedup[entry] = entry
    return list(dedup.values())


def build_wikipedia_popular(limit: int = 500, skip_remote: bool = False) -> List[DictEntry]:
    """人気記事ランキングから読み付き辞書を生成する."""
    if skip_remote:
        return []
    titles = fetch_top_pageviews(limit=limit)
    if not titles:
        return []
    extracts = fetch_wikipedia_extracts(titles)
    return build_entries_from_extracts(extracts)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--limit", type=int, default=500)
    p.add_argument("--skip-remote", action="store_true")
    p.add_argument("--out", required=True, help="出力先 TSV ファイルパス")
    args = p.parse_args()

    entries: List[DictEntry] = []
    if not args.skip_remote:
        try:
            entries = build_wikipedia_popular(limit=args.limit, skip_remote=False)
        except Exception as exc:
            print(f"Warning: Wikipedia popular fetch skipped ({exc})", file=sys.stderr)
    count = write_tsv(entries, Path(args.out))
    print(f"Wrote {count} entries to {args.out} (wikipedia_popular)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
