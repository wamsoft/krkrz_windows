<!-- source_hash: 47cf8ec66c3a -->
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
- The output is a "run as is" folder and a zip of it. Steam depots, itch.io, DLsite and similar use the
  folder as is

Packages for the Microsoft Store / Xbox (msixvc) are handled by krkrz_gdk.

> **Status**: up to stage P1 (folder + zip). The installer (Inno Setup), Authenticode signing,
> bundling the file corruption check tool, and verification of the WINVER build / x86 are later stages.
> The plan is in `TODO-windows-package.md` in krkrz_dev (Japanese).

## Requirements

| Requirement | Notes |
|---|---|
| Visual Studio 2022 (v17.14) | Desktop development with C++. Uses the bundled CMake / Ninja (the same baseline as krkrz_dev) |
| vcpkg | Environment variable `VCPKG_ROOT` |
| `KRKRZ_BASE` | The parent folder of krkrz_dev (the same convention as krkrz_android), with submodules initialized |
| Python 3 | Standard library only |
| GNU Make | Only if you use the Makefile. Calling `python tools/krkrz_windows.py <command>` directly is equivalent |

## Setup

1. Clone krkrz_dev and this repository into the same folder
   ```
   <KRKRZ_BASE>/
   ├── krkrz_dev/        ← git clone --recursive https://github.com/wamsoft/krkrz_dev.git
   └── krkrz_windows/    ← this repository
   ```
2. Set the environment variable `KRKRZ_BASE` to that parent folder and `VCPKG_ROOT` to vcpkg

## Build and run

Run from a **Visual Studio 2022 developer shell** (x64 Native Tools Command Prompt / Developer PowerShell
and so on, targeting the same architecture as `arch`).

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
| Build + assemble + zip | `all` |
| Individual steps (configure/build/install, assemble the package folder, zip) | `build` / `stage` / `package` |
| Clean up | `clean` |

`build` also builds the standard tools (the releaser and others) along with the engine and plugins.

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
| `arch` | `x64` (default) / `x86` (arm64 is not supported) |
| `cmake.buildType` | `Release` (default) / `Debug` |
| `cmake.options` | Additional CMake variables (such as `{"MASTER": "ON"}`) |
| `cmake.pluginFolders` / `plugins` / `staticPlugins` | Plugin search folders / plugins to build (folder names) / plugins to link statically (the shared wrapper format) |
| `release.icon` | The exe icon (.ico, multiple sizes allowed). Empty keeps the engine's icon |
| `release.versionInfo` | Version information strings (`FileDescription` / `ProductName` / `CompanyName` / `LegalCopyright`) |
| `release.options` | Startup options embedded in the exe (same format as `.cf`) |
| `release.security` | Security settings (`forcedataxp3` / `acceptfilenameargument` and so on; list only what you change) |
| `release.data` | `mode`: `none` (place data with `assetPack`) / `copy` (data.xp3 next to the exe) / `bind` (appended to the exe). With `copy` / `bind`, passing a folder in `source` creates the xp3 (`rpf` selects the profile) |
| `release.signKey` | The private key for Kirikiri signatures (`.sig`). Empty means no signing |
| `saveData` | **Where save data goes** (see [Save data location](#save-data-location)) |
| `assetPack` | Asset import (the shared wrapper format: `mirror` / `flatten`, `include` / `exclude`, **first wins**) |
| `package.formats` | `dir` / `zip` |

For the `cmake` / `assetPack` / `${...}` expansion formats, see
[Common settings of wrapper repositories](https://wamsoft.github.io/krkrz_dev/en/topics/core/platform_config/) on the public site.
The `release` items mean the same as in the releaser's documentation (`src/tools/krkrz_tools/docs/krkrrelease.md` in krkrz_dev).

## Package contents

```
krkrz-sample/
  krkrz-sample.exe          the exe made by the releaser (icon, version information, embedded options)
  SDL3.dll                  (SDL build)
  d3dcompiler_47.dll, libEGL.dll, libGLESv2.dll
  plugin64/*.dll            plugins (plugin/ on x86)
  license.txt, licenses/
  data/ or data.xp3         found automatically when started without arguments
```

- The MSVC runtime and the vcpkg libraries are linked statically, so the VC++ redistributable is not needed
- First wins in the order "releaser output (exe / data.xp3 / .sig) → engine files → `assetPack`"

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

## xp3 archives

With `release.data` set to `copy` / `bind` and a folder in `source`, the releaser creates the xp3. An
`*.xp3` made by another tool (such as a title's own tool with encryption) goes into `archive/` and is placed
at the package root by the sample's `flatten` entry in `assetPack` (`data.xp3` is found automatically).

## Documentation

| Document | Contents |
|---|---|
| [Common settings of wrapper repositories](https://wamsoft.github.io/krkrz_dev/en/topics/core/platform_config/) | The `cmake` / `assetPack` / `${...}` expansion formats |
| `TODO-windows-package.md` in krkrz_dev | The design and stages of this wrapper (Japanese) |
| `src/tools/krkrz_tools/docs/krkrrelease.md` in krkrz_dev | The releaser (Japanese) |

The Kirikiri Z engine documentation is on the [public site](https://wamsoft.github.io/krkrz_dev/en/).

## License

This repository (build scripts, tools and templates) is under the [MIT License](LICENSE).

The following, referenced or fetched at build time, are under their own licenses; this repository's license does not apply to them.

- The Kirikiri Z engine, plugins and standard tools (each submodule under krkrz_dev)
- SDL3 (zlib License), ANGLE, and the dependencies fetched by vcpkg

The package includes `license.txt` and `licenses/`, written out when Kirikiri Z is installed. Include any other license notices your distribution needs on the title side, according to the engine, plugins and libraries you use.
