# Build

VHI is written in [Blood](https://github.com/anomalyco/blood), version **0.0.28**. Blood is young and a newer version may
not build VHI, so take exactly this one. Everything is in the folder `blood/`.

## What you need

| | |
|---|---|
| All | [Blood 0.0.28](https://github.com/anomalyco/blood/releases/tag/v0.0.28) at `~/.blood/bin/blood`, or its path in `$BLOOD` |
| Mac | the Xcode command line tools |
| Linux | Clang **19** or newer (`BLOOD_CC=clang-19`), `patchelf`, `unzip`, and wgpu-native from `sudo blood/lib/fetch-wgpu.sh` |
| Windows | Visual Studio's C++ build tools, LLVM (for `clang` and `llvm-dlltool`) and Git Bash |

On Ubuntu 24.04, the packages are:

```bash
sudo apt install clang-19 curl unzip patchelf libwayland-dev libxkbcommon-dev libxcb1-dev libxcb-randr0-dev \
    libharfbuzz-dev libfontconfig-dev libfreetype-dev mesa-vulkan-drivers
```

## Build and test

```bash
blood/lib/fetch.sh osx-arm64      # once: liblsl. linux-x64 or win-x64 on the others
blood/test.sh                     # the unit tests
blood/build.sh                    # the release file for this system, into blood/dist/
```

A program can only be built on the system it is for. `build.sh` leaves the unpacked program next to the release file, so
MyoGestic can start it:

```bash
export VHI_PATH=$PWD/blood/dist            # on Linux blood/dist/linux, on Windows blood/dist/windows
```

The other tests drive the finished program from outside, over gRPC and LSL. They open its window and need port 50051:

```bash
export VHI_BIN="$PWD/blood/dist/VHI.app/Contents/MacOS/Virtual Hand Interface"    # or VHI.x86_64, VHI.exe
uv run --group test pytest tests/test_v2_contract.py tests/test_blood.py tests/test_blood_process.py
```

And this compares the hands with the pictures in `tests/pictures/`, which the Godot version drew:

```bash
mkdir -p /tmp/hands && "$VHI_BIN" --pictures /tmp/hands
uv run --no-project --with pillow --with numpy python tests/pictures.py /tmp/hands     # on Linux add --inside
```

## Release

MyoGestic installs the latest release, so everybody gets it at once. Therefore:

1. Set the version in `blood/package.blood` and in `blood/service.blood`, which tells clients, and the date in
   `CHANGELOG.md`.
2. Push the branch and start `.github/workflows/release.yml` by hand on it (*Actions → Release → Run workflow*). It builds
   the three files, compares the hands that each one draws with the saved pictures, and runs the other tests on Linux. It
   makes no release.
3. Take the Mac and Windows files from that run and try them on a real screen. On Windows also run the tests above that
   drive the program. Then correct [what was tested](../getting-started.md#install).
4. Push the tag `v…` on the branch. The same workflow then makes a **draft** with the text from `CHANGELOG.md`.
5. Merge into `main` with a merge commit, so that the tag is part of it, and publish the draft right away. The merge
   updates this website, and its download buttons lead to the latest release.

The Mac app is not signed by a registered developer, so macOS asks people to
[allow it once](../getting-started.md#mac).

## The hand and the icon

`blood/hand.bin` is the hand model and `blood/icon.*` the icon. Both are in the repository already.
`tools/hand/README.md` and `tools/icon/make.py` say how they are made.

## This site

```bash
uv run --group docs properdocs serve      # live at http://127.0.0.1:8000
uv run --group docs properdocs build --strict
```
