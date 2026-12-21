"""アドオン辞書生成用の共通正規化・TSV出力ユーティリティ."""
import re
from pathlib import Path
from typing import Iterable, List, Set, Tuple

DictEntry = Tuple[str, str, str]  # (reading, word, pos)

_PAREN_SUFFIX_RE = re.compile(r"\s*\([^()]+\)\s*$")
_WHITESPACE_RE = re.compile(r"\s+")
_VALID_READING_RE = re.compile(r"^[ぁ-ゖー0-9a-zA-Z]+$")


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
