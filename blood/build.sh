#!/bin/sh
# Builds the release file for the system it runs on into dist/. Needs lib/fetch.sh first.
set -eu
cd "$(dirname "$0")"
blood=${BLOOD:-$HOME/.blood/bin/blood}
version=$(sed -n 's/^    version: "\(.*\)"/\1/p' package.blood)
"$blood" pkg fetch
case $(uname -s) in
Darwin)
    # The oldest macOS that Blood can build for.
    export MACOSX_DEPLOYMENT_TARGET=14.4
    app=dist/VHI.app/Contents
    rm -rf dist/VHI.app && mkdir -p "$app/MacOS" "$app/Resources"
    "$blood" build --release -o "$app/MacOS/Virtual Hand Interface"
    cp build/liblsl.2.dylib "$app/MacOS/"
    cp hand.bin logo.png icon.icns THIRD-PARTY.txt lib/LICENSE.liblsl ../LICENSE "$app/Resources/"
    cat >"$app/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>Virtual Hand Interface</string>
<key>CFBundleIdentifier</key><string>nsquared-lab.vhi</string>
<key>CFBundleName</key><string>Virtual Hand Interface</string>
<key>CFBundleIconFile</key><string>icon</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>$version</string>
<key>CFBundleVersion</key><string>$version</string>
<key>LSMinimumSystemVersion</key><string>$MACOSX_DEPLOYMENT_TARGET</string>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
P
    codesign --force --deep --sign - dist/VHI.app
    ditto -ck --norsrc --noextattr --noqtn --keepParent dist/VHI.app dist/VHI-macos-arm64.zip
    ;;
Linux)
    # Blood finds wgpu-native (lib/fetch-wgpu.sh) only if this is set.
    printf '#!/bin/sh\nexec "%s" -DUI_LINUX_HAS_WGPU=1 "$@"\n' "${BLOOD_CC:-clang}" >build/cc
    chmod +x build/cc
    out=dist/linux
    rm -rf "$out" && mkdir -p "$out"
    BLOOD_CC=$PWD/build/cc "$blood" build --release -o "$out/VHI.x86_64"
    patchelf --set-rpath '$ORIGIN' "$out/VHI.x86_64"
    cp build/liblsl.so.2 "$out/"
    cp /usr/local/lib/libwgpu_native.so "$out/"
    cp hand.bin logo.png ../icon.png add-to-menu.sh THIRD-PARTY.txt lib/LICENSE.liblsl ../LICENSE "$out/"
    tar -czf dist/VHI-linux-x64.tar.gz -C "$out" .
    ;;
MINGW* | MSYS*)
    out=dist/windows
    rm -rf "$out" && mkdir -p "$out"
    # Blood passes no file and no subsystem on to the linker, but the linker reads $LINK. The icon,
    # and no black text window beside the hands.
    LINK="-SUBSYSTEM:WINDOWS -ENTRY:mainCRTStartup $(cygpath -m "$PWD/icon.res")" "$blood" build --release -o "$out/VHI.exe"
    # Without $LINK nothing fails, so look for a piece of the icon in the program.
    hex() { od -An -v -tx1 "$1" | tr -d ' \n'; }
    piece=$(hex icon.res | cut -c 40001-40200)
    hex "$out/VHI.exe" | grep -q "$piece" || { echo "VHI.exe has no icon" >&2; exit 1; }
    # liblsl and VHI.exe need Microsoft's C++ runtime, which a new Windows doesn't have.
    crt=$(ls -d "/c/Program Files"*"/Microsoft Visual Studio"/*/*/VC/Redist/MSVC/*/x64/Microsoft.VC*.CRT | sort -V | tail -1)
    cp "$crt/msvcp140.dll" "$crt/vcruntime140.dll" "$crt/vcruntime140_1.dll" build/lsl.dll "$out/"
    cp hand.bin logo.png THIRD-PARTY.txt lib/LICENSE.liblsl ../LICENSE "$out/"
    rm -f dist/VHI-windows-x64.zip
    (cd "$out" && "$SYSTEMROOT/System32/tar.exe" -a -cf ../VHI-windows-x64.zip -- *)
    ;;
*) echo "no release file for $(uname -s)" >&2; exit 2 ;;
esac
ls -l dist
