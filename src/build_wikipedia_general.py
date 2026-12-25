#!/usr/bin/env python3
"""日本語版 Wikipedia 公式ダンプ (CC BY-SA 4.0) から一般的な固有名詞・新語+読みを抽出する."""
import argparse
import gzip
import io
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import BinaryIO, List, Optional, TextIO

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    DictEntry,
    clean_word_label,
    is_valid_reading,
    normalize_reading,
    write_tsv,
)

USER_AGENT = "ime-dict-builder/0.1 (https://github.com/rapidtanu2/ime-dict-builder)"
DEFAULT_ABSTRACT_URL = (
    "https://dumps.wikimedia.org/jawiki/latest/jawiki-latest-abstract.xml.gz"
)

_WIKI_TITLE_PREFIX = "Wikipedia:"
_KATAKANA_ONLY_RE = re.compile(r"^[ァ-ヶー・]{2,24}$")
_PURE_HIRAGANA_RE = re.compile(r"^[ぁ-ゖー]+$")
_ABSTRACT_PAREN_RE = re.compile(r"^[^（(\n]{1,60}?[（(]([^）)\n]{2,60})[）)]")
_PAREN_SPLIT_RE = re.compile(r"[、,・/；;]")


def extract_reading_from_abstract(title: str, abstract: str) -> Optional[str]:
    """Wikipedia の記事タイトルと冒頭アブストラクトからひらがな読みを抽出する."""
    word = clean_word_label(title)
    if not word:
        return None

    m = _ABSTRACT_PAREN_RE.match(abstract.strip())
    if m:
        inner = m.group(1).strip()
        first_part = _PAREN_SPLIT_RE.split(inner, maxsplit=1)[0].strip()
        # 「読み: ...」や「よみ: ...」のような接頭辞があれば除去
        first_part = re.sub(r"^(?:読み|よみ)\s*[:：]\s*", "", first_part)
        if first_part and any("\u3041" <= ch <= "\u30f6" for ch in first_part):
            candidate = normalize_reading(first_part)
            if (
                len(candidate) >= 2
                and _PURE_HIRAGANA_RE.match(candidate)
                and is_valid_reading(candidate)
            ):
                return candidate

    if _KATAKANA_ONLY_RE.match(word):
        candidate = normalize_reading(word)
        if (
            len(candidate) >= 2
            and _PURE_HIRAGANA_RE.match(candidate)
            and is_valid_reading(candidate)
        ):
            return candidate

    return None


def parse_wikipedia_abstract_stream(
    stream: BinaryIO,
    limit: int = 5000,
) -> List[DictEntry]:
    """jawiki-latest-abstract.xml のバイナリストリームを省メモリで逐次パースする."""
    entries: List[DictEntry] = []
    context = ET.iterparse(stream, events=("end",))

    for _, elem in context:
        if elem.tag != "doc":
            continue

        raw_title = (elem.findtext("title") or "").strip()
        if raw_title.startswith(_WIKI_TITLE_PREFIX):
            raw_title = raw_title[len(_WIKI_TITLE_PREFIX) :].strip()
        abstract = (elem.findtext("abstract") or "").strip()

        word = clean_word_label(raw_title)
        if word and ":" not in word:
            reading = extract_reading_from_abstract(word, abstract)
            if reading:
                entries.append((reading, word, "名詞"))

        elem.clear()
        if len(entries) >= limit:
            break

    return entries


def parse_wikipedia_titles_stream(
    stream: TextIO,
    limit: int = 5000,
) -> List[DictEntry]:
    """jawiki-latest-all-titles-in-ns0 形式の1行1タイトルからカタカナ新語を抽出する."""
    entries: List[DictEntry] = []
    for line in stream:
        raw = line.strip()
        if not raw or raw == "page_title":
            continue
        word = clean_word_label(raw.replace("_", " "))
        if not word or not _KATAKANA_ONLY_RE.match(word):
            continue
        reading = normalize_reading(word)
        if (
            len(reading) >= 2
            and _PURE_HIRAGANA_RE.match(reading)
            and is_valid_reading(reading)
        ):
            entries.append((reading, word, "名詞"))
            if len(entries) >= limit:
                break
    return entries


def _open_maybe_gzip_binary(path: Path) -> BinaryIO:
    raw = path.open("rb")
    if path.suffix == ".gz":
        return gzip.GzipFile(fileobj=raw)
    return raw


def fetch_wikipedia_abstract_dump(
    url: str = DEFAULT_ABSTRACT_URL,
    limit: int = 5000,
) -> List[DictEntry]:
    """Wikimedia 公式ダンプ (jawiki-latest-abstract.xml.gz) をストリーミング取得する."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        with gzip.GzipFile(fileobj=resp) as gz:
            return parse_wikipedia_abstract_stream(gz, limit=limit)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", help="ローカルの jawiki-latest-abstract.xml(.gz) パス")
    p.add_argument("--titles-input", help="ローカルの jawiki-latest-all-titles-in-ns0(.gz) パス")
    p.add_argument("--url", default=DEFAULT_ABSTRACT_URL, help="abstract ダンプ URL")
    p.add_argument("--limit", type=int, default=5000, help="抽出上限件数")
    p.add_argument("--out", required=True, help="出力先 TSV ファイルパス")
    args = p.parse_args()

    entries: List[DictEntry] = []
    if args.input:
        with _open_maybe_gzip_binary(Path(args.input)) as stream:
            entries.extend(parse_wikipedia_abstract_stream(stream, limit=args.limit))
    elif args.titles_input:
        with _open_maybe_gzip_binary(Path(args.titles_input)) as bstream:
            with io.TextIOWrapper(bstream, encoding="utf-8", errors="replace") as tstream:
                entries.extend(parse_wikipedia_titles_stream(tstream, limit=args.limit))
    else:
        entries.extend(fetch_wikipedia_abstract_dump(url=args.url, limit=args.limit))

    count = write_tsv(entries, Path(args.out))
    print(f"Wrote {count} entries to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
