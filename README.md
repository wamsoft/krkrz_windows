# krkrz_windows — 吉里吉里Z Windows 版

日本語 | [English](README_en.md)

吉里吉里Z (krkrz) 本体とタイトルのデータをまとめて、Windows 向けの配布物を作るための外枠リポジトリです。

- エンジン本体とプラグインのソースは [krkrz_dev](https://github.com/wamsoft/krkrz_dev) を `KRKRZ_BASE`
  経由で参照します。このリポジトリには Windows 固有のビルドとパッケージングだけを置きます
  ([krkrz_linux](https://github.com/wamsoft/krkrz_linux) / [krkrz_android](https://github.com/wamsoft/krkrz_android) /
  krkrz_web / krkrz_ios と同じ構成です)
- タイトルごとの設定 (`windows-config.json`) と資材は別のフォルダ (プロジェクトフォルダ) に置けます。
  このリポジトリだけでも、同梱のサンプル (krkrz_dev のコアデモ) としてビルドできます
- `cmake` (プラグイン構成) と `assetPack` (資材の取り込み) は他の外枠と共通の書式です
- 配布用の exe は krkrz_dev の標準ツールの **リリーサ (`krkrrelease`)** で作ります
  (アイコン・版情報・埋め込みオプション・セキュリティ設定・xp3・署名)
- 既定は **SDL 版** です (Linux / macOS / 機種と挙動がそろいます)。従来のタイトルを続けて使う場合は
  WINVER 版も選べます
- 出力は「そのまま動くフォルダ」と、それを固めた zip、任意で Inno Setup のインストーラです。
  Steam のデポ、itch.io、DLsite などはこのフォルダをそのまま使えます
- 吉里吉里の署名 (`.sig`) を付けたタイトルは、ファイル破損チェックツールも一緒に配れます。
  Authenticode 署名 (Windows の «発行元» 表示) も手順に入っています

Microsoft Store / Xbox 向けのパッケージ (msixvc) は krkrz_gdk の担当です。

> **状態**: フォルダ / zip / インストーラ、ファイル破損チェックツールの同梱、Authenticode 署名まで。
> フォルダ / zip は SDL 版と WINVER 版、インストーラ・破損チェックツール・署名は WINVER 版で確認しています
> (どれも変種に依らない処理です)。対象は x64 だけです (arm64 は実機で確かめられるまで保留)。
> 設計は krkrz_dev の `TODO-windows-package.md` にあります。

## 必要なもの

| 要件 | 備考 |
|---|---|
| Visual Studio 2022 (v17.14) | C++ によるデスクトップ開発。同梱の CMake / Ninja を使います (krkrz_dev と同じ基準) |
| vcpkg | 環境変数 `VCPKG_ROOT` |
| `KRKRZ_BASE` | krkrz_dev を置いた親フォルダ (krkrz_android と同じ規約)。サブモジュールまで初期化済みのこと |
| Python 3 | 標準ライブラリだけで動きます |
| GNU Make | Makefile を使う場合。`python tools/krkrz_windows.py <コマンド>` を直接呼んでも同じです |
| Inno Setup 6.3 以降 (7 で確認) | インストーラを作る場合だけ。`ISCC.exe` を PATH・環境変数 `ISCC`・既定のインストール先から探します。無ければインストーラを飛ばして警告します |
| Windows SDK の `signtool.exe` | Authenticode 署名をする場合だけ (Visual Studio と一緒に入ります) |

> **パスの長さ**: ビルドで取得するライブラリのテスト用ファイルに長い名前があり、`PROJECT_DIR`
> (出力は `${PROJECT_DIR}/build/windows/` の下) が深い場所だと Windows のパス長の上限に当たって
> configure が失敗します。プロジェクトフォルダは `D:\work\mygame` のような浅い場所に置いてください。

## セットアップ

1. krkrz_dev とこのリポジトリを同じフォルダに clone します
   ```
   <KRKRZ_BASE>/
   ├── krkrz_dev/        ← git clone --recursive https://github.com/wamsoft/krkrz_dev.git
   └── krkrz_windows/    ← このリポジトリ
   ```
2. 環境変数 `KRKRZ_BASE` にその親フォルダを、`VCPKG_ROOT` に vcpkg の場所を設定します

## ビルドと実行

**Visual Studio 2022 の開発者用シェル** (x64 Native Tools Command Prompt / x64 の Developer PowerShell など)
から実行します。

```bat
set KRKRZ_BASE=D:\work           & rem D:\work\krkrz_dev がある場所

rem サンプル (krkrz_dev のコアデモ) をパッケージ化
python tools\krkrz_windows.py all
rem → build\windows\package\krkrz-sample\                     そのまま動くフォルダ
rem   build\windows\dist\krkrz-sample-1.0.0-windows-x64.zip

build\windows\package\krkrz-sample\krkrz-sample.exe          & rem data\ を自動検出して起動

set PROJECT_DIR=D:\path\to\mygame
python tools\krkrz_windows.py all                             & rem 自分のプロジェクトフォルダ
```

| やること | コマンド |
|---|---|
| ビルド + 組み立て + 署名 + zip / インストーラ | `all` |
| 個別の手順 (configure/build/install、パッケージフォルダの組み立て、署名、zip / インストーラ) | `build` / `stage` / `sign` / `package` |
| 片付け | `clean` |

`build` では本体・プラグインのほかに、標準ツール (リリーサ・署名ツール・破損チェックツール) もビルドされます。
`sign` は Authenticode の証明書が指定されていなければ何もしません ([署名](#署名))。

## プロジェクトフォルダ (PROJECT_DIR)

krkrz_linux と同じく、このリポジトリは共通のビルドシステムで、ビルドするタイトルの設定と資材は
別のフォルダに置けます。

| 変数 | 意味 |
|---|---|
| `BUILD_SYSTEM_DIR` | このリポジトリ (固定) |
| `PROJECT_DIR` | プロジェクトフォルダ。`${PROJECT_DIR}/windows-config.json` を読み、`${PROJECT_DIR}/build/windows/` に出力します。未設定ならこのリポジトリ自身 (サンプル) |
| `KRKRZ_BASE` | krkrz_dev の親フォルダ |

`windows-config.json` の `${...}` と相対パスは `PROJECT_DIR` 基準です。

## windows-config.json

リポジトリ直下のファイルがサンプル兼ひな形です。

| キー | 意味 |
|---|---|
| `name` / `version` | 表示名 / 版 (zip の名前、exe の版情報の FileVersion / ProductVersion に入ります) |
| `exeName` | 配る exe の名前 (拡張子なし) |
| `variant` | `sdl` (SDL 版、既定) / `win` (WINVER 版。従来のタイトルを続けて使う場合) |
| `arch` | `x64` だけ (x86 は扱いません。arm64 は未対応) |
| `cmake.buildType` | `Release` (既定) / `Debug` |
| `cmake.options` | 追加の CMake 変数 (`{"MASTER": "ON"}` など) |
| `cmake.pluginFolders` / `plugins` / `staticPlugins` | プラグインの検索フォルダ / ビルドするプラグイン (フォルダ名) / 静的リンクするもの (外枠共通の書式) |
| `release.icon` | exe のアイコン (.ico、複数サイズ可)。空なら本体のアイコンのまま |
| `release.versionInfo` | 版情報の文字列 (`FileDescription` / `ProductName` / `CompanyName` / `LegalCopyright`) |
| `release.options` | exe に埋め込む起動オプション (`.cf` と同じ書式) |
| `release.security` | セキュリティ設定 (`forcedataxp3` / `acceptfilenameargument` など。変える項目だけ書く) |
| `release.data` | `mode`: `none` (データは `assetPack` で置く) / `copy` (exe の隣に data.xp3) / `bind` (exe に結合)。`copy` / `bind` で `source` にフォルダを渡すと xp3 を作ります (`rpf` でプロファイル) |
| `release.signKey` | 吉里吉里の署名 (`.sig`) に使う秘密鍵。空なら署名しません |
| `runtime.angleDir` | ANGLE (`libEGL.dll` / `libGLESv2.dll` / `d3dcompiler_47.dll`) の置き場所。空なら環境変数 `KRKRZ_ANGLE_DIR`、それも無ければ krkrz_dev の `plugin64/`。見つからなければ警告して続けます |
| `saveData` | **セーブデータの場所** ([セーブデータの場所](#セーブデータの場所)) |
| `checkTool` | ファイル破損チェックツールの同梱 ([ファイル破損チェックツール](#ファイル破損チェックツール)) |
| `assetPack` | 資材の取り込み (外枠共通の書式。`mirror` / `flatten`、`include` / `exclude`、**先勝ち**) |
| `package.formats` | `dir` / `zip` / `installer` |
| `package.installer` | インストーラの設定 ([インストーラ](#インストーラ)) |

`cmake` / `assetPack` / パスの `${...}` 展開の書式は、公開サイトの
[外枠リポジトリの共通設定](https://wamsoft.github.io/krkrz_dev/topics/core/platform_config/) を参照してください。
`release` の各項目の意味はリリーサの説明 (krkrz_dev の `src/tools/krkrz_tools/docs/krkrrelease.md`) と同じです。

## パッケージの中身

```
krkrz-sample/
  krkrz-sample.exe          リリーサで作った exe (アイコン・版情報・埋め込みオプション入り)
  SDL3.dll                  (SDL 版)
  d3dcompiler_47.dll, libEGL.dll, libGLESv2.dll
  plugin64/*.dll            プラグイン
  license.txt, licenses/
  data/ または data.xp3     引数なしで起動すると自動検出される
  *.sig                     吉里吉里の署名 (release.signKey を指定したとき)
  <checkTool.exeName>.exe / .ini   ファイル破損チェックツール (checkTool を有効にしたとき)
```

- MSVC のランタイムと vcpkg のライブラリは静的リンクなので、VC++ 再頒布パッケージは要りません
- 先勝ちの順は「リリーサの出力 (exe / data.xp3 / .sig) → 破損チェックツール → エンジン一式 → ANGLE → `assetPack`」です
- `stage` はファイルをハードリンクで置きます (同じドライブのとき)。`sign` は書き換える前にリンクを切るので、
  ビルド成果物 (`install/`) や ANGLE の元のファイルは書き換えません

## セーブデータの場所

本体の Windows の既定は exe の隣の `savedata` ですが、書き込めない場所 (Program Files など) に置くと
保存できません。この外枠では `saveData` から `-datapath` を作って exe に埋め込みます。

| `saveData.location` | 保存場所 |
|---|---|
| `documents` (既定) | マイドキュメント\\`<folder>` |
| `appdata` | AppData\\Roaming\\`<folder>` (Steam Cloud の Windows のルート `WinAppDataRoaming`) |
| `exe` | exe の隣の `savedata` (本体の既定。従来のタイトルとの互換用) |

`saveData.folder` の既定は `name` です。`会社名\\タイトル名` のような 2 段にもできます。
同じタイトルの配布形式 (zip / インストーラ) で場所を変えないでください。

## ファイル破損チェックツール

`release.signKey` (krkrsign で作った秘密鍵) で `.sig` を付けたタイトルは、標準ツールの破損チェックツール
(`krkrcheck`) を一緒に配れます。利用者が «ファイルが壊れていないか» を自分で確かめられます。

| `checkTool` | 意味 |
|---|---|
| `enabled` | `true` で同梱する |
| `exeName` | 配る名前 (拡張子なし。例 `ファイル破損チェック`) |
| `publicKey` | 公開鍵 (`release.signKey` と対になるもの)。吉里吉里2 の «ファイル破損チェックツール.ini» もそのまま渡せます |
| `caption` / `notice` | 画面のタイトルと説明文 (省略可。`notice` の改行は JSON の `\n` で書けます) |

パッケージの直下に `<exeName>.exe` と、公開鍵と文言を書いた `<exeName>.ini` が入ります。ツールは自分のフォルダ以下を
検証します (破損チェックツール自身は検証の対象になりません)。

## インストーラ

`package.formats` に `installer` を入れると、Inno Setup でインストーラ
(`dist/<exeName>-<version>-windows-x64-setup.exe`) を作ります。

| `package.installer` | 意味 |
|---|---|
| `appId` | **タイトルごとに固定の GUID** (`{...}`)。変えると別のアプリとして扱われ、上書きで更新できません。空だと例を出して止まります |
| `publisher` / `url` | 発行元と Web サイト («アプリ» の一覧に出ます) |
| `installMode` | `user` (既定。利用者ごと、管理者権限なし、`%LOCALAPPDATA%\Programs\<name>`) / `admin` (全ユーザ、Program Files) / `ask` (インストール時に選ばせる) |
| `languages` | 画面の言語。`japanese` / `english` (既定は両方) |
| `desktopIcon` | デスクトップのショートカットを既定で作るか (利用者が外せます) |
| `licenseFile` | 使用許諾の画面に出すテキスト (省略可) |
| `dirName` / `icon` | インストール先のフォルダ名 (既定 `name`) / インストーラのアイコン (既定 `release.icon`) |

- スタートメニューのショートカットとアンインストーラが入ります。アンインストールでセーブデータは消えません
- 同じ `appId` の新しい版を入れると上書きで更新されます
- 破損チェックツールを同梱するときは、選べる部品 «ファイルの破損チェック» (既定で選択) になり、スタートメニューにも出ます
- `installMode: admin` と `saveData.location: exe` の組み合わせは保存できないので止めます

## 署名

署名は 2 種類あり、`sign` (`all` では `stage` の後) で次の順に行います。

1. **Authenticode** (Windows の «発行元» 表示・SmartScreen 用): パッケージの exe と DLL に `signtool` で署名します。
   配布元がもう署名しているもの (`d3dcompiler_47.dll` など) は飛ばします。インストーラにも `package` で署名します
2. **吉里吉里の `.sig` の作り直し**: Authenticode で exe が書き換わるので、リリーサが作った `.sig` を作り直します
   (`release.signKey` を使います)

証明書は設定ファイルに書かず、環境変数で渡します。どれも無ければ Authenticode は飛ばします。

| 環境変数 | 意味 |
|---|---|
| `KRKRZ_SIGN_CERT` | 証明書ストアの証明書の拇印 (SHA1) |
| `KRKRZ_SIGN_PFX` / `KRKRZ_SIGN_PFX_PASSWORD` | .pfx ファイルとそのパスワード (`KRKRZ_SIGN_CERT` が無いとき) |
| `KRKRZ_SIGN_TIMESTAMP_URL` | タイムスタンプのサーバ (RFC 3161)。無いと証明書の期限が切れたときに署名が無効になります |
| `SIGNTOOL` | `signtool.exe` の場所 (省略時は PATH と Windows SDK から探します) |

## xp3 アーカイブ

`release.data` の `copy` / `bind` でフォルダを渡すと、リリーサが xp3 を作ります。別のツール
(暗号化を含むタイトル独自のものなど) で作った `*.xp3` は、`archive/` に置けばサンプルの
`assetPack` の `flatten` エントリでパッケージ直下に入ります (`data.xp3` は自動検出されます)。

## ドキュメント

| ドキュメント | 内容 |
|---|---|
| [Windows 版の配布パッケージ](https://wamsoft.github.io/krkrz_dev/topics/core/windows_package/) | 配布形式・セーブの場所・署名の考え方 (公開サイト) |
| [外枠リポジトリの共通設定](https://wamsoft.github.io/krkrz_dev/topics/core/platform_config/) | `cmake` / `assetPack` / `${...}` 展開の書式 |
| krkrz_dev の `TODO-windows-package.md` | この外枠の設計と段階 |
| krkrz_dev の `src/tools/krkrz_tools/docs/krkrcheck.md` / `krkrsign.md` | 破損チェックツール / 署名ツール |
| krkrz_dev の `src/tools/krkrz_tools/docs/krkrrelease.md` | リリーサ |

吉里吉里Z 本体のドキュメントは [公開サイト](https://wamsoft.github.io/krkrz_dev/) にあります。

## ライセンス

このリポジトリ (ビルドスクリプト・ツール・テンプレート) は [MIT License](LICENSE) です。

ビルド時に参照・取得する以下のものは、それぞれのライセンスに従います。このリポジトリのライセンスは及びません。

- 吉里吉里Z 本体とプラグイン・標準ツール (krkrz_dev 配下の各 submodule)
- SDL3 (zlib License)、ANGLE と、vcpkg で取得する依存ライブラリ

パッケージには吉里吉里Z のインストール時に書き出される `license.txt` と `licenses/` が入ります。そのほか配布物に必要なライセンスの表記は、使ったエンジン・プラグイン・ライブラリに合わせてタイトル側で同梱してください。
