# CLAUDE.md

吉里吉里Z (krkrz) の Windows 版アプリを作る外枠リポジトリ。エンジンのソースは持たず、
`KRKRZ_BASE`/krkrz_dev を参照してビルドし、タイトルのデータと一緒にパッケージにまとめる。
使い方と設定項目は README.md が SSOT。設計と段階は krkrz_dev の `TODO-windows-package.md`。

## 構成

- `tools/krkrz_windows.py` — 全工程 (gen / build / stage / sign / package / clean)。標準ライブラリのみ。
  対象は x64 だけ (x86 は扱わない。arm64 は実機確認まで保留)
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
- 破損チェックツールは `install/tools/krkrcheck.exe` を `checkTool.exeName` に改名し、同じ名前の .ini
  (`[message]` caption / notice + 公開鍵の PEM、UTF-8) を `generated/checktool/` に作って stage で写す
- インストーラは `generated/installer/setup.iss` (BOM 付き UTF-8) を生成して ISCC で作る。Inno Setup 6.3 以降
  (`x64compatible` を使う)。7 で確認
- 署名の順序は Authenticode (exe / DLL、信頼された署名が既にあるものは飛ばす) → 吉里吉里の `.sig` の作り直し
  (`.sig` のある exe / DLL だけ)。今のリリーサは exe の署名も埋め込まずに隣の `.sig` に出すので、
  Authenticode と両立する。証明書は環境変数 (`KRKRZ_SIGN_*`) だけで受け取り、パスワードはログに出さない
- stage はハードリンクで置く (stage.py)。パッケージ内のファイルを書き換える処理は、先に `_unshare` で
  リンクを切ること (install / リリーサの出力 / ANGLE の元を書き換えないため)
- `PROJECT_DIR` が深いと FetchContent (HarfBuzz のテスト用ファイル) がパス長の上限で configure に失敗する

## 規約

- 共有・公開リポジトリなので、タイトル・取引先を特定できる情報を
  コード・コメント・ドキュメント・コミットメッセージに書かない (krkrz_dev と同じ)
- コメント・ドキュメント・コミットメッセージは日本語
