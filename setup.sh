#!/bin/sh
# Gets the art, words and music out of your own copy of the original.
# Usage: ./setup.sh [h7-final.zip]   Needs upx and python3.
set -e
cd "$(dirname "$0")"
ZIP=${1:-h7-final.zip}
[ -f "$ZIP" ] || { echo "Download h7-final.zip first:"; echo "https://files.scene.org/view/parties/2000/mekkasymposium00/in64/h7-final.zip"; exit 1; }
[ -d tools/.venv ] || python3 -m venv tools/.venv
tools/.venv/bin/python -m pip install -q -r tools/requirements.txt
mkdir -p original re/dump/look re/out re/ref
unzip -o -q "$ZIP" HEAVEN7W.EXE -d original
[ -f re/h7w.exe ] || upx -qq -d original/HEAVEN7W.EXE -o re/h7w.exe
tools/.venv/bin/python tools/extract.py
echo "Ready. Now run ./play.sh or web/build.sh"
