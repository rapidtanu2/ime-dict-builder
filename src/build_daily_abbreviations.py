#!/usr/bin/env python3
"""日常でよく使う英字略語・カタカナ語(英字変換)辞書を生成する."""
import argparse
import sys
from pathlib import Path
from typing import Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DictEntry, is_valid_reading, normalize_reading, write_tsv  # noqa: E402

SEED_ABBREVIATIONS: List[Tuple[str, str]] = [
    ("おーけー", "OK"),
    ("えぬじー", "NG"),
    ("ぴーでぃーえふ", "PDF"),
    ("ゆーあーるえる", "URL"),
    ("えすえぬえす", "SNS"),
    ("でぃーえむ", "DM"),
    ("でぃーあいわい", "DIY"),
    ("えふえーきゅー", "FAQ"),
    ("きゅーあんどえー", "Q&A"),
    ("えーえすえーぴー", "ASAP"),
    ("びーじーえむ", "BGM"),
    ("えむしー", "MC"),
    ("しーえむ", "CM"),
    ("ぴーあーる", "PR"),
    ("ぴーぶい", "PV"),
    ("えむぶい", "MV"),
    ("ぶいあいぴー", "VIP"),
    ("じーでぃーぴー", "GDP"),
    ("えすでぃーじーず", "SDGs"),
    ("えぬぴーおー", "NPO"),
    ("えぬじーおー", "NGO"),
    ("ぴーてぃーえー", "PTA"),
    ("ゆーえすびー", "USB"),
    ("わいふぁい", "Wi-Fi"),
    ("ぶるーとぅーす", "Bluetooth"),
    ("じーぴーえす", "GPS"),
    ("えるいーでぃー", "LED"),
    ("えるしーでぃー", "LCD"),
    ("おーれっど", "OLED"),
    ("いーぶい", "EV"),
    ("えいちぶい", "HV"),
    ("ぴーえいちいーぶい", "PHEV"),
    ("いーてぃーしー", "ETC"),
    ("えーびーえす", "ABS"),
    ("あいぴー", "IP"),
    ("ぶいぴーえぬ", "VPN"),
    ("おーえす", "OS"),
    ("しーぴーゆー", "CPU"),
    ("じーぴーゆー", "GPU"),
    ("えすえすでぃー", "SSD"),
    ("えいちでぃーでぃー", "HDD"),
    ("らむ", "RAM"),
    ("ろむ", "ROM"),
    ("えいちでぃーえむあい", "HDMI"),
    ("ゆーえすびーしー", "USB-C"),
    ("たいぷしー", "Type-C"),
    ("きゅーあーるこーど", "QRコード"),
    ("あーるえすえす", "RSS"),
    ("えすいーおー", "SEO"),
    ("しーあーるえむ", "CRM"),
    ("けーぴーあい", "KPI"),
    ("おーけーあーる", "OKR"),
    ("ぴーでぃーしーえー", "PDCA"),
    ("おおじぇーてぃー", "OJT"),
    ("えふてぃーぴー", "FTP"),
    ("えいちてぃーてぃーぴー", "HTTP"),
    ("えいちてぃーてぃーぴーえす", "HTTPS"),
    ("えいちてぃーえむえる", "HTML"),
    ("しーえすえす", "CSS"),
    ("じぇいそん", "JSON"),
    ("えっくすえむえる", "XML"),
    ("やむる", "YAML"),
    ("しーえすぶい", "CSV"),
    ("てぃーえすぶい", "TSV"),
    ("じっぷ", "ZIP"),
    ("じーじっぷ", "GZIP"),
    ("ぴーえぬじー", "PNG"),
    ("じぇいぺぐ", "JPEG"),
    ("ぎふ", "GIF"),
    ("えすぶいじー", "SVG"),
    ("うぇぶぴー", "WebP"),
    ("えむぴーすりー", "MP3"),
    ("えむぴーふぉー", "MP4"),
    ("わぶ", "WAV"),
    ("えむけーぶい", "MKV"),
    ("もぶ", "MOV"),
    ("ぴーしー", "PC"),
    ("てぃーびー", "TV"),
    ("でぃーぶいでぃー", "DVD"),
    ("ぶるーれい", "Blu-ray"),
    ("しーでぃー", "CD"),
    ("えふえむ", "FM"),
    ("えーえむ", "AM"),
    ("えぬえふしー", "NFC"),
    ("あいおーてぃー", "IoT"),
    ("ぶいあーる", "VR"),
    ("えーあーる", "AR"),
    ("えむあーる", "MR"),
    ("えっくすあーる", "XR"),
]


def build_daily_abbreviations(limit: int = 3000) -> List[DictEntry]:
    """日常英字略語シードから辞書エントリを生成する."""
    dedup: Dict[Tuple[str, str, str], DictEntry] = {}
    for raw_reading, word in SEED_ABBREVIATIONS:
        reading = normalize_reading(raw_reading)
        if word and is_valid_reading(reading):
            entry = (reading, word, "名詞")
            dedup[entry] = entry
    entries = list(dedup.values())
    return entries[:limit] if limit > 0 else entries


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--limit", type=int, default=3000)
    p.add_argument("--out", required=True, help="出力先 TSV ファイルパス")
    args = p.parse_args()

    entries = build_daily_abbreviations(limit=args.limit)
    count = write_tsv(entries, Path(args.out))
    print(f"Wrote {count} entries to {args.out} (daily_abbreviations)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
