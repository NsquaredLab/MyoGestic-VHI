#!/bin/sh
# Gets liblsl 1.16.2 for one system and puts it where the build and the program look for it:
#   lib/fetch.sh osx-arm64 | linux-x64 | win-x64
set -eu
cd "$(dirname "$0")"
system=$1
case $system in
osx-arm64) sum=306f4fff5a40e4f9d260541b9397b7a20d4fe546e719091b8b001133b092351a from=liblsl.dylib ship=liblsl.2.dylib ;;
linux-x64) sum=ff00944655f43cc3fa07ac0f774f809af46eaaaeba950c932ed69d114e6a3397 from=liblsl.so ship=liblsl.so.2 ;;
win-x64) sum=55f601f0d5ef3ed24bce83191f9973cbde1e80940ed288d1f56e04f58cc14ea8 from=lsl.dll ship=lsl.dll ;;
*) echo "unknown system: $system" >&2; exit 2 ;;
esac
package=$(mktemp)
trap 'rm -f "$package"' EXIT
curl -fsSL -o "$package" "https://www.nuget.org/api/v2/package/SharpLSL.Native.$system/1.16.2.7"
if command -v sha256sum >/dev/null; then got=$(sha256sum <"$package"); else got=$(shasum -a 256 <"$package"); fi
[ "${got%% *}" = "$sum" ] || { echo "wrong checksum: $got" >&2; exit 1; }
unzip -ojq "$package" "runtimes/$system/native/$from" -d .
unzip -opq "$package" LICENSE >LICENSE.liblsl
if [ "$system" = win-x64 ]; then "${DLLTOOL:-llvm-dlltool}" -m i386:x86-64 -d lsl.def -l lsl.lib; fi
mkdir -p ../build
cp "$from" "../build/$ship"
cp ../hand.bin ../logo.png ../build/
