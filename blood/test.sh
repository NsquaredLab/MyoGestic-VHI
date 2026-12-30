#!/bin/sh
# Tests tagged "files" read files. They run as native code and load liblsl. The others run in Blood's
# own VM, which reads no files and needs no liblsl.
set -e
cd "$(dirname "$0")"
BLOOD=${BLOOD:-$HOME/.blood/bin/blood}
"$BLOOD" test --engine vm --skip-tag files
DYLD_LIBRARY_PATH=$PWD/build LD_LIBRARY_PATH=$PWD/build PATH=$PWD/build:$PATH "$BLOOD" test --tag files
