#!/usr/bin/env python3
"""MusicBrainz API (CC0) からアーティスト名と読み仮名を収集して TSV を生成する."""
import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    DictEntry,
    clean_word_label,
    is_valid_reading,
    normalize_reading,
    write_tsv,
)

USER_AGENT = "ime-dict-builder/0.1 (https://github.com/rapidtanu2/ime-dict-builder)"
MUSICBRAINZ_API_URL = "https://musicbrainz.org/ws/2/artist"

_KANA_CHAR_RE = re.compile(r"[ぁ-ゖァ-ヶ]")
_PURE_HIRAGANA_RE = re.compile(r"^[ぁ-ゖー]+$")


def extract_kana_reading(raw: str) -> Optional[str]:
    """sort-name や alias 文字列からひらがな読みを抽出する（ローマ字のみ等は除外）."""
    if not raw or not _KANA_CHAR_RE.search(raw):
        return None
    cleaned = raw.replace(",", "").replace("、", "")
    reading = normalize_reading(cleaned)
    if not reading or not _PURE_HIRAGANA_RE.match(reading) or not is_valid_reading(reading):
        return None
    return reading


def parse_musicbrainz_artists(artists: Iterable[Dict[str, Any]]) -> List[DictEntry]:
    """MusicBrainz API の artists 配列から (読み, アーティスト名, 品詞) を抽出する."""
    entries: List[DictEntry] = []
    for artist in artists:
        raw_name = artist.get("name", "")
        word = clean_word_label(raw_name)
        if not word:
            continue

        candidates: List[str] = []
        sort_name = artist.get("sort-name", "")
        if sort_name:
            candidates.append(sort_name)

        for alias in artist.get("aliases", []) or []:
            locale = alias.get("locale") or ""
            if locale and not locale.startswith("ja"):
                continue
            for key in ("name", "sort-name"):
                val = alias.get(key, "")
                if val:
                    candidates.append(val)

        for cand in candidates:
            reading = extract_kana_reading(cand)
            if reading:
                entries.append((reading, word, "名詞"))

    return entries


def fetch_musicbrainz_artists(
    query: str = "country:JP",
    limit: int = 1000,
    sleep_sec: float = 1.1,
) -> List[DictEntry]:
    """MusicBrainz API からページネーションしつつアーティスト読みを収集する."""
    entries: List[DictEntry] = []
    offset = 0
    page_size = 100

    while len(entries) < limit:
        batch_limit = min(page_size, limit - len(entries))
        url = MUSICBRAINZ_API_URL + "?" + urllib.parse.urlencode(
            {
                "query": query,
                "fmt": "json",
                "limit": batch_limit,
                "offset": offset,
            }
        )
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        artists = data.get("artists", [])
        if not artists:
            break

        entries.extend(parse_musicbrainz_artists(artists))
        offset += len(artists)
        total_count = int(data.get("count", 0))
        if offset >= total_count or len(artists) < batch_limit:
            break
        if sleep_sec > 0:
            time.sleep(sleep_sec)

    return entries


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--query", default="country:JP", help="MusicBrainz 検索クエリ")
    p.add_argument("--limit", type=int, default=1000, help="取得目標件数")
    p.add_argument("--out", required=True, help="出力先 TSV ファイルパス")
    args = p.parse_args()

    entries = fetch_musicbrainz_artists(query=args.query, limit=args.limit)
    count = write_tsv(entries, Path(args.out))
    print(f"Wrote {count} entries to {args.out} (query={args.query})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
