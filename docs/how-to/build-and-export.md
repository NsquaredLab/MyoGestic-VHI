# Build VHI

VHI needs [Blood](https://github.com/anomalyco/blood) **0.0.28**, exactly this version. The code is in the folder `blood/`.

## What you need

| System | Needs |
|---|---|
| All | [Blood 0.0.28](https://github.com/anomalyco/blood/releases/tag/v0.0.28) at `~/.blood/bin/blood`, or its path in `$BLOOD` |
| Mac | The Xcode command line tools |
| Linux | Clang **19** or newer, `patchelf`, `unzip` and wgpu-native |
| Windows | Visual Studio's C++ build tools, LLVM (for `clang` and `llvm-dlltool`) and Git Bash |

On Ubuntu 24.04, these commands install everything except Blood:

```bash
sudo apt install clang-19 curl unzip patchelf libwayland-dev \
    libxkbcommon-dev libxcb1-dev libxcb-randr0-dev libharfbuzz-dev \
    libfontconfig-dev libfreetype-dev mesa-vulkan-drivers
sudo sh blood/lib/fetch-wgpu.sh
export BLOOD_CC=clang-19
```

## Build and test

Build VHI on the system that it is for.

```bash
blood/lib/fetch.sh osx-arm64  # gets liblsl, once; or linux-x64, win-x64
blood/test.sh                 # the unit tests
blood/build.sh                # the release file, in blood/dist/
```

`build.sh` also leaves the unpacked program there. To use it with MyoGestic:

```bash
# On Linux blood/dist/linux, on Windows blood/dist/windows
export VHI_PATH=$PWD/blood/dist
```

The other tests start the finished program and talk to it over gRPC and LSL. Close VHI first, because they need its port:

```bash
# Or the path of VHI.x86_64 or VHI.exe
export VHI_BIN="$PWD/blood/dist/VHI.app/Contents/MacOS/Virtual Hand Interface"
uv run --group test pytest tests/test_v2_contract.py \
    tests/test_blood.py tests/test_blood_process.py
```

This test compares the hands with the pictures of the older Godot version in `tests/pictures/`:

```bash
mkdir -p /tmp/hands && "$VHI_BIN" --pictures /tmp/hands
# On Linux, add --inside at the end
uv run --no-project --with pillow --with numpy \
    python tests/pictures.py /tmp/hands
```

## Release

MyoGestic installs the latest release, so each new installation gets it at once.

1. Set the version in `blood/package.blood` and `blood/service.blood`, and the date in `CHANGELOG.md`.
2. Push the branch. Start `.github/workflows/release.yml` on it by hand (*Actions → Release → Run workflow*). It builds the
   three files, and runs the unit tests and the picture test on each system. The other tests run on Linux only, without the
   slow ones. It makes no release.
3. Try the Mac and Windows files from that run on a real screen. On Windows, also run the tests that open the window. Then
   correct the [list of tested systems](../getting-started.md#install).
4. Push the tag `v…` on the branch. The same workflow then makes a **draft** with the text from `CHANGELOG.md`.
5. Merge into `main` with a merge commit, so that `main` contains the tag. Publish the draft at once, because the merge
   updates this website and its download buttons.

## The hand and the icon

`blood/hand.bin` is the hand model, and `blood/icon.*` is the icon. `tools/hand/README.md` and `tools/icon/make.py` say how
to make them.

## This website

```bash
uv run --group docs properdocs serve      # at http://127.0.0.1:8000
uv run --group docs properdocs build --strict
```
