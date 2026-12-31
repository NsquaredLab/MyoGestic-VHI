#!/bin/sh
# Tests tagged "files" read files or draw a window without a screen. They run as native code and load
# liblsl. The others run in Blood's own VM, which can do neither and needs no liblsl.
set -e
cd "$(dirname "$0")"
BLOOD=${BLOOD:-$HOME/.blood/bin/blood}
"$BLOOD" test --engine vm --skip-tag files
DYLD_LIBRARY_PATH=$PWD/build LD_LIBRARY_PATH=$PWD/build PATH=$PWD/build:$PATH "$BLOOD" test --tag files
