#!/bin/sh
# Builds the demo into build/h7. The data comes from your own copy of the original.
set -e
cd "$(dirname "$0")"
[ -f blood/data/h7.bin ] || tools/.venv/bin/python tools/extract.py
mkdir -p build
cd blood
PATH="$HOME/.blood/bin:$PATH" blood build --opt 3 --lto thin "$@" -o ../build/h7
