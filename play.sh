#!/bin/sh
# Plays the demo. `./play.sh w` for a window; `./play.sh h` lists the other letters.
cd "$(dirname "$0")"
[ -x build/h7 ] || ./build.sh
exec build/h7 play blood/data/h7.bin "$1"
