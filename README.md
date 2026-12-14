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
| `authenticode.keepPublishers` | Authenticode で署名し直さずに残す発行元 (署名した証明書の名前) の一覧。省略時は `["Microsoft Corporation", "Microsoft Windows"]` ([署名し直すファイル](#署名し直すファイル)) |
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
   Microsoft が署名したもの (`d3dcompiler_47.dll` など) は残し、ほかは配布者の署名にします
   ([署名し直すファイル](#署名し直すファイル))。インストーラにも `package` で署名します
2. **吉里吉里の `.sig` の作り直し**: Authenticode で exe が書き換わるので、リリーサが作った `.sig` を作り直します
   (`release.signKey` を使います)

証明書は設定ファイルに書かず、環境変数で渡します。どれも無ければ Authenticode は飛ばします。

### 署名し直すファイル

Authenticode の署名は上書きできるので、ほかの発行元が署名したファイルも配布者の署名に置き換えられます。
`sign` はパッケージの exe と DLL を次のように扱います。

| ファイル | 扱い |
|---|---|
| 署名が無い・壊れている | 署名する (リリーサが書き換えた exe は、元の署名が壊れているのでここに入ります) |
| `authenticode.keepPublishers` の発行元が署名したもの (既定は Microsoft) | 残す |
| 前回この `sign` で付けた署名 | 付け直さない (発行元を `build/windows/authenticode-publisher.txt` に記録しています) |
| それ以外の発行元が署名したもの (吉里吉里の配布元が署名した本体・プラグインなど) | 配布者の署名に置き換える |

Microsoft が配っている DLL は Microsoft の署名のままの方が信頼されるので残します。ほかの会社が署名した DLL を
そのまま残したいとき (ストアの SDK の DLL など) は、その発行元を足します。発行元はファイルのプロパティの
«デジタル署名» タブの署名者名、または `signtool verify /pa /v <ファイル>` の証明書チェーンの最後の
«Issued to» です。

```json
"authenticode": {
    "keepPublishers": ["Microsoft Corporation", "Microsoft Windows", "Valve Corp."]
}
```

署名し直したファイルはログに «署名し直します: <ファイル> (元の署名: <発行元>)» と出ます。

| 環境変数 | 意味 |
|---|---|
| `KRKRZ_SIGN_AZURE_METADATA` | Azure Artifact Signing の `metadata.json` ([Azure Artifact Signing で署名する](#azure-artifact-signing-で署名する))。これがあれば下の 2 つより優先します |
| `KRKRZ_SIGN_AZURE_DLIB` | `Azure.CodeSigning.Dlib.dll` の場所 (省略時はクライアントツールの既定の場所から探します) |
| `KRKRZ_SIGN_CERT` | 証明書ストアの証明書の拇印 (SHA1) |
| `KRKRZ_SIGN_PFX` / `KRKRZ_SIGN_PFX_PASSWORD` | .pfx ファイルとそのパスワード (`KRKRZ_SIGN_CERT` が無いとき) |
| `KRKRZ_SIGN_TIMESTAMP_URL` | タイムスタンプのサーバ (RFC 3161)。無いと証明書の期限が切れたときに署名が無効になります。Azure のときは省略すると `http://timestamp.acs.microsoft.com` を使います |
| `SIGNTOOL` | `signtool.exe` の場所 (省略時は PATH と Windows SDK から探します) |

### Azure Artifact Signing で署名する

Azure Artifact Signing (旧 Trusted Signing) は、証明書を手元に置かずに Azure 側で署名するサービスです。
証明書は Microsoft が発行・更新し (有効期間は 3 日なのでタイムスタンプ必須)、署名のたびに Azure のログインで
認証します。EV 証明書のような USB トークンが要らず、組織の本人確認を通せば月額の定額で使えます
(Basic で月 9.99 米ドル・署名 5,000 回まで)。

準備は `tools/azure_signing.py` (Azure CLI を呼ぶ補助スクリプト) で行います。組織で一度だけ行う
**管理者の準備**と、署名する人が各自の PC で一度だけ行う**各自の準備**に分かれます。
サブスクリプションやアカウント名はリポジトリに書かず、コマンドの引数と各自の PC の設定ファイルに置きます。

#### 管理者の準備 (組織で一度だけ)

前提: 有償の Azure サブスクリプションと、その Owner (またはロールを付けられる権限)、Azure CLI
(`winget install -e --id Microsoft.AzureCLI`) と `az login`。

1. 署名アカウントまで作ります。プロバイダ登録・CLI 拡張・リソースグループ・アカウント作成・自分への
   «Artifact Signing Identity Verifier» ロールをまとめて行い、済んでいるものは飛ばします

   ```powershell
   python tools/azure_signing.py account -g <リソースグループ> -a <アカウント名> [-l japaneast] [--subscription <ID>]
   ```

   アカウントは後から別のサブスクリプションへ移せません。月額は作った月から日割りなしでかかります。
2. 表示されたポータルの URL (署名アカウント → Identity validations) で、組織 → Public の本人確認を申請します。
   審査は即日〜20 営業日ほどで、追加書類を求められることもあります
   - 組織名は証明書の発行元 (CN / O) になり、住所の市区町村・都道府県 (L / S) も入ります。後から変えられないので、
     申請前に «証明書のサブジェクトのプレビュー» で確かめます。審査は公的な記録と突き合わせるので、
     商号変更・移転の前の情報が記録に残っていると古いまま通ることがあります
   - 間違って通ったときは、正しい内容で本人確認を申請し直し (新しい登記事項証明書などを求められることがあります)、
     通ったら証明書プロファイルを作り直します (Basic は種類ごとに 1 つなので、古いものを消してから
     `profile` を新しい `--validation-id` で実行)。古い本人確認はポータルで消しておきます
   - 確認メール (リンクの期限 7 日) を受けるので、個人ではなく部署の共有アドレスが無難です
   - 本人確認には有効期限があり (60 日前に通知)、切れるとそれを使うプロファイルで署名できなくなります
3. 審査が通ったら、Identity validation Id を控えて証明書プロファイルを作り、署名する人に
   «Artifact Signing Certificate Profile Signer» ロールをプロファイル単位でまとめて付けます
   (自分にも付きます。`--no-self` で外せます)

   ```powershell
   python tools/azure_signing.py profile -g <RG> -a <アカウント名> -p <プロファイル名> --validation-id <ID> `
     --signer alice@example.com --signer group:CodeSign-Signers --signer sp:<CI のアプリ ID>
   ```

   人の出入りがあるなら Entra ID のグループに付けて、メンバーを出し入れするのが楽です。
   最後に、各自が実行する `init` のコマンドが表示されるので、署名する人に渡します。

#### 各自の準備 (署名する PC ごとに一度だけ)

1. 道具を入れます: Visual Studio (Windows SDK の `signtool.exe` 10.0.22621 以降)、.NET 8 ランタイム (x64)、
   クライアントツール (`winget install -e --id Microsoft.Azure.ArtifactSigningClientTools`)、Azure CLI
2. `az login` (個人用と職場の Microsoft アカウントが同じメールアドレスで «Found multiple accounts» になるときは
   `az config set core.enable_broker_on_windows=false` の後 `az login --tenant <テナント ID>`)
3. 管理者から渡されたコマンドを実行します。道具・ログイン・ロールを確かめて、`%USERPROFILE%\.krkrz\artifact-signing.json`
   (signtool に渡す metadata.json) を書きます

   ```powershell
   python tools/azure_signing.py init -g <RG> -a <アカウント名> -p <プロファイル名>
   python tools/azure_signing.py check --file <試しに署名する exe>   # コピーに署名して検証まで
   ```

これで `python tools/krkrz_windows.py sign` (と `all` / インストーラの署名) が Azure で署名します。
`KRKRZ_SIGN_CERT` などほかの指定が無いときに、上の設定ファイルを自動で使います
(別の場所に置くなら `KRKRZ_SIGN_AZURE_METADATA` で指定)。

metadata.json の中身は次のとおりです (Endpoint はアカウントのリージョンのもの)。
`ExcludeCredentials` は使わない認証を試す待ち時間を省くためで、Azure CLI のログインと環境変数のサービス
プリンシパルは残しています。

```json
{
  "Endpoint": "https://jpe.codesigning.azure.net",
  "CodeSigningAccountName": "<アカウント名>",
  "CertificateProfileName": "<プロファイル名>",
  "ExcludeCredentials": ["ManagedIdentityCredential", "WorkloadIdentityCredential",
                         "SharedTokenCacheCredential", "VisualStudioCredential", "VisualStudioCodeCredential"]
}
```

単体のファイルを手で署名するときは次のとおりです。

```powershell
signtool sign /fd sha256 /tr http://timestamp.acs.microsoft.com /td sha256 `
  /dlib "$env:LOCALAPPDATA\Microsoft\MicrosoftArtifactSigningClientTools\Azure.CodeSigning.Dlib.dll" `
  /dmdf "$env:USERPROFILE\.krkrz\artifact-signing.json" <ファイル>
signtool verify /pa /v <ファイル>
```

CI では `az login` の代わりに、Signer ロールを付けたサービスプリンシパルを環境変数
`AZURE_TENANT_ID` / `AZURE_CLIENT_ID` / `AZURE_CLIENT_SECRET` で渡します。

署名が `403 (Forbidden)` で失敗するときは、証明書プロファイルが無いか、Signer ロールが無い (付けた直後は
反映まで数分かかり、グループの変更は再ログインが要ることがあります) かのどちらかです。

**運用の注意**

- 署名する人には Signer ロールだけを付けます (Owner / Contributor は不要)。ポータルの IAM で付けると
  アカウント全体が範囲になるので、`profile` (プロファイル単位で付けます) を使います。担当を外すときは、
  Entra のアカウントを消す前にロールを外します
- Basic は署名が月 5,000 回まで (ファイル 1 つで 1 回、アカウント内の全プロファイルの合計)。
  `sign` は残す DLL と自分が署名済みのものを飛ばしますが、`stage` からやり直すと全部署名し直しになるので、
  プラグインが多いタイトルを何度も作り直すときは気にします
- 自分たちが責任を持って配る物だけに署名します。他社の配布物への署名は規約違反です
- 不正利用が分かったら、ポータルの証明書プロファイルで拇印から証明書を失効させます (CLI 不可・取り消し不可。
  失効日時より後の署名だけが無効になる)
- クライアントツールの更新: `winget upgrade -e --id Microsoft.Azure.ArtifactSigningClientTools`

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
