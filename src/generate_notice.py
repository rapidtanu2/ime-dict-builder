#!/usr/bin/env python3
"""生成されたアドオン辞書ディレクトリ (dist/) から NOTICE.md を自動生成する."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional


class SourceMeta(NamedTuple):
    """辞書ファイルごとのデータソース・ライセンス情報."""

    source_name: str
    license_name: str
    attribution: str
    source_url: str


KNOWN_SOURCES: Dict[str, SourceMeta] = {
    "wikidata_anime.tsv": SourceMeta(
        source_name="Wikidata (アニメ作品)",
        license_name="CC0 1.0 Universal (Public Domain Dedication)",
        attribution="Wikidata contributors",
        source_url="https://www.wikidata.org/",
    ),
    "wikidata_artists.tsv": SourceMeta(
        source_name="Wikidata (音楽グループ・アーティスト)",
        license_name="CC0 1.0 Universal (Public Domain Dedication)",
        attribution="Wikidata contributors",
        source_url="https://www.wikidata.org/",
    ),
    "wikidata_it_terms.tsv": SourceMeta(
        source_name="Wikidata (IT・ソフトウェア用語)",
        license_name="CC0 1.0 Universal (Public Domain Dedication)",
        attribution="Wikidata contributors",
        source_url="https://www.wikidata.org/",
    ),
    "musicbrainz_artists.tsv": SourceMeta(
        source_name="MusicBrainz (アーティスト・読み仮名)",
        license_name="CC0 1.0 Universal (Public Domain Dedication)",
        attribution="MetaBrainz Foundation / MusicBrainz contributors",
        source_url="https://musicbrainz.org/",
    ),
    "madb_works.tsv": SourceMeta(
        source_name="文化庁 メディア芸術データベース (MADB)",
        license_name="CC BY 4.0 (Creative Commons Attribution 4.0 International)",
        attribution="文化庁 メディア芸術データベース (Media Arts Database, Agency for Cultural Affairs)",
        source_url="https://mediaarts-db.artmuseums.go.jp/",
    ),
    "wikipedia_general.tsv": SourceMeta(
        source_name="日本語版 Wikipedia 公式ダンプ",
        license_name="CC BY-SA 4.0 (Creative Commons Attribution-ShareAlike 4.0)",
        attribution="Wikipedia contributors",
        source_url="https://ja.wikipedia.org/",
    ),
    "english_reading_it.tsv": SourceMeta(
        source_name="Wikidata / 日本語版 Wikipedia / シードIT用語",
        license_name="CC0 1.0 / CC BY-SA 4.0 / MIT",
        attribution="Wikidata contributors, Wikipedia contributors, ime-dict-builder contributors",
        source_url="https://github.com/rapidtanu2/ime-dict-builder",
    ),
    "brands_companies.tsv": SourceMeta(
        source_name="Wikidata (日本企業・ブランド) / シード語彙",
        license_name="CC0 1.0 / MIT",
        attribution="Wikidata contributors, ime-dict-builder contributors",
        source_url="https://github.com/rapidtanu2/ime-dict-builder",
    ),
    "stations_landmarks.tsv": SourceMeta(
        source_name="Wikidata (日本の鉄道駅・空港・路線) / シード語彙",
        license_name="CC0 1.0 / MIT",
        attribution="Wikidata contributors, ime-dict-builder contributors",
        source_url="https://github.com/rapidtanu2/ime-dict-builder",
    ),
    "daily_abbreviations.tsv": SourceMeta(
        source_name="シード日常英字略語",
        license_name="MIT",
        attribution="ime-dict-builder contributors",
        source_url="https://github.com/rapidtanu2/ime-dict-builder",
    ),
    "vehicles.tsv": SourceMeta(
        source_name="Wikidata (自動車メーカー・車種) / シード語彙",
        license_name="CC0 1.0 / MIT",
        attribution="Wikidata contributors, ime-dict-builder contributors",
        source_url="https://github.com/rapidtanu2/ime-dict-builder",
    ),
    "wikipedia_popular.tsv": SourceMeta(
        source_name="Wikimedia Pageviews / 日本語版 Wikipedia",
        license_name="CC0 1.0 / CC BY-SA 4.0",
        attribution="Wikimedia Foundation, Wikipedia contributors",
        source_url="https://ja.wikipedia.org/",
    ),
    "kaomoji_emoji.tsv": SourceMeta(
        source_name="Unicode CLDR / シード顔文字",
        license_name="Unicode License v3 / MIT",
        attribution="Unicode, Inc. (CLDR) & ime-dict-builder contributors",
        source_url="https://cldr.unicode.org/",
    ),
    "postal_jp.tsv": SourceMeta(
        source_name="日本郵便 郵便番号データ (utf_ken_all.csv)",
        license_name="著作権主張なし（加工・再配布自由）",
        attribution="日本郵便株式会社",
        source_url="https://www.post.japanpost.jp/zipcode/dl/utf-zip.html",
    ),
}


def _count_lines(path: Path) -> int:
    with path.open("r", encoding="utf-8") as f:
        return sum(1 for line in f if line.strip())


def generate_notice_markdown(
    dist_dir: Path,
    generated_at: Optional[str] = None,
) -> str:
    """dist_dir 内の TSV ファイルを走査して NOTICE.md 文字列を生成する."""
    timestamp = generated_at or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ")
    tsv_files = sorted(dist_dir.glob("*.tsv"))

    lines: List[str] = [
        "# NOTICE — Addon Dictionary Data Licenses",
        "",
        f"Generated at: `{timestamp}`",
        "",
        "本リリースに含まれる辞書データファイル（`.tsv` / `.tsv.gz`）は、",
        "各データソースのライセンス条件に基づいて生成・配布されています。",
        "生成ツール本体のソースコードは MIT License です。",
        "",
        "## 収録ファイル別ライセンス一覧",
        "",
        "| ファイル名 | エントリ数 | データソース | ライセンス | 帰属表記 (Attribution) |",
        "| :--- | ---: | :--- | :--- | :--- |",
    ]

    for tsv_path in tsv_files:
        name = tsv_path.name
        count = _count_lines(tsv_path)
        meta = KNOWN_SOURCES.get(name)
        if meta is None:
            lines.append(
                f"| `{name}` | {count:,} | (カスタム/その他) | 要確認 | — |"
            )
        else:
            lines.append(
                f"| `{name}` | {count:,} | [{meta.source_name}]({meta.source_url}) "
                f"| {meta.license_name} | {meta.attribution} |"
            )

    lines.extend(
        [
            "",
            "## ライセンス条文・利用条件の補足",
            "",
            "- **CC0 1.0**: パブリックドメイン提供。帰属表記の義務はありませんが、出典として明記しています。",
            "- **CC BY 4.0**: 文化庁 メディア芸術データベース (MADB) 由来データを利用・再配布する際は、上記の帰属表記を維持してください。",
            "- **CC BY-SA 4.0**: 日本語版 Wikipedia 由来データを改変・再配布する際は、同一または互換のライセンス（CC BY-SA 4.0）を継承してください。",
            "- **Unicode License v3**: Unicode CLDR 絵文字アノテーションデータを含みます。",
            "- **MIT License**: 本リポジトリの生成スクリプトおよび一部キュレーションシード語彙に適用されます。",
            "- **日本郵便 郵便番号データ**: 日本郵便が著作権を主張していない公開データを使用しています。",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dist-dir", default="dist", help="生成済み TSV があるディレクトリ")
    p.add_argument("--out", default="dist/NOTICE.md", help="出力先 NOTICE.md パス")
    args = p.parse_args()

    dist_dir = Path(args.dist_dir)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    content = generate_notice_markdown(dist_dir)
    out_path.write_text(content, encoding="utf-8", newline="\n")
    print(f"Wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
