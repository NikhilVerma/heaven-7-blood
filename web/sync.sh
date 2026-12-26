#!/bin/sh
# Builds the browser version and copies it into the website. Usage: web/sync.sh /path/to/nikhil-verma-com
set -e
cd "$(dirname "$0")/.."
[ -d "$1/public" ] || { echo "use: web/sync.sh WEBSITE_FOLDER"; exit 1; }
web/build.sh
mkdir -p "$1/public/heaven-7"
cp build/web/h7.wasm build/web/h7.bin build/web/player.js build/web/worker.js "$1/public/heaven-7/"
