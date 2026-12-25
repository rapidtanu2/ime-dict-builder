"""Common Crawl cluster.idx 二分探索 + CDX/WARC Range GET 抽出のオフラインテスト."""
import gzip
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from build_commoncrawl_titles import (  # noqa: E402
    binary_search_cluster_idx,
    extract_title_from_warc_chunk,
    parse_cdxj_lines,
    url_to_surt_prefix,
)
from commoncrawl_titles_poc import parse_dict_title  # noqa: E402


class TestCommonCrawlTitles(unittest.TestCase):
    def test_url_to_surt_prefix(self):
        self.assertEqual(
            url_to_surt_prefix("dic.nicovideo.jp", "a/"),
            "jp,nicovideo,dic)/a/",
        )
        self.assertEqual(
            url_to_surt_prefix("dic.pixiv.net", ""),
            "net,pixiv,dic)/",
        )

    def test_binary_search_cluster_idx_finds_target_shard(self):
        lines = []
        for i in range(60):
            surt = f"com,example,{i:03d})/"
            lines.append(f"{surt} 20241201000000 cdx-{i:05d}.gz {i * 100} 90 {i}")
        lines.append("jp,nicovideo,dic)/ 20241201000000 cdx-00100.gz 5000 1200 100")
        lines.append("jp,nicovideo,dic)/a/foo 20241201000000 cdx-00101.gz 6200 1500 101")
        for i in range(60):
            surt = f"org,ztest,{i:03d})/"
            lines.append(f"{surt} 20241201000000 cdx-{i + 200:05d}.gz {i * 100} 90 {i + 200}")

        blob = ("\n".join(lines) + "\n").encode("utf-8")

        def fake_fetch(start: int, end: int) -> bytes:
            return blob[start : end + 1]

        matched = binary_search_cluster_idx(
            fake_fetch,
            total_size=len(blob),
            target_surt="jp,nicovideo,dic)/a/",
            window_size=512,
        )
        filenames = [m.filename for m in matched]
        self.assertIn("cdx-00100.gz", filenames)

    def test_parse_cdxj_lines_filters_status_and_mime(self):
        cdxj = "\n".join(
            [
                'jp,nicovideo,dic)/a/test 20241201 {"url":"https://dic.nicovideo.jp/a/test","filename":"crawl-data/warc1.warc.gz","offset":"100","length":"5000","status":"200","mime":"text/html"}',
                'jp,nicovideo,dic)/a/notfound 20241201 {"url":"https://dic.nicovideo.jp/a/notfound","filename":"crawl-data/warc1.warc.gz","offset":"6000","length":"1000","status":"404","mime":"text/html"}',
                'jp,nicovideo,dic)/a/img 20241201 {"url":"https://dic.nicovideo.jp/a/img","filename":"crawl-data/warc1.warc.gz","offset":"7000","length":"1000","status":"200","mime":"image/png"}',
                'jp,other,site)/ 20241201 {"url":"https://other.jp/","filename":"crawl-data/warc1.warc.gz","offset":"8000","length":"1000","status":"200","mime":"text/html"}',
            ]
        )
        records = parse_cdxj_lines(cdxj, "jp,nicovideo,dic)/a/")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].url, "https://dic.nicovideo.jp/a/test")

    def test_extract_title_from_partial_warc_chunk(self):
        warc_payload = (
            "WARC/1.0\r\nContent-Type: application/http\r\n\r\n"
            "HTTP/1.1 200 OK\r\n\r\n"
            "<html><head>"
            "<title>ファム・スール (ふぁむすーる)とは【ピクシブ百科事典】</title>"
            "</head><body>" + ("x" * 2000) + "</body></html>"
        ).encode("utf-8")
        gz_full = gzip.compress(warc_payload)
        partial_chunk = gz_full[: len(gz_full) - 20]

        raw_title = extract_title_from_warc_chunk(partial_chunk)
        self.assertIsNotNone(raw_title)
        self.assertEqual(
            parse_dict_title(raw_title or ""),
            ("ふぁむすーる", "ファム・スール", "名詞"),
        )


if __name__ == "__main__":
    unittest.main()
