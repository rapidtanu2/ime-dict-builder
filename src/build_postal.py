#!/usr/bin/env python3
"""日本郵便 公式 CSV (utf_ken_all.zip) から 7桁郵便番号 → 住所変換用 TSV を生成する."""
import argparse
import csv
import io
import sys
import urllib.request
import zipfile
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DictEntry, write_tsv  # noqa: E402

POSTAL_ZIP_URL = "https://www.post.japanpost.jp/zipcode/dl/utf/zip/utf_ken_all.zip"
USER_AGENT = "ime-dict-builder/0.1 (https://github.com/rapidtanu2/ime-dict-builder)"


def parse_postal_csv(csv_text: str) -> List[DictEntry]:
    """日本郵便 UTF-8 CSV テキストから (郵便番号, 住所, 品詞) 一覧を抽出する."""
    entries: List[DictEntry] = []
    reader = csv.reader(io.StringIO(csv_text))
    for row in reader:
        if len(row) < 9:
            continue
        zipcode = row[2].strip()
        pref = row[6].strip()
        city = row[7].strip()
        town = row[8].strip()
        if len(zipcode) != 7 or not zipcode.isdigit():
            continue
        if town == "以下に掲載がない場合":
            town = ""
        # 括弧注記（例: 「〜（次のビルを除く）」）を除去
        if "（" in town:
            town = town.split("（", 1)[0]
        address = f"{pref}{city}{town}".strip()
        if address:
            entries.append((zipcode, address, "名詞"))
    return entries


def fetch_and_build(out_path: Path) -> int:
    req = urllib.request.Request(POSTAL_ZIP_URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        zip_bytes = resp.read()

    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if not csv_names:
            raise RuntimeError("CSV not found inside utf_ken_all.zip")
        csv_text = zf.read(csv_names[0]).decode("utf-8")

    entries = parse_postal_csv(csv_text)
    return write_tsv(entries, out_path)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, help="出力先 TSV ファイルパス")
    args = p.parse_args()

    count = fetch_and_build(Path(args.out))
    print(f"Wrote {count} postal entries to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
