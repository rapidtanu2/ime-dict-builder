#!/usr/bin/env python3
"""Common Crawl 経由で対象サーバー無負荷で <title> から表記+読みを抽出する PoC (Issue #368).

NOTE: index.commoncrawl.org のリアルタイム CDX API はワイルドカードクエリで 504 になりやすいため、
大規模収集時は cluster.idx + CDX シャードの Range GET または Parquet インデックス方式を推奨。
"""
import html
import re
import sys
import zlib
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DictEntry, is_valid_reading, normalize_reading  # noqa: E402

NICO_TITLE_RE = re.compile(r"^(.+?)とは\s*\((.+?)とは\)\s*\[.+?\]\s*-\s*ニコニコ大百科$")
PIXIV_TITLE_RE = re.compile(r"^(.+?)\s*\(([^()]+)\)とは【ピクシブ百科事典】$")
HTML_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)


def decompress_partial_gzip(chunk: bytes) -> str:
    """途中で切れた gzip WARC レコードの先頭部分を解凍して文字列化する."""
    dec = zlib.decompressobj(16 + zlib.MAX_WBITS)
    try:
        data = dec.decompress(chunk)
    except zlib.error:
        data = dec.flush()
    return data.decode("utf-8", errors="replace")


def parse_dict_title(raw_title: str) -> Optional[DictEntry]:
    """ニコニコ大百科 / ピクシブ百科事典の <title> から (読み, 表記, 品詞) を抽出する."""
    title = html.unescape(re.sub(r"\s+", " ", raw_title)).strip()

    m_nico = NICO_TITLE_RE.match(title)
    if m_nico:
        word = m_nico.group(1).strip()
        reading = normalize_reading(m_nico.group(2))
        if word and is_valid_reading(reading):
            return (reading, word, "名詞")

    m_pixiv = PIXIV_TITLE_RE.match(title)
    if m_pixiv:
        word = m_pixiv.group(1).strip()
        reading = normalize_reading(m_pixiv.group(2))
        if word and is_valid_reading(reading):
            return (reading, word, "名詞")

    return None
