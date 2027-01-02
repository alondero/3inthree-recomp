# 3 in Three, rebuilt with Centris

This repository builds the 68k Macintosh version of 3 in Three into a native Windows program.
It uses [Centris](https://github.com/alondero/centris), a static recompiler and Macintosh Toolbox
runtime. Static recompilation translates the original program's machine code to C once at build
time; the finished program does not contain an emulator.

The original game is not included and must not be committed. You need your own copy of the
`3_in_Three.img_.sit` StuffIt archive.

## Setup

Use Windows, Python 3.11 or later, and the MinGW-w64 C compiler with SDL2. With [MSYS2](https://www.msys2.org/) both come from:

```sh
pacman -S mingw-w64-x86_64-gcc mingw-w64-x86_64-SDL2
```

Set `SDL2_DIR` if SDL2 is not in `C:\msys64\mingw64`. Without SDL2 the build still works, but the game gets a plain fixed-size window and
none of the display options below. Linux works too: see the
[Centris README](https://github.com/alondero/centris#readme) for what it needs.

Clone with submodules, or
initialise the Centris submodule after cloning:

```powershell
git clone --recurse-submodules https://github.com/alondero/3inthree-recomp.git
cd 3inthree-recomp
```

If you already cloned without submodules:

```powershell
git submodule update --init
```

Then create a virtual environment and install Centris and the Python dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e centris -r requirements.txt
```

Put `3_in_Three.img_.sit` in the repository root. If your copy is elsewhere, create the ignored
local configuration file `game.local.toml`:

```toml
[source]
archive = "D:/path/to/3_in_Three.img_.sit"
```

## Build and run

Run these commands from PowerShell:

```powershell
.\.venv\Scripts\python -m centris build .
.\3inthree.exe
```

The build writes `3inthree.exe` and a `3inThreeData` folder containing the documents the game
opens at run time (`3 puzzles` and `Player`) plus saves and preferences. Use `--clean` after
changing extraction or hook code:

```powershell
.\.venv\Scripts\python -m centris build . --clean
```

## Display

The game fills its window or the whole screen, and everything about it can be changed while playing, from the View menu or
Preferences (F10 or Ctrl+comma). Choices, the window's size and its place are remembered.

| Key | What it does |
| --- | --- |
| F11, Alt+Enter | Full screen and back. The menus are at the top edge of the screen, or tap Alt |
| F8 | Framing: fill the screen, a margin lit by the picture, or the whole original Mac screen |
| F9 | Picture: redrawn outlines, vintage display, sharp, smooth, or whole pixels |
| F10 | Preferences: also colours, ambient light, interface size, and the original System 7 menus and messages |

"Click to continue" and similar prompts appear in the menu bar, or at the bottom of the picture in full screen.

## Tests and checks

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python -m compileall -q tests
.\.venv\Scripts\python -m ruff check tests
```

The tests include recompiler checks and headless scripted runs of the real game with deterministic
virtual time. The scripted runs check that the game draws its title screen in colour and does not
stop at its colour-depth, missing-file or missing-font dialogs. Others open the real window and check framing, the pointer, prompts,
questions and saving; they are skipped where there is no display (on Linux, start them with `xvfb-run`). A manual scripted run looks like:

```powershell
.\3inthree.exe --headless --script path\to\script.txt --data-dir path\to\data
```

## Centris updates

Every day the "Update centris" workflow looks for a newer Centris that passed its own checks. It builds and tests the game with
it, and commits it to `main` if everything works. If not, the game keeps its version and an issue links to the failed run. It can
also be started by hand under Actions. Players get the update with the next release.

## Releases

The [releases page](https://github.com/alondero/3inthree-recomp/releases) has ready-made builds for Windows, Linux and Android. They leave out the
original's pictures, sounds, text and other data, so you need your own copy of `3_in_Three.img_.sit`:

1. Unpack the download.
2. Put `3_in_Three.img_.sit` in its folder, still packed.
3. Start the game. The first start reads your copy, which can take a minute.

On Android (5.0 or later, 64-bit ARM), install the `.apk` instead. It asks for `3_in_Three.img_.sit` when it first starts. Its icon is the
original's, the only picture from it that the app holds.

v0.0.1 predates these builds and holds only source code.

Maintainers publish a release with *Actions > Release > Run workflow*, which asks for a version tag such as `v1.0.0`. The
workflow builds and tests the game, checks that none of the original's data is in the executable, and checks that the
download plays like the ordinary build once completed. It takes the original from a private repository, which needs the
first two of these settings under *Settings > Secrets and variables > Actions*:

- the variable `ORIGINALS_REPO`: the private repository with `3_in_Three.img_.sit` in its root, as `owner/name`;
- the secret `ORIGINALS_PAT`: a fine-grained token that can only read the contents of that repository;
- the secret `ANDROID_KEYSTORE`: the key that signs the Android app, as a keystore file in base64;
- the secret `ANDROID_KEYSTORE_PASSWORD`: its password.

Make the keystore once and keep a copy of it: Android installs an update only if it has the same key.

```sh
keytool -genkeypair -keystore release.keystore -storetype PKCS12 -alias release -keyalg RSA -keysize 4096 -validity 20000 -dname "CN=release"
base64 -w0 release.keystore
```

**Do not share the result of an ordinary `centris build`: it contains the original's data.** To make a build you can
share, run `python -m centris package . v1.0.0` (needs `pip install pyinstaller`).

## Project layout

| File or folder | Purpose |
| --- | --- |
| `centris/` | Generic recompiler and runtime, as a git submodule |
| `game.toml` | Machine-independent build and runtime settings |
| `hooks.c` | Sends the game's message boxes to the modern interface and reports whether a save worked |
| `game.local.toml` | Machine-specific source archive path; never committed |
| `tests/test_game.py` | Recompiler checks and scripted game tests |
| `tests/scripts/smoke.txt` | Script for a manual headless run |

## Legal note

3 in Three is a commercial game. This repository contains only the porting configuration, hooks and
tests. Do not commit the original archive, extracted resources, built executables, save data or
`game.local.toml`. This project is not affiliated with or endorsed by the original publisher,
trademark holder, or Apple Inc.

## Licence

The code in this repository is released under the MIT licence; see [LICENSE](LICENSE). The licence does not cover
3 in Three itself, which belongs to its owners and is not included. This project is not affiliated with or
endorsed by them or by Apple Inc.
