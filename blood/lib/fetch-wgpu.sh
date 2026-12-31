#!/bin/sh
# Linux only, with sudo: puts wgpu-native, which draws the window there, into /usr/local. Blood
# takes headers from the system's folders and from nowhere else.
set -eu
sum=95a4d90c071005a98d03eab348beaa6b07e16eb00d1dcdb9f8348f75eb97ec5a
zip=$(mktemp)
trap 'rm -f "$zip"' EXIT
curl -fsSL -o "$zip" https://github.com/gfx-rs/wgpu-native/releases/download/v29.0.1.1/wgpu-linux-x86_64-release.zip
got=$(sha256sum <"$zip")
[ "${got%% *}" = "$sum" ] || { echo "wrong checksum: $got" >&2; exit 1; }
unzip -oq "$zip" 'include/*' lib/libwgpu_native.so -d /usr/local
ldconfig
