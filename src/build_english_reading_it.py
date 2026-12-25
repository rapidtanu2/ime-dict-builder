#!/usr/bin/env python3
"""最新 IT・AI 用語およびカタカナ英語の「読み(ひらがな) → 英字表記」アドオン辞書を生成する."""
import argparse
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    DictEntry,
    clean_word_label,
    is_valid_reading,
    normalize_reading,
    write_tsv,
)

USER_AGENT = "ime-dict-builder/0.1 (https://github.com/rapidtanu2/ime-dict-builder)"
_ASCII_WORD_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._+/\-]*[A-Za-z0-9+]$|^[A-Za-z0-9]$")
_KATAKANA_ONLY_RE = re.compile(r"^[ァ-ヶー・　 ]+$")
_KATAKANA_REDIRECT_RE = re.compile(r"^[ァ-ヶー]{2,30}$")

# Wikidata に P1814 / カタカナラベルが未整備な最新 AI・クラウド・開発用語のシード辞書
CURATED_ENGLISH_IT_TERMS: List[Tuple[List[str], List[str]]] = [
    (["あんちぐらびてぃ", "あんてぃぐらびてぃ"], ["Antigravity", "antigravity"]),
    (["じぇみに"], ["Gemini"]),
    (["くろーど"], ["Claude"]),
    (["ちゃっとじーぴーてぃー"], ["ChatGPT"]),
    (["おーぷんえーあい"], ["OpenAI"]),
    (["あんそろぴっく"], ["Anthropic"]),
    (["かーそる", "かーさる"], ["Cursor"]),
    (["こぱいろっと"], ["Copilot"]),
    (["ぎっとはぶ"], ["GitHub"]),
    (["ぎっと"], ["Git"]),
    (["どっかー"], ["Docker"]),
    (["くばねてぃす", "くーばねてぃす"], ["Kubernetes"]),
    (["てらふぉーむ"], ["Terraform"]),
    (["たいぷすくりぷと"], ["TypeScript"]),
    (["じゃばすくりぷと"], ["JavaScript"]),
    (["ぱいそん"], ["Python"]),
    (["らすと"], ["Rust"]),
    (["ごとぅー", "ごーらんぐ"], ["Golang"]),
    (["りあくと"], ["React"]),
    (["ねくすとじぇいえす"], ["Next.js"]),
    (["ぶいえすこーど", "ゔぃえすこーど"], ["VSCode"]),
    (["ぷれいらいと"], ["Playwright"]),
    (["すーぱべーす"], ["Supabase"]),
    (["くらうどふれあ"], ["Cloudflare"]),
    (["ているすけーる"], ["Tailscale"]),
    (["でぃすこーど"], ["Discord"]),
    (["すぽてぃふぁい"], ["Spotify"]),
    (["ぼいすぼっくす"], ["VOICEVOX"]),
    (["ぶいあーるちゃっと"], ["VRChat"]),
    (["ぴくせる"], ["Pixel"]),
    (["あんどろいど"], ["Android"]),
    (["ぐーぐる"], ["Google"]),
    (["あっぷる"], ["Apple"]),
    (["まいくろそふと"], ["Microsoft"]),
    (["あまぞん"], ["Amazon"]),
    (["りなっくす"], ["Linux"]),
    (["うぶんつ"], ["Ubuntu"]),
    (["すいっふと", "すうぃふと"], ["Swift"]),
    (["ことりん"], ["Kotlin"]),
    (["ふらったー"], ["Flutter"]),
    (["ぐらどる"], ["Gradle"]),
    (["まーくだうん"], ["Markdown"]),
    (["じぇいそん"], ["JSON"]),
    (["やむる"], ["YAML"]),
    (["とむる"], ["TOML"]),
    (["まりあでぃーびー"], ["MariaDB"]),
    (["まいえすきゅーえる"], ["MySQL"]),
    (["ぽすとぐれすきゅーえる", "ぽすぐれ"], ["PostgreSQL"]),
    (["えすきゅーらいと"], ["SQLite"]),
    (["れでぃす"], ["Redis"]),
    (["もんごでぃーびー"], ["MongoDB"]),
    (["えすきゅーえる"], ["SQL"]),
    (["のーえすきゅーえる"], ["NoSQL"]),
    (["えんじんえっくす"], ["Nginx"]),
    (["あぱっち"], ["Apache"]),
    (["ぐらふきゅーえる"], ["GraphQL"]),
    (["ふぁすとえーぴーあい"], ["FastAPI"]),
    (["じゃんご"], ["Django"]),
    (["でーたべーす"], ["database"]),
    (["えーぴーあい"], ["API"]),
    (["どっかーこんぽーず"], ["Docker Compose"]),
    (["くーろん", "くろん"], ["cron"]),
    (["くーろんたぶ", "くろんたぶ"], ["crontab"]),
    (["しすてむでぃー"], ["systemd"]),
    (["でーもん"], ["daemon"]),
    (["かーる"], ["curl"]),
    (["ぐれっぷ"], ["grep"]),
    (["すーどぅー", "すど"], ["sudo"]),
    (["ばっしゅ"], ["bash"]),
    (["じーしぇる", "ぜっとしぇる"], ["zsh"]),
    (["てぃーまっくす"], ["tmux"]),
    (["あーるしんく"], ["rsync"]),
    (["うぇぶふっく"], ["webhook", "Webhook"]),
    (["おーおーす"], ["OAuth"]),
    (["じぇいだぶりゅーてぃー"], ["JWT"]),
]

WIKIDATA_TECH_CLASSES = (
    "wd:Q7397",     # ソフトウェア
    "wd:Q9143",     # プログラミング言語
    "wd:Q11660",    # 人工知能
    "wd:Q176165",   # 関係データベース管理システム (RDBMS)
    "wd:Q9135",     # オペレーティングシステム (OS)
    "wd:Q1330336",  # Web フレームワーク
)

WIKIPEDIA_IT_CATEGORIES = (
    "Category:UNIX",
    "Category:Linux",
    "Category:コンピュータネットワーク",
    "Category:インターネット",
    "Category:Web技術",
    "Category:プログラミング言語",
    "Category:ソフトウェア",
    "Category:データベース",
    "Category:クラウドコンピューティング",
    "Category:人工知能",
    "Category:情報セキュリティ",
)

_WIKI_EN_LEAD_KATA_RE = re.compile(
    r"^([A-Za-z0-9][A-Za-z0-9 ._+/\-]{1,35}?)\s*[（(]\s*([ァ-ヶー・]{2,30})(?:\s*[、,・/）)]|$)"
)
_WIKI_KATA_LEAD_EN_RE = re.compile(
    r"[（(]\s*(?:英語\s*[:：]\s*)?([A-Za-z][A-Za-z0-9 ._+/\-]{1,30})(?:\s*[、,・/）)]|$)"
)


def build_curated_entries() -> List[DictEntry]:
    """シード収録された最新 IT・AI 用語から辞書エントリを生成する."""
    entries: List[DictEntry] = []
    for readings, words in CURATED_ENGLISH_IT_TERMS:
        for raw_reading in readings:
            reading = normalize_reading(raw_reading)
            if not is_valid_reading(reading):
                continue
            for word in words:
                cleaned = clean_word_label(word)
                if cleaned:
                    entries.append((reading, cleaned, "名詞"))
    return entries


def parse_wikidata_bindings(bindings: Iterable[Dict[str, Dict[str, str]]]) -> List[DictEntry]:
    """Wikidata SPARQL の応答行から (ひらがな読み, 英字表記, 名詞) を抽出する."""
    entries: List[DictEntry] = []
    for row in bindings:
        raw_en = (row.get("enLabel") or {}).get("value", "")
        raw_yomi = (row.get("yomi") or {}).get("value", "")
        raw_ja = (row.get("jaLabel") or {}).get("value", "")

        word = clean_word_label(raw_en)
        if not word or word.startswith("Q") or not _ASCII_WORD_RE.match(word):
            continue
        if not any(ch.isalpha() for ch in word):
            continue

        candidate_readings: List[str] = []
        if raw_yomi:
            candidate_readings.append(raw_yomi)
        if raw_ja and _KATAKANA_ONLY_RE.match(raw_ja.strip()):
            candidate_readings.append(raw_ja)

        for raw_r in candidate_readings:
            reading = normalize_reading(raw_r)
            if is_valid_reading(reading) and len(reading) >= 2:
                entries.append((reading, word, "名詞"))
    return entries


def fetch_wikidata_english_it(limit: int = 1000) -> List[DictEntry]:
    """Wikidata SPARQL (CC0) から英語ラベルとカタカナ/P1814読みのペアを収集する."""
    entries: List[DictEntry] = []
    per_class = max(1, limit // len(WIKIDATA_TECH_CLASSES))
    for cls in WIKIDATA_TECH_CLASSES:
        sparql = f"""
        SELECT ?enLabel ?jaLabel WHERE {{
          ?item wdt:P31 {cls} .
          ?item rdfs:label ?enLabel .
          FILTER(LANG(?enLabel) = "en")
          ?item rdfs:label ?jaLabel .
          FILTER(LANG(?jaLabel) = "ja")
        }}
        LIMIT {per_class}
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
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            entries.extend(parse_wikidata_bindings(data.get("results", {}).get("bindings", [])))
        except Exception as exc:
            print(f"[warn] Wikidata fetch skipped for {cls}: {exc}", file=sys.stderr)
    return entries


def _is_valid_english_it_word(word: str) -> bool:
    return (
        bool(word)
        and len(word) >= 2
        and not word.startswith("Q")
        and bool(_ASCII_WORD_RE.match(word))
        and any(ch.isalpha() for ch in word)
    )


def parse_wikipedia_pages(pages: Iterable[Dict[str, object]]) -> List[DictEntry]:
    """日本語版 Wikipedia の記事冒頭・リダイレクトから (読み, 英字IT語, 名詞) を抽出する."""
    entries: List[DictEntry] = []
    for page in pages:
        raw_title = str(page.get("title") or "")
        title_clean = clean_word_label(raw_title)
        extract = str(page.get("extract") or "").strip()
        head = extract.splitlines()[0][:200] if extract else ""
        redirects = page.get("redirects") or []

        if _is_valid_english_it_word(title_clean):
            word = title_clean
            lead_m = _WIKI_EN_LEAD_KATA_RE.match(head)
            if lead_m:
                lead_word = clean_word_label(lead_m.group(1))
                if _is_valid_english_it_word(lead_word) and lead_word.lower() == title_clean.lower():
                    word = lead_word
                reading = normalize_reading(lead_m.group(2))
                if is_valid_reading(reading) and len(reading) >= 2:
                    entries.append((reading, word, "名詞"))

            if isinstance(redirects, list):
                for rd in redirects:
                    if not isinstance(rd, dict):
                        continue
                    rd_clean = clean_word_label(str(rd.get("title") or ""))
                    if rd_clean and _KATAKANA_REDIRECT_RE.match(rd_clean):
                        reading = normalize_reading(rd_clean)
                        if is_valid_reading(reading) and len(reading) >= 2:
                            entries.append((reading, word, "名詞"))
        elif title_clean and _KATAKANA_ONLY_RE.match(title_clean):
            reading = normalize_reading(title_clean)
            if is_valid_reading(reading) and len(reading) >= 2:
                en_m = _WIKI_KATA_LEAD_EN_RE.search(head)
                if en_m:
                    en_word = clean_word_label(en_m.group(1))
                    if _is_valid_english_it_word(en_word):
                        entries.append((reading, en_word, "名詞"))
    return entries


def fetch_wikipedia_english_it(limit: int = 1000) -> List[DictEntry]:
    """日本語版 Wikipedia の IT 系カテゴリから英字 IT 用語とカタカナ読みを収集する."""
    titles: List[str] = []
    seen_titles = set()
    per_cat = max(50, limit // len(WIKIPEDIA_IT_CATEGORIES))

    for cat in WIKIPEDIA_IT_CATEGORIES:
        if len(titles) >= limit:
            break
        url = "https://ja.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
            {
                "action": "query",
                "format": "json",
                "list": "categorymembers",
                "cmtitle": cat,
                "cmnamespace": 0,
                "cmtype": "page",
                "cmlimit": min(500, per_cat),
            }
        )
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            for item in data.get("query", {}).get("categorymembers", []):
                t = item.get("title", "")
                if not t or t in seen_titles:
                    continue
                clean_t = clean_word_label(t)
                if _is_valid_english_it_word(clean_t) or (
                    clean_t and _KATAKANA_ONLY_RE.match(clean_t)
                ):
                    seen_titles.add(t)
                    titles.append(t)
                    if len(titles) >= limit:
                        break
        except Exception as exc:
            print(f"[warn] Wikipedia category fetch skipped for {cat}: {exc}", file=sys.stderr)

    entries: List[DictEntry] = []
    for i in range(0, len(titles), 50):
        batch = titles[i : i + 50]
        url = "https://ja.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
            {
                "action": "query",
                "format": "json",
                "titles": "|".join(batch),
                "prop": "extracts|redirects",
                "exintro": 1,
                "explaintext": 1,
                "rdlimit": 50,
            }
        )
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            pages = data.get("query", {}).get("pages", {}).values()
            entries.extend(parse_wikipedia_pages(pages))
        except Exception as exc:
            print(f"[warn] Wikipedia pages fetch skipped: {exc}", file=sys.stderr)
    return entries


def build_dictionary(
    out_path: Path,
    limit: int = 3000,
    no_network: bool = False,
) -> int:
    """キュレーション用語・Wikidata・Wikipedia IT用語を統合して TSV を生成する."""
    entries = build_curated_entries()
    if not no_network:
        try:
            entries.extend(fetch_wikidata_english_it(limit=limit))
        except Exception as exc:
            print(f"[warn] Wikidata fetch skipped: {exc}", file=sys.stderr)
        try:
            entries.extend(fetch_wikipedia_english_it(limit=min(limit, 1500)))
        except Exception as exc:
            print(f"[warn] Wikipedia fetch skipped: {exc}", file=sys.stderr)
    return write_tsv(entries, out_path)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--limit", type=int, default=3000, help="Wikidata 取得上限件数")
    p.add_argument("--no-network", action="store_true", help="ネットワーク取得をスキップする")
    p.add_argument("--out", required=True, help="出力先 TSV ファイルパス")
    args = p.parse_args()

    count = build_dictionary(Path(args.out), limit=args.limit, no_network=args.no_network)
    print(f"Wrote {count} entries to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
