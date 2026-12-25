# ime-dict-builder

汎用日本語 IME（[TANUKI](https://github.com/rapidtanu2/tanuki-ime)、Mozc、Google 日本語入力等）向けのアドオン辞書データを、オープンデータや公開アーカイブから自動収集・整形して配信するためのビルダーです。

## 設計方針（3層分離）

1. **収集ツール（本リポジトリのコード）**: MIT License
2. **辞書データ（GitHub Releases で配信する TSV / GZ）**: 各データソースのライセンス（CC0 / CC BY 4.0 / 著作権主張なし等）に準拠し、ソース別ファイル・`NOTICE.md` 付きで配布します。
3. **IM アプリ本体**: 任意の HTTPS URL から定期取得して端末内に取り込む汎用設計（例: `rapidtanu2/tanuki-ime`）。

## 出力フォーマット

Google 日本語入力 / Mozc / TANUKI 互換の UTF-8 TSV 形式：

```tsv
読み	単語	品詞
```

## 収録スクリプト（`src/`）

| スクリプト | データソース | ライセンス | 用途 |
| :--- | :--- | :--- | :--- |
| `src/build_wikidata.py` | Wikidata SPARQL | CC0 1.0 | アニメ作品・IT用語・アーティスト等の読み付き語彙 |
| `src/build_english_reading_it.py` | Wikidata SPARQL + 日本語版 Wikipedia + シード用語 | CC0 1.0 / CC BY-SA 4.0 / MIT | IT・AI・開発用語のカタカナ読み → 英字変換辞書 |
| `src/build_postal.py` | 日本郵便 公式 CSV (`utf_ken_all.zip`) | 著作権主張なし | 7桁郵便番号 → 住所変換辞書 |
| `src/commoncrawl_titles_poc.py` | Common Crawl（実験用） | — | 直接スクレイピングなしの `<title>` 抽出検証 |

## ローカル実行例

```bash
python3 src/build_wikidata.py --category anime --limit 50 --out dist/wikidata_anime.tsv
python3 src/build_postal.py --out dist/postal_jp.tsv
python3 -m unittest discover -s tests -v
```
