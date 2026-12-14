<!-- source_hash: 26c22df68041 -->
# krkrz_windows — Kirikiri Z for Windows

[日本語](README.md) | English

A wrapper repository that combines the Kirikiri Z (krkrz) engine with a title's data and produces a Windows distribution.

- The engine and plugin sources come from [krkrz_dev](https://github.com/wamsoft/krkrz_dev) through
  `KRKRZ_BASE`. This repository holds only the Windows-specific build and packaging
  (the same layout as [krkrz_linux](https://github.com/wamsoft/krkrz_linux) / [krkrz_android](https://github.com/wamsoft/krkrz_android) /
  krkrz_web / krkrz_ios)
- Per-title settings (`windows-config.json`) and assets can live in a separate folder (the project folder).
  On its own, this repository builds the bundled sample (the krkrz_dev core demos)
- `cmake` (plugin configuration) and `assetPack` (asset import) use the format shared by all wrappers
- The distributed exe is made with the **releaser (`krkrrelease`)**, one of the krkrz_dev standard tools
  (icon, version information, embedded options, security settings, xp3, signatures)
- The default is the **SDL build** (it behaves the same as Linux / macOS / consoles). The WINVER build
  can be chosen to keep using existing titles
- The output is a "run as is" folder, a zip of it, and optionally an Inno Setup installer.
  Steam depots, itch.io, DLsite and similar use the folder as is
- Titles with Kirikiri signatures (`.sig`) can ship the file corruption check tool as well.
  Authenticode signing (the "publisher" shown by Windows) is part of the steps too

Packages for the Microsoft Store / Xbox (msixvc) are handled by krkrz_gdk.

> **Status**: folder / zip / installer, bundling the file corruption check tool, and Authenticode signing.
> The folder / zip are verified with both the SDL and WINVER builds; the installer, the check tool and signing
> with the WINVER build (none of them depends on the variant). Only x64 is supported (arm64 is on hold until
> it can be tested on real hardware). The design is in `TODO-windows-package.md` in krkrz_dev (Japanese).

## Requirements

| Requirement | Notes |
|---|---|
| Visual Studio 2022 (v17.14) | Desktop development with C++. Uses the bundled CMake / Ninja (the same baseline as krkrz_dev) |
| vcpkg | Environment variable `VCPKG_ROOT` |
| `KRKRZ_BASE` | The parent folder of krkrz_dev (the same convention as krkrz_android), with submodules initialized |
| Python 3 | Standard library only |
| GNU Make | Only if you use the Makefile. Calling `python tools/krkrz_windows.py <command>` directly is equivalent |
| Inno Setup 6.3 or later (verified with 7) | Only to make the installer. `ISCC.exe` is looked up on PATH, in the environment variable `ISCC`, and in the default install locations. Without it, the installer is skipped with a warning |
| `signtool.exe` from the Windows SDK | Only for Authenticode signing (installed with Visual Studio) |

> **Path length**: some libraries fetched during the build contain test files with long names. If `PROJECT_DIR`
> (output goes under `${PROJECT_DIR}/build/windows/`) is deep, configure fails at the Windows path length limit.
> Put the project folder somewhere shallow, such as `D:\work\mygame`.

## Setup

1. Clone krkrz_dev and this repository into the same folder
   ```
   <KRKRZ_BASE>/
   ├── krkrz_dev/        ← git clone --recursive https://github.com/wamsoft/krkrz_dev.git
   └── krkrz_windows/    ← this repository
   ```
2. Set the environment variable `KRKRZ_BASE` to that parent folder and `VCPKG_ROOT` to vcpkg

## Build and run

Run from a **Visual Studio 2022 developer shell** (x64 Native Tools Command Prompt / x64 Developer PowerShell
and so on).

```bat
set KRKRZ_BASE=D:\work           & rem where D:\work\krkrz_dev is

rem Package the sample (the krkrz_dev core demos)
python tools\krkrz_windows.py all
rem → build\windows\package\krkrz-sample\                     a folder that runs as is
rem   build\windows\dist\krkrz-sample-1.0.0-windows-x64.zip

build\windows\package\krkrz-sample\krkrz-sample.exe          & rem finds data\ automatically

set PROJECT_DIR=D:\path\to\mygame
python tools\krkrz_windows.py all                             & rem your own project folder
```

| Task | Command |
|---|---|
| Build + assemble + sign + zip / installer | `all` |
| Individual steps (configure/build/install, assemble the package folder, sign, zip / installer) | `build` / `stage` / `sign` / `package` |
| Clean up | `clean` |

`build` also builds the standard tools (the releaser, the signing tool and the check tool) along with the engine and plugins.
`sign` does nothing unless an Authenticode certificate is given (see [Signing](#signing)).

## Project folder (PROJECT_DIR)

As with krkrz_linux, this repository is a shared build system, and each title's settings and assets
can be kept in a separate folder.

| Variable | Meaning |
|---|---|
| `BUILD_SYSTEM_DIR` | This repository (fixed) |
| `PROJECT_DIR` | The project folder. `${PROJECT_DIR}/windows-config.json` is read and output goes to `${PROJECT_DIR}/build/windows/`. If unset, this repository itself (the sample) |
| `KRKRZ_BASE` | The parent folder of krkrz_dev |

`${...}` and relative paths in `windows-config.json` are relative to `PROJECT_DIR`.

## windows-config.json

The file at the repository root is both the sample and the template.

| Key | Meaning |
|---|---|
| `name` / `version` | Display name / version (used in the zip name and in the exe's FileVersion / ProductVersion) |
| `exeName` | Name of the distributed exe (without extension) |
| `variant` | `sdl` (SDL build, default) / `win` (WINVER build, for continuing existing titles) |
| `arch` | `x64` only (x86 is not handled; arm64 is not supported) |
| `cmake.buildType` | `Release` (default) / `Debug` |
| `cmake.options` | Additional CMake variables (such as `{"MASTER": "ON"}`) |
| `cmake.pluginFolders` / `plugins` / `staticPlugins` | Plugin search folders / plugins to build (folder names) / plugins to link statically (the shared wrapper format) |
| `release.icon` | The exe icon (.ico, multiple sizes allowed). Empty keeps the engine's icon |
| `release.versionInfo` | Version information strings (`FileDescription` / `ProductName` / `CompanyName` / `LegalCopyright`) |
| `release.options` | Startup options embedded in the exe (same format as `.cf`) |
| `release.security` | Security settings (`forcedataxp3` / `acceptfilenameargument` and so on; list only what you change) |
| `release.data` | `mode`: `none` (place data with `assetPack`) / `copy` (data.xp3 next to the exe) / `bind` (appended to the exe). With `copy` / `bind`, passing a folder in `source` creates the xp3 (`rpf` selects the profile) |
| `release.signKey` | The private key for Kirikiri signatures (`.sig`). Empty means no signing |
| `authenticode.keepPublishers` | Publishers (names of the signing certificates) whose Authenticode signatures are kept instead of re-signed. Default `["Microsoft Corporation", "Microsoft Windows"]` ([Which files are re-signed](#which-files-are-re-signed)) |
| `runtime.angleDir` | Where ANGLE (`libEGL.dll` / `libGLESv2.dll` / `d3dcompiler_47.dll`) is. If empty, the environment variable `KRKRZ_ANGLE_DIR`, then `plugin64/` in krkrz_dev. If not found, a warning is shown and the build continues |
| `saveData` | **Where save data goes** (see [Save data location](#save-data-location)) |
| `checkTool` | Bundling the file corruption check tool (see [File corruption check tool](#file-corruption-check-tool)) |
| `assetPack` | Asset import (the shared wrapper format: `mirror` / `flatten`, `include` / `exclude`, **first wins**) |
| `package.formats` | `dir` / `zip` / `installer` |
| `package.installer` | Installer settings (see [Installer](#installer)) |

For the `cmake` / `assetPack` / `${...}` expansion formats, see
[Common settings of wrapper repositories](https://wamsoft.github.io/krkrz_dev/en/topics/core/platform_config/) on the public site.
The `release` items mean the same as in the releaser's documentation (`src/tools/krkrz_tools/docs/krkrrelease.md` in krkrz_dev).

## Package contents

```
krkrz-sample/
  krkrz-sample.exe          the exe made by the releaser (icon, version information, embedded options)
  SDL3.dll                  (SDL build)
  d3dcompiler_47.dll, libEGL.dll, libGLESv2.dll
  plugin64/*.dll            plugins
  license.txt, licenses/
  data/ or data.xp3         found automatically when started without arguments
  *.sig                     Kirikiri signatures (when release.signKey is set)
  <checkTool.exeName>.exe / .ini   the file corruption check tool (when checkTool is enabled)
```

- The MSVC runtime and the vcpkg libraries are linked statically, so the VC++ redistributable is not needed
- First wins in the order "releaser output (exe / data.xp3 / .sig) → check tool → engine files → ANGLE → `assetPack`"
- `stage` places files as hard links (on the same drive). `sign` breaks the links before rewriting a file, so the
  build output (`install/`) and the original ANGLE files are never modified

## Save data location

On Windows the engine's default is `savedata` next to the exe, which cannot be written when the
game is placed somewhere read-only (such as Program Files). This wrapper builds `-datapath` from
`saveData` and embeds it in the exe.

| `saveData.location` | Location |
|---|---|
| `documents` (default) | Documents\\`<folder>` |
| `appdata` | AppData\\Roaming\\`<folder>` (Steam Cloud Windows root `WinAppDataRoaming`) |
| `exe` | `savedata` next to the exe (the engine's default; for compatibility with existing titles) |

`saveData.folder` defaults to `name`. Two levels such as `Company\\Title` also work.
Do not change the location between distribution forms (zip / installer) of the same title.

## File corruption check tool

Titles signed with `.sig` through `release.signKey` (a private key made with krkrsign) can ship the standard
file corruption check tool (`krkrcheck`), so players can check for themselves whether files are damaged.

| `checkTool` | Meaning |
|---|---|
| `enabled` | `true` to bundle it |
| `exeName` | The name to ship it under (without extension) |
| `publicKey` | The public key (the pair of `release.signKey`). A Kirikiri 2 "file corruption check tool" .ini can be passed as is |
| `caption` / `notice` | The window title and the explanation (optional; line breaks in `notice` can be written as `\n` in JSON) |

`<exeName>.exe` and `<exeName>.ini` (with the public key and the texts) are placed at the package root. The tool
checks the files under its own folder (the check tool itself is not checked).

## Installer

With `installer` in `package.formats`, an installer is made with Inno Setup
(`dist/<exeName>-<version>-windows-x64-setup.exe`).

| `package.installer` | Meaning |
|---|---|
| `appId` | **A GUID fixed per title** (`{...}`). Changing it makes Windows treat it as a different app, and updates can no longer install over the old version. If empty, the build stops and shows an example |
| `publisher` / `url` | Publisher and website (shown in the "Apps" list) |
| `installMode` | `user` (default; per user, no administrator rights, `%LOCALAPPDATA%\Programs\<name>`) / `admin` (all users, Program Files) / `ask` (the player chooses during installation) |
| `languages` | Languages of the installer screens: `japanese` / `english` (both by default) |
| `desktopIcon` | Whether the desktop shortcut is created by default (the player can turn it off) |
| `licenseFile` | Text shown on the license agreement page (optional) |
| `dirName` / `icon` | The install folder name (default `name`) / the installer's icon (default `release.icon`) |

- A Start menu shortcut and an uninstaller are installed. Uninstalling does not delete save data
- Installing a newer version with the same `appId` updates it in place
- When the check tool is bundled, it becomes an optional component "File corruption check" (selected by default) with its own Start menu shortcut
- `installMode: admin` together with `saveData.location: exe` is rejected, because saving would fail

## Signing

There are two kinds of signatures. `sign` (in `all`, after `stage`) applies them in this order.

1. **Authenticode** (the "publisher" shown by Windows, SmartScreen): the package's exe and DLL files are signed with
   `signtool`. Files Microsoft signed (such as `d3dcompiler_47.dll`) are kept; the rest get the distributor's
   signature ([Which files are re-signed](#which-files-are-re-signed)). The installer is also signed, in `package`
2. **Remaking the Kirikiri `.sig` files**: Authenticode rewrites the exe, so the `.sig` files made by the releaser are
   made again (with `release.signKey`)

The certificate is not written in the settings file but passed through environment variables. Without any of them,
Authenticode signing is skipped.

### Which files are re-signed

Authenticode signatures can be replaced, so files signed by other publishers can carry the distributor's signature
instead. `sign` treats the package's exe and DLL files as follows.

| File | Handling |
|---|---|
| Unsigned or with a broken signature | Signed (an exe rewritten by the releaser lands here, as its original signature is broken) |
| Signed by a publisher in `authenticode.keepPublishers` (Microsoft by default) | Kept |
| Signed by this `sign` last time | Not signed again (the publisher is recorded in `build/windows/authenticode-publisher.txt`) |
| Signed by any other publisher (such as the engine and plugins signed by the Kirikiri distributor) | Replaced with the distributor's signature |

DLLs that Microsoft distributes are better trusted with Microsoft's signature, so they are kept. To keep other
companies' signed DLLs as they are (such as a store SDK's DLL), add their publisher. The publisher is the signer name
in the file's Properties → Digital Signatures tab, or the last "Issued to" in the certificate chain shown by
`signtool verify /pa /v <file>`.

```json
"authenticode": {
    "keepPublishers": ["Microsoft Corporation", "Microsoft Windows", "Valve Corp."]
}
```

Re-signed files are logged as "署名し直します: <file> (元の署名: <publisher>)".

| Environment variable | Meaning |
|---|---|
| `KRKRZ_SIGN_AZURE_METADATA` | The `metadata.json` for Azure Artifact Signing ([Signing with Azure Artifact Signing](#signing-with-azure-artifact-signing)). Takes precedence over the two below |
| `KRKRZ_SIGN_AZURE_DLIB` | Where `Azure.CodeSigning.Dlib.dll` is (by default it is looked up in the client tools' install folder) |
| `KRKRZ_SIGN_CERT` | Thumbprint (SHA1) of a certificate in the certificate store |
| `KRKRZ_SIGN_PFX` / `KRKRZ_SIGN_PFX_PASSWORD` | A .pfx file and its password (when `KRKRZ_SIGN_CERT` is not set) |
| `KRKRZ_SIGN_TIMESTAMP_URL` | The timestamp server (RFC 3161). Without it, signatures become invalid when the certificate expires. With Azure, `http://timestamp.acs.microsoft.com` is used when omitted |
| `SIGNTOOL` | Where `signtool.exe` is (by default it is looked up on PATH and in the Windows SDK) |

### Signing with Azure Artifact Signing

Azure Artifact Signing (formerly Trusted Signing) signs on the Azure side, so no certificate is kept locally.
Microsoft issues and renews the certificate (valid for 3 days, so a timestamp is required), and each signing
authenticates with your Azure login. No USB token is needed as with EV certificates; once the organization passes
identity validation, it is a flat monthly fee (Basic: USD 9.99 a month, up to 5,000 signatures).

Setup is done with `tools/azure_signing.py` (a helper that drives the Azure CLI). It has an **administrator setup**
done once per organization and a **per-user setup** done once on each signing PC. The subscription and account names
are not written in the repository; they are passed as arguments and kept in a settings file on each PC.

#### Administrator setup (once per organization)

Prerequisites: a paid Azure subscription and its Owner (or someone who can assign roles), the Azure CLI
(`winget install -e --id Microsoft.AzureCLI`) and `az login`.

1. Create everything up to the signing account. This registers the resource provider, adds the CLI extension, creates
   the resource group and the account, and gives you the "Artifact Signing Identity Verifier" role; steps already
   done are skipped

   ```powershell
   python tools/azure_signing.py account -g <resource-group> -a <account> [-l japaneast] [--subscription <ID>]
   ```

   An account cannot be moved to another subscription later. The monthly fee starts in the month of creation and is not prorated.
2. At the portal URL it prints (signing account → Identity validations), request Organization → Public validation.
   Review takes from the same day up to about 20 business days, and extra documents may be requested
   - The organization name becomes the certificate's publisher (CN / O), and the address's city and state (L / S) are
     included too. They cannot be changed later, so check "certificate subject preview" before submitting. The review
     matches public records, so a name or address from before a change may still pass if the records are outdated
   - If it passed with wrong details, request validation again with the correct ones (current registry documents may
     be required), then recreate the certificate profile once approved (Basic allows one per type, so delete the old one
     and run `profile` with the new `--validation-id`). Delete the old validation in the portal
   - Confirmation mails (links valid for 7 days) are sent; a shared department address is safer than a personal one
   - Validation expires (a reminder comes 60 days before); after that, profiles using it can no longer sign
3. Once approved, note the Identity validation Id, create the certificate profile, and give the signers the
   "Artifact Signing Certificate Profile Signer" role on that profile in one go (you get it too; `--no-self` skips that)

   ```powershell
   python tools/azure_signing.py profile -g <RG> -a <account> -p <profile> --validation-id <ID> `
     --signer alice@example.com --signer group:CodeSign-Signers --signer sp:<CI app ID>
   ```

   With changing members, granting the role to an Entra ID group and editing its members is easiest.
   At the end it prints the `init` command for signers to run.

#### Per-user setup (once on each signing PC)

1. Install the tools: Visual Studio (`signtool.exe` from the Windows SDK, 10.0.22621 or later), the .NET 8 runtime (x64),
   the client tools (`winget install -e --id Microsoft.Azure.ArtifactSigningClientTools`) and the Azure CLI
2. `az login` (if it fails with "Found multiple accounts" because a personal and a work Microsoft account share the
   address, run `az config set core.enable_broker_on_windows=false` and then `az login --tenant <tenant-id>`)
3. Run the command the administrator gave you. It checks the tools, login and role, and writes
   `%USERPROFILE%\.krkrz\artifact-signing.json` (the metadata.json passed to signtool)

   ```powershell
   python tools/azure_signing.py init -g <RG> -a <account> -p <profile>
   python tools/azure_signing.py check --file <exe to try>   # signs a copy and verifies it
   ```

Now `python tools/krkrz_windows.py sign` (and `all` / the installer signing) signs with Azure. The settings file above
is used automatically when nothing else such as `KRKRZ_SIGN_CERT` is set (point `KRKRZ_SIGN_AZURE_METADATA` at it if
you keep it elsewhere).

The metadata.json looks like this (the Endpoint is the account's region). `ExcludeCredentials` skips the waits for
unused authentication methods; the Azure CLI login and a service principal in environment variables remain.

```json
{
  "Endpoint": "https://jpe.codesigning.azure.net",
  "CodeSigningAccountName": "<account>",
  "CertificateProfileName": "<profile>",
  "ExcludeCredentials": ["ManagedIdentityCredential", "WorkloadIdentityCredential",
                         "SharedTokenCacheCredential", "VisualStudioCredential", "VisualStudioCodeCredential"]
}
```

To sign a single file by hand:

```powershell
signtool sign /fd sha256 /tr http://timestamp.acs.microsoft.com /td sha256 `
  /dlib "$env:LOCALAPPDATA\Microsoft\MicrosoftArtifactSigningClientTools\Azure.CodeSigning.Dlib.dll" `
  /dmdf "$env:USERPROFILE\.krkrz\artifact-signing.json" <file>
signtool verify /pa /v <file>
```

In CI, instead of `az login`, pass a service principal that has the Signer role through the environment variables
`AZURE_TENANT_ID` / `AZURE_CLIENT_ID` / `AZURE_CLIENT_SECRET`.

If signing fails with `403 (Forbidden)`, either the certificate profile does not exist or the Signer role is missing
(a new assignment takes a few minutes, and group changes may need a fresh login).

**Operational notes**

- Give signers only the Signer role (no Owner / Contributor). Granting it in the portal's IAM scopes it to the whole
  account, so use `profile` (it grants per profile). When someone leaves, remove the role before deleting their Entra account
- Basic allows 5,000 signatures a month (one per file, summed over all profiles in the account). `sign` skips kept DLLs
  and those it already signed, but redoing `stage` means signing everything again, so keep it in mind when rebuilding
  a title with many plugins repeatedly
- Sign only what you distribute and are responsible for; signing other parties' files violates the terms
- If misuse is found, revoke the certificate by its thumbprint in the portal's certificate profile (portal only,
  irreversible; only signatures made after the revocation time become invalid)
- Updating the client tools: `winget upgrade -e --id Microsoft.Azure.ArtifactSigningClientTools`

## xp3 archives

With `release.data` set to `copy` / `bind` and a folder in `source`, the releaser creates the xp3. An
`*.xp3` made by another tool (such as a title's own tool with encryption) goes into `archive/` and is placed
at the package root by the sample's `flatten` entry in `assetPack` (`data.xp3` is found automatically).

## Documentation

| Document | Contents |
|---|---|
| [Windows distribution package](https://wamsoft.github.io/krkrz_dev/en/topics/core/windows_package/) | Distribution forms, save data location and signing (public site) |
| [Common settings of wrapper repositories](https://wamsoft.github.io/krkrz_dev/en/topics/core/platform_config/) | The `cmake` / `assetPack` / `${...}` expansion formats |
| `TODO-windows-package.md` in krkrz_dev | The design and stages of this wrapper (Japanese) |
| `src/tools/krkrz_tools/docs/krkrrelease.md` in krkrz_dev | The releaser (Japanese) |
| `src/tools/krkrz_tools/docs/krkrcheck.md` / `krkrsign.md` in krkrz_dev | The check tool / the signing tool (Japanese) |

The Kirikiri Z engine documentation is on the [public site](https://wamsoft.github.io/krkrz_dev/en/).

## License

This repository (build scripts, tools and templates) is under the [MIT License](LICENSE).

The following, referenced or fetched at build time, are under their own licenses; this repository's license does not apply to them.

- The Kirikiri Z engine, plugins and standard tools (each submodule under krkrz_dev)
- SDL3 (zlib License), ANGLE, and the dependencies fetched by vcpkg

The package includes `license.txt` and `licenses/`, written out when Kirikiri Z is installed. Include any other license notices your distribution needs on the title side, according to the engine, plugins and libraries you use.
