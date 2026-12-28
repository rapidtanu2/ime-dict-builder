#!/usr/bin/env python3
"""日本の企業・ブランド・ショップ・サービス名の読み付き変換辞書を生成する."""
import argparse
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DictEntry, clean_word_label, is_valid_reading, normalize_reading, write_tsv  # noqa: E402

USER_AGENT = "ime-dict-builder/0.1 (https://github.com/rapidtanu2/ime-dict-builder)"

# 日常でよく使われる英字企業・ブランド・サービス名シード（MIT）
SEED_BRANDS_COMPANIES: List[Tuple[str, str]] = [
    ("じんず", "JINS"),
    ("ぞふ", "Zoff"),
    ("おんでーず", "OWNDAYS"),
    ("ゆにくろ", "UNIQLO"),
    ("じーゆー", "GU"),
    ("むじ", "MUJI"),
    ("ぎゃっぷ", "GAP"),
    ("ざら", "ZARA"),
    ("えいちあんどえむ", "H&M"),
    ("えーびーしーまーと", "ABC-MART"),
    ("ぞぞ", "ZOZO"),
    ("ぞぞたうん", "ZOZOTOWN"),
    ("けーでぃーでぃーあい", "KDDI"),
    ("えぬてぃーてぃー", "NTT"),
    ("えーゆー", "au"),
    ("どこも", "docomo"),
    ("そふとばんく", "SoftBank"),
    ("ゆーきゅー", "UQ"),
    ("えーえぬえー", "ANA"),
    ("じゃる", "JAL"),
    ("じぇーあーる", "JR"),
    ("えぬえいちけー", "NHK"),
    ("ゆーえすじぇー", "USJ"),
    ("てぃーでぃーあーる", "TDR"),
    ("ぺいぺい", "PayPay"),
    ("らいん", "LINE"),
    ("めるかり", "Mercari"),
    ("すーも", "SUUMO"),
    ("でぃーえむえむ", "DMM"),
    ("じーえむおー", "GMO"),
    ("えすびーあい", "SBI"),
    ("えねおす", "ENEOS"),
    ("とーとー", "TOTO"),
    ("りくしる", "LIXIL"),
    ("わいけーけー", "YKK"),
    ("そにー", "SONY"),
    ("えぬいーしー", "NEC"),
    ("だいそー", "DAISO"),
    ("にとり", "NITORI"),
    ("いけあ", "IKEA"),
    ("こすとこ", "COSTCO"),
    ("けいえふしー", "KFC"),
    ("ゆーしーしー", "UCC"),
    ("えーじーえふ", "AGF"),
    ("つたや", "TSUTAYA"),
    ("げお", "GEO"),
    ("ぶっくおふ", "BOOKOFF"),
    ("ろふと", "LOFT"),
    ("ぷらざ", "PLAZA"),
    ("びーむす", "BEAMS"),
    ("しっぷす", "SHIPS"),
    ("えどうぃん", "EDWIN"),
    ("あしっくす", "ASICS"),
    ("よねっくす", "YONEX"),
    ("やまは", "YAMAHA"),
    ("こるぐ", "KORG"),
    ("ろーらんど", "ROLAND"),
    ("かしお", "CASIO"),
    ("せいこー", "SEIKO"),
    ("してぃずん", "CITIZEN"),
    ("しゃーぷ", "SHARP"),
    ("きゃのん", "Canon"),
    ("にこん", "Nikon"),
    ("おりんぱす", "OLYMPUS"),
    ("ふじふいるむ", "FUJIFILM"),
    ("えぷそん", "EPSON"),
    ("りこー", "RICOH"),
    ("きょうせら", "KYOCERA"),
    ("でんそー", "DENSO"),
    ("あいしん", "AISIN"),
    ("すばる", "SUBARU"),
    ("まつだ", "MAZDA"),
    ("すずき", "SUZUKI"),
    ("いすず", "ISUZU"),
    ("だいはつ", "DAIHATSU"),
    ("れくさす", "LEXUS"),
    ("ほんだ", "HONDA"),
    ("とよた", "TOYOTA"),
    ("にっさん", "NISSAN"),
    ("すたーばっくす", "STARBUCKS"),
    ("すたば", "STARBUCKS"),
    ("ほっともっと", "Hotto Motto"),
    ("ここのつ", "CoCo壱番屋"),
    ("ここいち", "CoCo壱番屋"),
    ("どんきほーて", "ドン・キホーテ"),
    ("どんき", "ドンキ"),
    ("しまむら", "しまむら"),
    ("にしまつや", "西松屋"),
    ("かれん", "KAREN"),
    ("無印", "MUJI"),
]


def fetch_wikidata_jp_companies(limit: int = 2000) -> List[DictEntry]:
    """Wikidata SPARQL (CC0) から日本企業・ブランドの読み付き表記を取得する."""
    sparql = f"""
    SELECT ?itemLabel ?yomi WHERE {{
      ?item wdt:P17 wd:Q17 .
      ?item wdt:P31/wdt:P279* wd:Q4830453 .
      ?item wdt:P1814 ?yomi .
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "ja". }}
    }}
    LIMIT {limit}
    """
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode(
        {"query": sparql, "format": "json"}
    )
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/sparql-results+json",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    entries: List[DictEntry] = []
    for row in data.get("results", {}).get("bindings", []):
        raw_label = row.get("itemLabel", {}).get("value", "")
        raw_yomi = row.get("yomi", {}).get("value", "")
        if not raw_label or raw_label.startswith("Q"):
            continue

        word = clean_word_label(raw_label)
        reading = normalize_reading(raw_yomi)
        if not word or not is_valid_reading(reading):
            continue
        entries.append((reading, word, "名詞"))
    return entries


def build_brands_companies(limit: int = 3000, skip_remote: bool = False) -> List[DictEntry]:
    """シード語彙と Wikidata 日本企業・ブランド語彙を統合して返す."""
    entries: List[DictEntry] = []
    for raw_reading, word in SEED_BRANDS_COMPANIES:
        reading = normalize_reading(raw_reading)
        if word and is_valid_reading(reading):
            entries.append((reading, word, "名詞"))

    if not skip_remote:
        try:
            entries.extend(fetch_wikidata_jp_companies(limit=limit))
        except Exception as exc:
            print(f"Warning: Wikidata fetch skipped ({exc})", file=sys.stderr)

    dedup: Dict[Tuple[str, str, str], DictEntry] = {}
    for entry in entries:
        dedup[entry] = entry
    return list(dedup.values())[:limit] if limit > 0 else list(dedup.values())


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--limit", type=int, default=3000)
    p.add_argument("--skip-remote", action="store_true")
    p.add_argument("--out", required=True, help="出力先 TSV ファイルパス")
    args = p.parse_args()

    entries = build_brands_companies(limit=args.limit, skip_remote=args.skip_remote)
    count = write_tsv(entries, Path(args.out))
    print(f"Wrote {count} entries to {args.out} (brands_companies)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
