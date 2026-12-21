"""Unicode CLDR 日本語絵文字アノテーションと定番顔文字から拡張辞書を生成する."""
from __future__ import annotations

import argparse
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import DictEntry, is_valid_reading, normalize_reading, write_tsv

CLDR_JA_ANNOTATIONS_URL = (
    "https://raw.githubusercontent.com/unicode-org/cldr/main/common/annotations/ja.xml"
)

# 漢字を含む CLDR キーワード向けの補助読みマップ（標準ライブラリのみで完結させるため）
KANJI_KEYWORD_READINGS: Dict[str, Sequence[str]] = {
    "笑顔": ("えがお", "にこ", "わらい"),
    "笑い": ("わらい", "わら", "くす", "うふふ"),
    "爆笑": ("ばくしょう", "わらい"),
    "涙": ("なみだ", "なき", "ぴえん"),
    "泣き": ("なき", "なく", "えん"),
    "悲しい": ("かなしい", "しょぼん"),
    "怒り": ("いかり", "おこ"),
    "怒る": ("おこる", "おこ"),
    "驚き": ("おどろき", "びっくり"),
    "照れ": ("てれ", "てれる"),
    "拍手": ("はくしゅ", "ぱちぱち"),
    "祈り": ("いのり", "おねがい"),
    "お願い": ("おねがい", "たのむ"),
    "感謝": ("かんしゃ", "ありがとう"),
    "挨拶": ("あいさつ", "こんにちは"),
    "眠い": ("ねむい", "ねむ"),
    "睡眠": ("すいみん", "ねる", "おやすみ"),
    "ハート": ("はーと", "あい", "すき"),
    "星": ("ほし", "きらきら"),
    "輝き": ("かがやき", "きらきら"),
    "炎": ("ほのお", "もえる"),
    "火": ("ひ", "ほのお"),
    "水": ("みず", "あせ"),
    "汗": ("あせ", "ひやあせ"),
    "猫": ("ねこ", "にゃん"),
    "犬": ("いぬ", "わん"),
    "鳥": ("とり", "ぴよ"),
    "兎": ("うさぎ"),
    "熊": ("くま"),
    "狸": ("たぬき"),
    "桜": ("さくら", "はる"),
    "花": ("はな"),
    "太陽": ("たいよう", "はれ"),
    "雨": ("あめ"),
    "雪": ("ゆき"),
    "虹": ("にじ"),
    "祝": ("いわい", "おめでとう"),
    "乾杯": ("かんぱい", "おつ"),
    "ご飯": ("ごはん", "めし"),
    "コーヒー": ("こーひー", "きゅうけい"),
    "温泉": ("おんせん", "ゆ"),
    "音楽": ("おんがく", "おんぷ"),
    "音符": ("おんぷ", "うた"),
    "電話": ("でんわ"),
    "手紙": ("てがみ", "めーる"),
    "時計": ("とけい", "じかん"),
    "車": ("くるま", "どらいぶ"),
    "電車": ("でんしゃ", "てつどう"),
    "飛行機": ("ひこうき", "りょこう"),
}

# ニュアンス読み・トレンド表現を網羅した定番顔文字セット
CURATED_KAOMOJI: Sequence[Tuple[Sequence[str], Sequence[str]]] = [
    (("くす", "くすっ", "くすくす", "うふふ", "ふふ", "ふふっ"), ("( ´艸｀)", "( *´艸｀)", "(●´艸｀)", "(￣▽￣)ﾆﾔﾘ")),
    (("わらい", "わら", "あはは", "えがお", "にこ", "にっこり"), ("(≧▽≦)", "(*^▽^*)", "(^o^)", "(^^)", "(*^^*)", "( ´ ▽ ` )")),
    (("やった", "わーい", "うれし", "うれしい", "よろこび", "ばんざい"), ("＼(^o^)／", "ヽ(=´▽`=)ﾉ", "ヾ(*´∀｀*)ﾉ", "(*ﾟ▽ﾟ*)")),
    (("おつ", "おつかれ", "おつかれさま"), ("( ´ ▽ ` )ﾉ", "(*･ω･)ﾉ", "(*´∀｀)_旦~~", "(｡･ω･)ゞ")),
    (("ありがとう", "あり", "かんしゃ", "あざす"), ("m(_ _)m", "(*- -)(*_ _)ﾍﾟｺﾘ", "(人´∀`)", "(❁´◡`❁)")),
    (("ごめん", "すみません", "もうしわけ", "ぺこり"), ("m(_ _)m", "(>_<)", "(；´Д｀)", "(｡>﹏<｡)")),
    (("よろ", "よろしく", "おねがい"), ("(・∀・)ﾉｼ", "(*´∀｀*)ﾉ", "m(_ _)m", "(人∀・)")),
    (("おはよう", "おは", "おきた"), ("(｡･ω･)ﾉﾞ", "(*^o^*)ｵﾊﾖ", "(´ぅω･`)", "ヾ(＠⌒ー⌒＠)ノ")),
    (("おやすみ", "ねむ", "ねむい", "ねる"), ("(つ∀-)ｵﾔｽﾐ", "(¦3[▓▓]", "(-_-)zzz", "(´-ω-`)zzZ")),
    (("ぴえん", "なき", "なく", "えん", "かなしい"), ("( ;∀;)", "(T_T)", "(´；ω；｀)", "｡ﾟ(ﾟ´Д｀ﾟ)ﾟ｡", "(இдஇ; )")),
    (("しょぼん", "しょぼーん", "がっかり", "おちこみ"), ("(´・ω・｀)", "(´･_･`)", "orz", "(´；ω；`)")),
    (("おこ", "ぷん", "むか", "いかり"), ("(`o´)", "(#ﾟДﾟ)", "(*｀へ´*)", "٩(๑`^´๑)۶")),
    (("てれ", "てれる", "はずかし", "えへ"), ("(*ﾉωﾉ)", "(〃▽〃)", "(*/ω＼*)", "(*/□＼*)")),
    (("びっくり", "おどろき", "えっ", "まじ"), ("(ﾟдﾟ)!", "Σ(･ω･ﾉ)ﾉ!", "∑(ﾟДﾟ)", "(；ﾟДﾟ)")),
    (("あせ", "ひやあせ", "やばい", "あわわ"), ("(^_^;)", "(；´∀｀)", "(；・∀・)", "ヽ(；▽；)ノ")),
    (("きらきら", "すごい", "ほし"), ("☆彡", "✧*｡٩(ˊᗜˋ*)و✧*｡", "(*´ω｀*)", "(*˘︶˘*).｡.:*♡")),
    (("もぐもぐ", "たべる", "おいしい"), ("(๑´ڡ`๑)", "(´～｀)", "ŧ‹\"ŧ‹\"(๑´ㅂ`๑)ŧ‹\"ŧ‹\"")),
    (("ばいばい", "さよなら", "またね"), ("( ´ ▽ ` )ﾉｼ", "(*･ω･)ﾉｼ", "ヾ(･ω･`*)")),
    (("たぬき", "たぬ", "ぽんぽこ"), ("ᐢ⓿ᴥ⓿ᐢ", "(・(ｪ)・)", "ʕ•ᴥ•ʔ")),
    (("ねこ", "にゃん", "にゃー"), ("(=^・^=)", "(=^･ω･^=)", "ฅ^•ﻌ•^ฅ")),
    (("はーと", "あい", "すき", "らぶ"), ("♡", "♥", "❤", "💕", "(*˘︶˘*).｡.:*♡", "(♡˙︶˙♡)", "(´,,•ω•,,)♡", "♡(ŐωŐ人)")),
    (("ぐっど", "いいね", "おっけー", "おけ"), ("( •̀∀•́ )b", "(≧∇≦)b", "(*•̀ᴗ•́*)و ̑̑", "(b´∀`)")),
]


def fetch_cldr_ja_xml(timeout: int = 30) -> bytes:
    """Unicode CLDR の日本語アノテーション XML を取得する."""
    req = urllib.request.Request(
        CLDR_JA_ANNOTATIONS_URL,
        headers={"User-Agent": "ime-dict-builder/1.0 (https://github.com/rapidtanu2/ime-dict-builder)"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def parse_cldr_annotations(xml_bytes: bytes) -> List[DictEntry]:
    """CLDR annotations XML をパースして `(読み, 絵文字, 記号)` のリストへ変換する."""
    root = ET.fromstring(xml_bytes)
    entries: List[DictEntry] = []

    for elem in root.findall(".//annotation"):
        cp = (elem.attrib.get("cp") or "").strip()
        if not cp:
            continue
        raw_text = elem.text or ""
        # type="tts" は読み上げ名（区切りなし）、通常は "|" 区切りキーワード
        parts = [raw_text] if elem.attrib.get("type") == "tts" else raw_text.split("|")

        for part in parts:
            kw = part.strip()
            if not kw:
                continue
            # 1) そのままひらがな化できる場合（ひらがな・カタカナ中心）
            norm = normalize_reading(kw)
            if is_valid_reading(norm) and len(norm) <= 16:
                entries.append((norm, cp, "記号"))
            # 2) 漢字キーワード向けの補助読みマップに該当する場合
            for kanji_key, readings in KANJI_KEYWORD_READINGS.items():
                if kanji_key in kw:
                    for r in readings:
                        r_norm = normalize_reading(r)
                        if is_valid_reading(r_norm):
                            entries.append((r_norm, cp, "記号"))

    return entries


def build_curated_kaomoji_entries() -> List[DictEntry]:
    """厳選顔文字＋連想読みのエントリを生成する."""
    entries: List[DictEntry] = []
    for readings, kaomojis in CURATED_KAOMOJI:
        for r in readings:
            r_norm = normalize_reading(r)
            if not is_valid_reading(r_norm):
                continue
            for k in kaomojis:
                entries.append((r_norm, k, "顔文字"))
    return entries


def build(out_path: Path, include_cldr: bool = True) -> int:
    """拡張顔文字・絵文字辞書を構築して TSV に書き出す."""
    entries: List[DictEntry] = []
    entries.extend(build_curated_kaomoji_entries())

    if include_cldr:
        try:
            xml_bytes = fetch_cldr_ja_xml()
            entries.extend(parse_cldr_annotations(xml_bytes))
        except (urllib.error.URLError, TimeoutError, ET.ParseError) as exc:
            print(f"warning: CLDR fetch failed ({exc}), using curated kaomoji only", file=sys.stderr)

    return write_tsv(entries, out_path)


def main() -> int:
    parser = argparse.ArgumentParser(description="拡張顔文字・絵文字辞書ビルダー")
    parser.add_argument("--out", type=Path, required=True, help="出力先 TSV パス")
    parser.add_argument("--no-cldr", action="store_true", help="CLDR 取得をスキップして内蔵顔文字のみ出力")
    args = parser.parse_args()

    count = build(args.out, include_cldr=not args.no_cldr)
    print(f"generated {count} kaomoji/emoji entries -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
