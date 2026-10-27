# CLAUDE.md

吉里吉里Z (krkrz) の Windows 版アプリを作る外枠リポジトリ。エンジンのソースは持たず、
`KRKRZ_BASE`/krkrz_dev を参照してビルドし、タイトルのデータと一緒にパッケージにまとめる。
使い方と設定項目は README.md が SSOT。設計と段階は krkrz_dev の `TODO-windows-package.md`。

## 構成

- `tools/krkrz_windows.py` — 全工程 (gen / build / stage / package / clean)。標準ライブラリのみ
- `tools/stage.py` — krkrz_linux の stage.py と同一 (steamdev の stage.py の移植)。krkrz_android /
  krkrz_web / krkrz_linux の `assetPack.sources` と同じ書式・意味。書式を変えるときは揃える
- `CMakeLists.txt` — krkrz_dev のトップ CMakeLists.txt と同じ手順 (vcpkg マニフェスト統合 →
  MsvcEnglishOutput → project() → CommonExternals → 標準ツール → src/core)。プラグイン構成だけ
  生成ファイル `myapp.cmake` から取る。umbrella 側の手順が変わったら追従する
- `windows-config.json` — サンプル (krkrz_dev のコアデモ)

## ビルドと exe

- build は Visual Studio 2022 の開発者用シェルから (vcvars の対象アーキテクチャ = `arch`)。
  msys2 の bash から cl を走らせると D8050 で失敗することがあるので、cmd / PowerShell から呼ぶ
- 配布用の exe は自前で作らず、標準ツールのリリーサ (`install/tools/krkrrelease.exe`) に
  `generated/release.json` を渡して作る。`saveData` は `datapath` の埋め込みオプションになる

## 規約

- 共有・公開リポジトリなので、タイトル・取引先を特定できる情報を
  コード・コメント・ドキュメント・コミットメッセージに書かない (krkrz_dev と同じ)
- コメント・ドキュメント・コミットメッセージは日本語
