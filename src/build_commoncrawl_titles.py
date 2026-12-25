#!/usr/bin/env python3
"""Common Crawl インデックス (cluster.idx 二分探索 + CDX/WARC Range GET) で <title> から辞書を生成する.

個人用・ローカル生成向けスクリプト（対象サーバーへ直接アクセスせず Common Crawl アーカイブのみを参照）。
GitHub Actions の公開リリースワークフロー (build-dicts.yml) には含めない。
"""
import argparse
import gzip
import json
import sys
import urllib.request
from pathlib import Path
from typing import Callable, Dict, List, NamedTuple, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DictEntry, write_tsv  # noqa: E402
from commoncrawl_titles_poc import (  # noqa: E402
    HTML_TITLE_RE,
    decompress_partial_gzip,
    parse_dict_title,
)

USER_AGENT = "ime-dict-builder/0.1 (https://github.com/rapidtanu2/ime-dict-builder)"
COMMONCRAWL_DATA_BASE = "https://data.commoncrawl.org"
DEFAULT_CRAWL = "CC-MAIN-2024-51"

TARGET_DOMAINS: Dict[str, Tuple[str, str]] = {
    "nicovideo": ("dic.nicovideo.jp", "a/"),
    "pixiv": ("dic.pixiv.net", "a/"),
}

RangeFetcher = Callable[[str, int, int], bytes]


class ClusterEntry(NamedTuple):
    """cluster.idx の 1 行を表す構造体."""

    surt: str
    filename: str
    offset: int
    length: int


class CdxRecord(NamedTuple):
    """CDX シャード内の 1 レコードを表す構造体."""

    surt: str
    url: str
    filename: str
    offset: int
    length: int
    status: str
    mime: str


def url_to_surt_prefix(domain: str, path_prefix: str = "") -> str:
    """ドメインとパスプレフィックスから SURT プレフィックスを生成する."""
    parts = [p for p in domain.strip().lower().split(".") if p]
    reversed_domain = ",".join(reversed(parts))
    cleaned_path = path_prefix.lstrip("/")
    return f"{reversed_domain})/{cleaned_path}"


def parse_cluster_idx_line(line: str) -> Optional[ClusterEntry]:
    """cluster.idx の 1 行をパースする."""
    stripped = line.strip()
    if not stripped:
        return None
    parts = stripped.split()
    if len(parts) < 5:
        return None
    surt = parts[0]
    filename = parts[2]
    try:
        offset = int(parts[3])
        length = int(parts[4])
    except ValueError:
        return None
    return ClusterEntry(surt=surt, filename=filename, offset=offset, length=length)


def _extract_complete_lines(
    chunk: bytes,
    start: int,
    end: int,
    total_size: int,
) -> List[ClusterEntry]:
    """バイト範囲チャンクから境界切れのない完全な cluster.idx 行を抽出する."""
    text = chunk.decode("utf-8", errors="replace")
    if start > 0:
        first_nl = text.find("\n")
        if first_nl == -1:
            return []
        text = text[first_nl + 1 :]
    if end < total_size - 1:
        last_nl = text.rfind("\n")
        if last_nl == -1:
            return []
        text = text[:last_nl]

    entries: List[ClusterEntry] = []
    for line in text.splitlines():
        entry = parse_cluster_idx_line(line)
        if entry is not None:
            entries.append(entry)
    return entries


def binary_search_cluster_idx(
    fetch_range: Callable[[int, int], bytes],
    total_size: int,
    target_surt: str,
    window_size: int = 65536,
) -> List[ClusterEntry]:
    """cluster.idx を HTTP Range GET 等で二分探索し、target_surt を含み得るシャード群を返す."""
    if total_size <= 0:
        return []

    lo = 0
    hi = total_size
    max_iters = 40

    for _ in range(max_iters):
        if hi - lo <= window_size:
            break
        mid = (lo + hi) // 2
        win_start = max(0, mid - window_size // 2)
        win_end = min(total_size - 1, win_start + window_size - 1)
        chunk = fetch_range(win_start, win_end)
        entries = _extract_complete_lines(chunk, win_start, win_end, total_size)
        if not entries:
            break

        first_surt = entries[0].surt
        last_surt = entries[-1].surt
        if target_surt < first_surt:
            hi = win_start + window_size // 4
        elif target_surt > last_surt:
            lo = win_end - window_size // 4
        else:
            lo = win_start
            hi = win_end + 1
            break

    scan_start = max(0, lo - window_size // 2)
    scan_end = min(total_size - 1, hi + window_size // 2)
    chunk = fetch_range(scan_start, scan_end)
    entries = _extract_complete_lines(chunk, scan_start, scan_end, total_size)
    if not entries:
        return []

    matched: List[ClusterEntry] = []
    for idx, entry in enumerate(entries):
        next_surt = entries[idx + 1].surt if idx + 1 < len(entries) else None
        # シャードの開始 SURT が target_surt 以前で、次のシャード開始が target_surt より後なら候補に含める
        if entry.surt.startswith(target_surt):
            matched.append(entry)
        elif entry.surt <= target_surt and (next_surt is None or next_surt > target_surt):
            matched.append(entry)
    return matched


def parse_cdxj_lines(text: str, surt_prefix: str) -> List[CdxRecord]:
    """CDXJ テキストから対象 SURT プレフィックスかつ 200 HTML のレコードを抽出する."""
    records: List[CdxRecord] = []
    for line in text.splitlines():
        parts = line.strip().split(" ", 2)
        if len(parts) < 3:
            continue
        surt, _ts, raw_json = parts
        if not surt.startswith(surt_prefix):
            continue
        try:
            meta = json.loads(raw_json)
        except json.JSONDecodeError:
            continue

        status = str(meta.get("status", ""))
        mime = str(meta.get("mime", ""))
        if status != "200" or "html" not in mime.lower():
            continue

        filename = meta.get("filename", "")
        try:
            offset = int(meta["offset"])
            length = int(meta["length"])
        except (KeyError, TypeError, ValueError):
            continue

        if not filename:
            continue
        records.append(
            CdxRecord(
                surt=surt,
                url=str(meta.get("url", "")),
                filename=filename,
                offset=offset,
                length=length,
                status=status,
                mime=mime,
            )
        )
    return records


def extract_title_from_warc_chunk(chunk: bytes) -> Optional[str]:
    """WARC レコード先頭の gzip チャンクから <title> 文字列を抽出する."""
    text = decompress_partial_gzip(chunk)
    m = HTML_TITLE_RE.search(text)
    if not m:
        return None
    return m.group(1)


class HttpRangeClient:
    """Common Crawl data.commoncrawl.org 用の HEAD / Range GET クライアント."""

    def __init__(self, base_url: str = COMMONCRAWL_DATA_BASE) -> None:
        self.base_url = base_url.rstrip("/")

    def get_content_length(self, rel_path: str) -> int:
        url = f"{self.base_url}/{rel_path.lstrip('/')}"
        req = urllib.request.Request(
            url,
            method="HEAD",
            headers={"User-Agent": USER_AGENT},
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            return int(resp.headers["Content-Length"])

    def fetch_range(self, rel_path: str, start: int, end: int) -> bytes:
        url = f"{self.base_url}/{rel_path.lstrip('/')}"
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Range": f"bytes={start}-{end}",
            },
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.read()


def collect_titles_for_target(
    client: HttpRangeClient,
    crawl: str,
    domain: str,
    path_prefix: str = "",
    limit: int = 100,
    warc_bytes: int = 16384,
) -> List[DictEntry]:
    """指定ドメインの <title> を Common Crawl から Range GET で収集する."""
    cluster_path = f"cc-index/collections/{crawl}/indexes/cluster.idx"
    total_size = client.get_content_length(cluster_path)
    target_surt = url_to_surt_prefix(domain, path_prefix)

    cluster_entries = binary_search_cluster_idx(
        lambda s, e: client.fetch_range(cluster_path, s, e),
        total_size=total_size,
        target_surt=target_surt,
    )

    entries: List[DictEntry] = []
    for ce in cluster_entries:
        if len(entries) >= limit:
            break
        cdx_path = f"cc-index/collections/{crawl}/indexes/{ce.filename}"
        gz_shard = client.fetch_range(cdx_path, ce.offset, ce.offset + ce.length - 1)
        cdx_text = gzip.decompress(gz_shard).decode("utf-8", errors="replace")
        records = parse_cdxj_lines(cdx_text, target_surt)

        for rec in records:
            if len(entries) >= limit:
                break
            fetch_end = rec.offset + min(rec.length, warc_bytes) - 1
            warc_chunk = client.fetch_range(rec.filename, rec.offset, fetch_end)
            raw_title = extract_title_from_warc_chunk(warc_chunk)
            if not raw_title:
                continue
            parsed = parse_dict_title(raw_title)
            if parsed is not None:
                entries.append(parsed)

    return entries


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--crawl", default=DEFAULT_CRAWL, help="Common Crawl コレクション ID")
    p.add_argument(
        "--target",
        choices=["all", *sorted(TARGET_DOMAINS.keys())],
        default="all",
        help="抽出対象サイト",
    )
    p.add_argument("--limit", type=int, default=100, help="ターゲットあたりの抽出上限")
    p.add_argument("--warc-bytes", type=int, default=16384, help="WARC 先頭取得バイト数")
    p.add_argument("--out", required=True, help="出力先 TSV ファイルパス")
    args = p.parse_args()

    client = HttpRangeClient()
    targets = (
        list(TARGET_DOMAINS.values())
        if args.target == "all"
        else [TARGET_DOMAINS[args.target]]
    )

    all_entries: List[DictEntry] = []
    for domain, path_prefix in targets:
        try:
            all_entries.extend(
                collect_titles_for_target(
                    client=client,
                    crawl=args.crawl,
                    domain=domain,
                    path_prefix=path_prefix,
                    limit=args.limit,
                    warc_bytes=args.warc_bytes,
                )
            )
        except Exception as exc:
            print(f"[warn] Common Crawl fetch skipped for {domain}: {exc}", file=sys.stderr)

    count = write_tsv(all_entries, Path(args.out))
    print(f"Wrote {count} entries to {args.out} (crawl={args.crawl})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
