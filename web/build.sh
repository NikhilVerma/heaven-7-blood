#!/bin/sh
# Builds the browser version into build/web. Needs `lld` and `binaryen` from Homebrew.
# The engine is the same source as the Mac version, minus threads.
set -e
cd "$(dirname "$0")/.."
[ -f blood/data/h7.bin ] || tools/.venv/bin/python tools/extract.py
OPT=${OPT:-2}
SRC=build/web-src-$OPT
OUT=${OUT:-build/web}
mkdir -p "$SRC" "$OUT"
rm -f "$SRC"/*.blood
for f in load mat num post raster scene sharp solid song sprite tex view world; do
    sed -e 's/ needs { std\.tasks\.Tasks }//' -e 's/std\.tasks\.par_for_chunks_mut/h7.par.chunks/' -e 's/std\.tasks\.par_map/h7.par.map/' "blood/$f.blood" > "$SRC/$f.blood"
done
cp web/*.blood "$SRC/"
LD=$(ls /opt/homebrew/opt/lld*/bin/wasm-ld | head -1)
(cd "$SRC" && BLOOD_WASM_LD="$LD" "$HOME/.blood/bin/blood" build h7.web --target wasm32-unknown-unknown --emit cdylib --opt "$OPT" --lto full -o big.wasm)
wasm-opt "-O${SHRINK:-z}" --all-features --strip-debug --strip-producers "$SRC/big.wasm" -o "$OUT/h7.wasm"
cp web/index.html web/player.js web/worker.js blood/data/h7.bin "$OUT/"

