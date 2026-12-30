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
    mkdir -p "$app/MacOS" "$app/Resources"
    "$blood" build --release -o "$app/MacOS/Virtual Hand Interface"
    cp build/liblsl.2.dylib "$app/MacOS/"
    cp hand.bin logo.png icon.icns lib/LICENSE.liblsl "$app/Resources/"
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
    ditto -ck --sequesterRsrc --keepParent dist/VHI.app dist/VHI-macos-arm64.zip
    ;;
*) echo "no release file for $(uname -s) yet" >&2; exit 2 ;;
esac
ls -l dist
