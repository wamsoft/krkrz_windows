#!/usr/bin/env python3
"""azure_signing: Azure Artifact Signing (旧 Trusted Signing) で Authenticode 署名するための準備。

署名する人 (各自・一度だけ):
    python tools/azure_signing.py init -g <リソースグループ> -a <アカウント> -p <プロファイル> [--subscription <ID>]
        → 署名に要る道具と Azure のログイン・ロールを確かめ、metadata.json を既定の場所に書く。
          以後 `krkrz_windows.py sign` はそれを自動で使う
    python tools/azure_signing.py check [--file <exe>]
        → 準備ができているか確かめる。--file を渡すとそのコピーに試しに署名する

組織の管理者 (まとめて):
    python tools/azure_signing.py account -g <RG> -a <アカウント> [-l japaneast] [--subscription <ID>]
        → プロバイダ登録・CLI 拡張・リソースグループ・署名アカウント作成・自分に Identity Verifier ロール。
          この後ポータルで本人確認 (組織 / Public) を申請する
    python tools/azure_signing.py profile -g <RG> -a <アカウント> -p <プロファイル> --validation-id <ID>
                                          [--signer <メール|group:名前|objectId> ...] [--no-self]
        → 本人確認が通った後: 証明書プロファイル (Public Trust) を作り、自分と --signer に
          Certificate Profile Signer ロールをプロファイル単位で付ける

Azure CLI (az) と artifact-signing 拡張を使う。標準ライブラリだけで動く。
組織固有の値 (サブスクリプション・アカウント名など) はリポジトリに書かず、引数か metadata.json に置く。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from krkrz_windows import (AZURE_TIMESTAMP_URL, default_azure_metadata,  # noqa: E402
                           find_azure_dlib, find_signtool)

ROLE_VERIFIER = "Artifact Signing Identity Verifier"
ROLE_SIGNER = "Artifact Signing Certificate Profile Signer"
CLIENT_TOOLS_ID = "Microsoft.Azure.ArtifactSigningClientTools"

# 署名で試さない認証 (待ち時間を減らす)。Azure CLI のログインと環境変数のサービスプリンシパルは残す
EXCLUDE_CREDENTIALS = ["ManagedIdentityCredential", "WorkloadIdentityCredential", "SharedTokenCacheCredential",
                       "VisualStudioCredential", "VisualStudioCodeCredential"]


class AzError(Exception):
    pass


def _decode(b: bytes) -> str:
    """az.cmd は python -I で動くので PYTHONIOENCODING が効かず、出力はコンソールのコードページになる。"""
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        return b.decode("mbcs" if os.name == "nt" else "utf-8", errors="replace")


def az(*args, sub=None, check=True):
    """az を実行して JSON を返す (出力が無ければ None)。"""
    exe = shutil.which("az")
    if not exe:
        sys.exit("Azure CLI (az) がありません: winget install -e --id Microsoft.AzureCLI")
    cmd = [exe, *args, "--only-show-errors", "-o", "json"]
    if sub:
        cmd += ["--subscription", sub]
    # Git Bash から呼ばれても /subscriptions/... を変換させない
    env = dict(os.environ, MSYS_NO_PATHCONV="1")
    r = subprocess.run(cmd, capture_output=True, env=env)
    if r.returncode != 0:
        if check:
            raise AzError(_decode(r.stderr).strip() or f"az {' '.join(args)} failed")
        return None
    out = _decode(r.stdout).strip()
    return json.loads(out) if out else None


def prop(obj, key, default=None):
    """artifact-signing 拡張は properties を平らにして返すので、両方の形を見る。"""
    if key in obj:
        return obj[key]
    return obj.get("properties", {}).get(key, default)


def ok(msg):
    print(f"  [OK] {msg}")


def ng(msg):
    print(f"  [NG] {msg}")


def info(msg):
    print(f"  ... {msg}")


# ---------------------------------------------------------------------------
# 共通
# ---------------------------------------------------------------------------

def current_account():
    try:
        return az("account", "show")
    except AzError:
        return None


def ensure_extension():
    exts = az("extension", "list") or []
    if not any(e.get("name") == "artifact-signing" for e in exts):
        info("az extension add --name artifact-signing")
        az("extension", "add", "--name", "artifact-signing")


def me_object_id():
    return az("ad", "signed-in-user", "show", "--query", "id")


def account_id(sub, rg, name):
    return f"/subscriptions/{sub}/resourceGroups/{rg}/providers/Microsoft.CodeSigning/codeSigningAccounts/{name}"


def has_role(scope, role, object_id, sub):
    lst = az("role", "assignment", "list", "--scope", scope, "--include-inherited", "--assignee", object_id,
             "--query", f"[?roleDefinitionName=='{role}']", sub=sub, check=False) or []
    return bool(lst)


def assign_role(scope, role, object_id, ptype, sub, label):
    if has_role(scope, role, object_id, sub):
        ok(f"{label}: {role} (付与済み)")
        return
    az("role", "assignment", "create", "--assignee-object-id", object_id, "--assignee-principal-type", ptype,
       "--role", role, "--scope", scope, sub=sub)
    ok(f"{label}: {role} を付けました (反映まで数分かかることがあります)")


def resolve_principal(spec):
    """メール / group:名前 / objectId → (objectId, 種類)。"""
    if spec.startswith("group:"):
        return az("ad", "group", "show", "--group", spec[6:], "--query", "id"), "Group"
    if re.fullmatch(r"[0-9a-fA-F-]{36}", spec):
        return spec, "User"  # objectId 直接 (サービスプリンシパルは sp:<appId> で)
    if spec.startswith("sp:"):
        return az("ad", "sp", "show", "--id", spec[3:], "--query", "id"), "ServicePrincipal"
    return az("ad", "user", "show", "--id", spec, "--query", "id"), "User"


def dotnet_ok():
    exe = shutil.which("dotnet")
    if not exe:
        return False
    r = subprocess.run([exe, "--list-runtimes"], capture_output=True, text=True)
    return any(int(m.group(1)) >= 8 for m in re.finditer(r"Microsoft\.NETCore\.App (\d+)\.", r.stdout))


# ---------------------------------------------------------------------------
# account / profile (管理者)
# ---------------------------------------------------------------------------

def cmd_account(a):
    acc = current_account()
    if not acc:
        sys.exit("az login でログインしてください")
    sub = a.subscription or acc["id"]
    print(f"サブスクリプション: {sub}")
    prov = az("provider", "show", "--namespace", "Microsoft.CodeSigning", "--query", "registrationState", sub=sub)
    if prov != "Registered":
        info("Microsoft.CodeSigning を登録します (数分かかります)")
        az("provider", "register", "--namespace", "Microsoft.CodeSigning", "--wait", sub=sub)
    ok("リソースプロバイダ Microsoft.CodeSigning")
    ensure_extension()
    ok("CLI 拡張 artifact-signing")
    if not az("group", "exists", "--name", a.resource_group, sub=sub):
        az("group", "create", "--name", a.resource_group, "--location", a.location, sub=sub)
    ok(f"リソースグループ {a.resource_group}")
    info_acc = az("artifact-signing", "show", "-n", a.account, "-g", a.resource_group, sub=sub, check=False)
    if not info_acc:
        avail = az("artifact-signing", "check-name-availability", "--name", a.account, sub=sub, check=False)
        if avail and not avail.get("nameAvailable", True):
            sys.exit(f"アカウント名 {a.account} は使えません: {avail.get('message', '')}")
        info("署名アカウントを作ります (月額は作った月から日割りなしでかかります)")
        info_acc = az("artifact-signing", "create", "-n", a.account, "-g", a.resource_group, "-l", a.location,
                      "--sku", a.sku, sub=sub)
    ok(f"署名アカウント {a.account} ({prop(info_acc, 'accountUri')})")
    scope = account_id(sub, a.resource_group, a.account)
    assign_role(scope, ROLE_VERIFIER, me_object_id(), "User", sub, "自分")
    print()
    print("次はポータルで本人確認を申請します: 署名アカウント → Identity validations → 組織 → Public")
    print(f"  https://portal.azure.com/#resource{scope}/identityValidations")
    print("通ったら Identity validation Id を控えて `profile` を実行してください。")


def cmd_profile(a):
    acc = current_account()
    if not acc:
        sys.exit("az login でログインしてください")
    sub = a.subscription or acc["id"]
    ensure_extension()
    prof = az("artifact-signing", "certificate-profile", "show", "-g", a.resource_group, "--account-name", a.account,
              "-n", a.profile, sub=sub, check=False)
    if not prof:
        if not a.validation_id:
            sys.exit("証明書プロファイルを作るには --validation-id (ポータルの Identity validation Id) が要ります")
        info(f"証明書プロファイル {a.profile} ({a.profile_type}) を作ります")
        args = ["artifact-signing", "certificate-profile", "create", "-g", a.resource_group,
                "--account-name", a.account, "-n", a.profile, "--profile-type", a.profile_type,
                "--identity-validation-id", a.validation_id]
        if a.include_street:
            args += ["--include-street-address", "true"]
        if a.include_postal_code:
            args += ["--include-postal-code", "true"]
        prof = az(*args, sub=sub)
    ok(f"証明書プロファイル {a.profile} ({prop(prof, 'status', '?')})")
    scope = account_id(sub, a.resource_group, a.account) + f"/certificateProfiles/{a.profile}"
    if not a.no_self:
        assign_role(scope, ROLE_SIGNER, me_object_id(), "User", sub, "自分")
    for s in a.signer or []:
        oid, ptype = resolve_principal(s)
        assign_role(scope, ROLE_SIGNER, oid, ptype, sub, s)
    print()
    print("署名する人は各自で次を一度実行します:")
    print(f"  python tools/azure_signing.py init -g {a.resource_group} -a {a.account} -p {a.profile}"
          + (f" --subscription {sub}" if a.subscription else ""))


# ---------------------------------------------------------------------------
# init / check (各自)
# ---------------------------------------------------------------------------

def check_tools():
    good = True
    st = find_signtool()
    if st:
        ok(f"signtool: {st}")
    else:
        good = False
        ng("signtool.exe がありません (Visual Studio か Windows SDK 10.0.22621 以降を入れてください)")
    dl = find_azure_dlib()
    if dl:
        ok(f"Dlib: {dl}")
    else:
        good = False
        ng(f"Azure.CodeSigning.Dlib.dll がありません: winget install -e --id {CLIENT_TOOLS_ID}")
    if dotnet_ok():
        ok(".NET 8 以降のランタイム")
    else:
        good = False
        ng(".NET 8 以降のランタイム (x64) がありません: winget install -e --id Microsoft.DotNet.Runtime.8")
    return good


def check_azure(meta, sub=None):
    """ログインと Signer ロールを確かめる。metadata.json にはサブスクリプションが無いので一覧から探す。"""
    acc = current_account()
    if not acc:
        ng("Azure にログインしていません: az login (失敗するときは README の «Found multiple accounts» を参照)")
        return False
    ok(f"Azure ログイン: {acc['user']['name']} ({acc['name']})")
    name, prof = meta["CodeSigningAccountName"], meta["CertificateProfileName"]
    found = None
    subs = [sub] if sub else [acc["id"]] + [s["id"] for s in (az("account", "list") or []) if s["id"] != acc["id"]]
    for s in subs:
        lst = az("artifact-signing", "list", "--query", f"[?name=='{name}'].id", sub=s, check=False) or []
        if lst:
            found = (s, lst[0])
            break
    if not found:
        ng(f"署名アカウント {name} が見えません (サブスクリプションの閲覧権限が無いか、名前が違います)。"
           "ロールがあれば署名はできるので、このまま署名を試してください")
        return True
    scope = f"{found[1]}/certificateProfiles/{prof}"
    try:
        oid = me_object_id()
    except AzError:
        info("自分の objectId が取れないのでロールの確認を飛ばします")
        return True
    if has_role(scope, ROLE_SIGNER, oid, found[0]):
        ok(f"{ROLE_SIGNER} (プロファイル {prof})")
        return True
    ng(f"{ROLE_SIGNER} がありません。管理者に付けてもらってください "
       f"(グループ経由で付いている場合はここでは見えないことがあります)")
    return False


def write_metadata(path: Path, endpoint, account, profile):
    meta = {
        "Endpoint": endpoint.rstrip("/"),
        "CodeSigningAccountName": account,
        "CertificateProfileName": profile,
        "ExcludeCredentials": EXCLUDE_CREDENTIALS,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return meta


def cmd_init(a):
    print("署名の道具:")
    check_tools()
    print("Azure:")
    acc = current_account()
    if not acc:
        sys.exit("先に az login でログインしてください")
    sub = a.subscription
    endpoint = a.endpoint
    if not endpoint:
        ensure_extension()
        info_acc = az("artifact-signing", "show", "-n", a.account, "-g", a.resource_group, sub=sub, check=False)
        if not info_acc:
            sys.exit(f"署名アカウント {a.account} が見えません。--subscription を付けるか、"
                     "閲覧権限が無ければ --endpoint (例 https://jpe.codesigning.azure.net) を指定してください")
        endpoint = prop(info_acc, "accountUri")
    path = Path(a.output) if a.output else default_azure_metadata()
    meta = write_metadata(path, endpoint, a.account, a.profile)
    ok(f"metadata.json を書きました: {path}")
    check_azure(meta, sub)
    print()
    print("これで `python tools/krkrz_windows.py sign` が Azure で署名します"
          + ("" if not a.output else f" (環境変数 KRKRZ_SIGN_AZURE_METADATA={path} を設定してください)"))
    print("確認だけなら: python tools/azure_signing.py check --file <署名してみる exe>")


def cmd_check(a):
    path = Path(a.metadata) if a.metadata else Path(os.environ.get("KRKRZ_SIGN_AZURE_METADATA") or
                                                    default_azure_metadata())
    print("署名の道具:")
    good = check_tools()
    print("設定:")
    if not path.is_file():
        ng(f"metadata.json がありません: {path} (先に init を実行してください)")
        sys.exit(1)
    meta = json.loads(path.read_text(encoding="utf-8"))
    ok(f"{path}: {meta.get('CodeSigningAccountName')} / {meta.get('CertificateProfileName')} @ {meta.get('Endpoint')}")
    print("Azure:")
    good = check_azure(meta) and good
    if a.file:
        print("試し署名:")
        src = Path(a.file)
        with tempfile.TemporaryDirectory() as td:
            dst = Path(td) / src.name
            shutil.copy2(src, dst)
            st = find_signtool()
            r = subprocess.run([str(st), "sign", "/fd", "sha256", "/tr", AZURE_TIMESTAMP_URL, "/td", "sha256",
                                "/dlib", str(find_azure_dlib()), "/dmdf", str(path), str(dst)],
                               capture_output=True, text=True, errors="replace")
            if r.returncode != 0:
                good = False
                out = (r.stdout + r.stderr).strip()
                ng("署名できませんでした:\n" + "\n".join(out.splitlines()[-12:]))
                if "403" in out:
                    info("403 (Forbidden): 証明書プロファイルが無いか、Signer ロールがまだ無い/反映待ちです")
                elif "401" in out or "CredentialUnavailable" in out:
                    info("認証できません: az login し直してください")
            else:
                v = subprocess.run([str(st), "verify", "/pa", "/v", str(dst)], capture_output=True, text=True,
                                   errors="replace")
                # 署名の証明書チェーンはルートから順に並ぶので、タイムスタンプの前の最後が署名した証明書
                chain = v.stdout.split("The signature is timestamped")[0]
                issued = re.findall(r"Issued to: (.+)", chain)
                stamped = "The signature is timestamped" in v.stdout
                if v.returncode == 0 and stamped:
                    ok(f"署名・検証できました (発行先: {issued[-1].strip() if issued else '?'}、タイムスタンプあり)")
                elif v.returncode == 0:
                    good = False
                    ng("署名はできましたがタイムスタンプがありません")
                else:
                    good = False
                    ng("署名はできましたが検証に失敗しました:\n" + v.stdout.strip())
    print()
    print("準備できています" if good else "足りないものがあります")
    sys.exit(0 if good else 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="command", required=True)

    def common(p, profile=True):
        p.add_argument("-g", "--resource-group", required=True)
        p.add_argument("-a", "--account", required=True, help="署名アカウント名")
        if profile:
            p.add_argument("-p", "--profile", required=True, help="証明書プロファイル名")
        p.add_argument("--subscription", help="サブスクリプション (省略時は az の既定)")

    p = sp.add_parser("account", help="(管理者) 署名アカウントまで作る")
    common(p, profile=False)
    p.add_argument("-l", "--location", default="japaneast")
    p.add_argument("--sku", default="Basic", choices=["Basic", "Premium"])

    p = sp.add_parser("profile", help="(管理者) 証明書プロファイルを作り Signer ロールを付ける")
    common(p)
    p.add_argument("--validation-id", help="Identity validation Id (プロファイルを新しく作るとき)")
    p.add_argument("--profile-type", default="PublicTrust", choices=["PublicTrust", "PublicTrustTest"])
    p.add_argument("--include-street", action="store_true", help="証明書の発行元に番地を含める")
    p.add_argument("--include-postal-code", action="store_true", help="証明書の発行元に郵便番号を含める")
    p.add_argument("--signer", action="append", help="Signer ロールを付ける相手 (メール / group:名前 / sp:appId / objectId)")
    p.add_argument("--no-self", action="store_true", help="自分には Signer ロールを付けない")

    p = sp.add_parser("init", help="(各自) 道具とロールを確かめ metadata.json を書く")
    common(p)
    p.add_argument("--endpoint", help="アカウントのエンドポイント (アカウントを閲覧できないとき)")
    p.add_argument("-o", "--output", help=f"metadata.json の書き先 (省略時 {default_azure_metadata()})")

    p = sp.add_parser("check", help="(各自) 準備できているか確かめる")
    p.add_argument("--metadata", help="metadata.json (省略時は KRKRZ_SIGN_AZURE_METADATA か既定の場所)")
    p.add_argument("--file", help="このファイルのコピーに試しに署名する")

    a = ap.parse_args()
    try:
        {"account": cmd_account, "profile": cmd_profile, "init": cmd_init, "check": cmd_check}[a.command](a)
    except AzError as e:
        sys.exit(f"az のエラー: {e}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
