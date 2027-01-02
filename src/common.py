"""アドオン辞書生成用の共通正規化・HTTP/SPARQL取得・TSV出力ユーティリティ."""
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Set, Tuple

DictEntry = Tuple[str, str, str]  # (reading, word, pos)

USER_AGENT = "ime-dict-builder/0.1 (https://github.com/rapidtanu2/ime-dict-builder)"

_PAREN_SUFFIX_RE = re.compile(r"\s*\([^()]+\)\s*$")
_WHITESPACE_RE = re.compile(r"\s+")
_VALID_READING_RE = re.compile(r"^[ぁ-ゖー0-9a-zA-Z]+$")
_PURE_HIRAGANA_RE = re.compile(r"^[ぁ-ゖー]+$")
_WIKIDATA_QID_RE = re.compile(r"^Q\d+$")


def katakana_to_hiragana(text: str) -> str:
    """カタカナをひらがなへ変換する（長音記号等は維持）."""
    out = []
    for ch in text:
        code = ord(ch)
        if 0x30A1 <= code <= 0x30F6:
            out.append(chr(code - 0x60))
        else:
            out.append(ch)
    return "".join(out)


def normalize_reading(raw: str) -> str:
    """読み文字列を正規化し、不要な空白・記号を除去する."""
    text = katakana_to_hiragana(raw.strip())
    text = text.replace("・", "").replace("　", "").replace(" ", "")
    return text


def clean_word_label(raw: str) -> str:
    """Wikipedia/Wikidata 等の曖昧さ回避括弧 `(漫画)` 等を除去して表記を整える."""
    text = _WHITESPACE_RE.sub(" ", raw.strip())
    return _PAREN_SUFFIX_RE.sub("", text).strip()


def is_valid_reading(reading: str) -> bool:
    """IME ユーザー辞書/システム辞書として妥当な読みかを判定する."""
    return bool(reading) and bool(_VALID_READING_RE.match(reading))


def is_pure_hiragana(reading: str) -> bool:
    """英数字を含まない純粋なひらがな・長音記号のみで構成されているかを判定する."""
    return bool(reading) and bool(_PURE_HIRAGANA_RE.match(reading))


def is_wikidata_qid(text: str) -> bool:
    """Wikidata の未翻訳 QID ラベル（例: Q12345）かどうかを判定する（Qt / QR 等は False）."""
    return bool(_WIKIDATA_QID_RE.match(text.strip()))


def fetch_wikidata_sparql(sparql: str, *, timeout: int = 60) -> List[Dict[str, Dict[str, str]]]:
    """Wikidata SPARQL エンドポイントへ問い合わせて bindings リストを返す."""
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
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("results", {}).get("bindings", [])


def parse_wikidata_yomi_bindings(
    bindings: Iterable[Dict[str, Dict[str, str]]],
    *,
    word_transform: Optional[Callable[[str], str]] = None,
) -> List[DictEntry]:
    """itemLabel と yomi (P1814) を含む Wikidata SPARQL 結果から辞書エントリを抽出する."""
    entries: List[DictEntry] = []
    for row in bindings:
        raw_label = row.get("itemLabel", {}).get("value", "")
        raw_yomi = row.get("yomi", {}).get("value", "")
        if not raw_label or is_wikidata_qid(raw_label):
            continue
        word = clean_word_label(raw_label)
        if word_transform is not None:
            word = word_transform(word)
        reading = normalize_reading(raw_yomi)
        if not word or not is_valid_reading(reading):
            continue
        entries.append((reading, word, "名詞"))
    return entries


def write_tsv(entries: Iterable[DictEntry], out_path: Path) -> int:
    """重複排除・ソートしたエントリを TSV ファイルへ書き出す."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    seen: Set[Tuple[str, str]] = set()
    unique: List[DictEntry] = []

    for reading, word, pos in entries:
        r = reading.strip()
        w = word.strip()
        p = pos.strip() or "名詞"
        if not r or not w:
            continue
        if (r, w) in seen:
            continue
        seen.add((r, w))
        unique.append((r, w, p))

    unique.sort(key=lambda item: (item[0], item[1]))
    with out_path.open("w", encoding="utf-8", newline="\n") as f:
        for r, w, p in unique:
            f.write(f"{r}\t{w}\t{p}\n")
    return len(unique)
