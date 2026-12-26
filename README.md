# Heaven Seven, rebuilt in Blood

[Heaven Seven](https://www.pouet.net/prod.php?which=5) is a 64 KB intro by **Exceed** (Picard, Warpig, Shaman and Stephen). It won the 64 KB contest at Mekka & Symposium 2000. The design, words, music and ideas are all theirs.

This is a rebuild of its engine in [Blood](https://blood-lang.org/). It runs on a Mac at up to 3840×2112, and in the browser as WebAssembly. [Watch it here](https://nikhil-verma.com/heaven-7/).

Claude, Anthropic's AI model, wrote all of the code and notes in this repository, working from Nikhil's requests.

**None of Exceed's files are in here.** The engine reads the scenes, words and music from your own copy of the original.

## Run it

You need `upx`, `python3` and [Blood](https://blood-lang.org/) 0.0.23. Download [h7-final.zip](https://files.scene.org/view/parties/2000/mekkasymposium00/in64/h7-final.zip) into this folder, then:

```sh
./setup.sh        # unpacks the original and cuts out its data
./play.sh         # Mac, full screen, 3840x2112
./play.sh w       # in a window; ./play.sh h lists the rest
web/build.sh      # browser version, into build/web (needs Homebrew lld and binaryen)
python3 -m http.server -d build/web
```

## What is where

- `blood/`: the engine. `view`, `solid` and `raster` are the ray tracer, `tex` makes the textures, `world` runs the animation, `post` and `sprite` are the 2D effects, `song` plays the music. `sharp` holds the effects that were reworked for 4K.
- `blood/host/host.m`: the Mac window and sound card.
- `web/`: the browser version. It uses the same engine source with the threads taken out.
- `tools/`: runs the original program in an emulator and compares it with the rebuild.
- `re/NOTES.md`: how the original works, every check with its result, and what is still open.

## How close is it?

The reference is the original program under the Unicorn emulator, not a real Windows PC.

| Check | Result |
| --- | --- |
| Music, 170 seconds | every sample equal |
| Pixels at 320×176, 640×352 and 800×440 | at least 99.9997% equal in the frames compared |
| Browser version against the Mac version | every pixel and sample equal in the frames compared |

The smooth sizes (1920×1056 and 3840×2112) are new, so there is nothing to match them against pixel for pixel. Shrunk to 160×88, the 4K picture is on average 2.6 levels out of 255 away from the original look.

## Rights

Heaven Seven belongs to Exceed. This repository has no licence yet.
