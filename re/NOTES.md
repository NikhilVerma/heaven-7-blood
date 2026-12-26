# Heaven 7: how the original works

Notes from reading `re/h7w.exe`. Addresses are from the unpacked program.
The engine in `blood/` holds no art or music. It reads them from your own copy with `tools/extract.py`.

## Flow
- The script at 0x419029 builds 1,151 objects, 365 tracks and 2,744 keys. 0x409a20 runs it.
- The music clock drives time: 2,048 units each second. Key times are stored in steps of 64.
- Each frame animates the object tree, then draws layers in depth order.

## Numbers
- The FPU runs at 24-bit precision, so `f32` matches it. Sine and cosine stay in double until they meet an `f32`.
- `fistp` rounds to nearest even.

## Objects
- 128 words each. Tracks write straight to word slots, so the port keeps that layout.
- Types inherit methods through a parent chain. The table starts at 0x42993c.

## Quirks the port keeps
- The gradient step resets its maximum to 0 when a pixel equals it.
- The distance map keeps only the low byte. Its clamp never fires.
- The slope map moves to the next row two pixels early.
- The blur treats the left and right edges as copies of themselves, and the first row differently.
- Four-pixel sprite loops carry stale bytes at the end of a row.

## Renderer
- 8-pixel strips. A block splits from 8 to 4 to 2 when its corners see different objects.
- Up to 4 texture layers for each corner. Reflections go 3 deep.
- Row 8 of each strip carries into the next, so exact mode runs strips in order.
- 4K mode can run strips on their own.

## Checks
- `tools/cmp_load.py W H`: objects, links, images and keys after loading.
- `tools/cmp_tex.py OBJECT`: one texture recipe, step by step.
- `tools/cmp_anim.py [STEP_MS]`: every object after every frame. 1,150 of 1,151 match. The last holds a scratch word the box ray test writes.
- `tools/cmp_rays.py [RAYS]`: the same random rays through both versions. All 12 plain solids match bit for bit.
- `tools/cmp_verts.py [STEP_MS] [SCENE]`: traced grid corners of every 3D scene. 93,356 of 93,357 match.
- `tools/cmp_solo.py [STEP_MS] [W H] [SCENE]`: every pixel of every 3D scene, before glow sprites and 2D layers.
  320x176 at 1,700 ms steps: 5,575,645 of 5,575,680 equal. 640x352 at 6,000 ms steps: 6,307,817 of 6,307,840 equal.
  Open: the few pixels left are reflections in scenes 86 to 89. Likely cause, not confirmed: type 0x1c has no reflection test,
  so its slot points at the surface routine, which would write over the reflection list.
- `tools/cmp_frames.py [STEP_MS] [W H]`: finished frames.
  320x176 at 700 ms steps: 99.9999% of pixels equal, 228 of 239 frames identical.
  640x352 at 2,000 ms steps: 99.9997% equal, 78 of 84 frames identical.
  Open: a few reflection pixels between about 136 s and 152 s. See `cmp_solo.py` above for the likely cause.
- `tools/cmp_layers.py STEP_MS FRAME`: both planes of the picture after every layer of one frame.

- `tools/cmp_music.py [SECONDS]`: the mixed music. 170 s, 7,495,680 stereo samples, all equal. The original mixer's length (ebx) is in bytes.
- `tools/cmp_sharp.py [STEP_SECONDS]`: 4K picture against the exact 640x352 one, both averaged to 160x88.
  168 frames at 1 s steps: mean difference 2.58 of 255, worst 5.18.
- `tools/look.py OUT.png frames|sharp SECONDS...`: the two side by side.
- 800x440 at 4,000 ms steps: 99.9998% of pixels equal, 39 of 42 frames identical.

## Playing
- `play.sh` runs `h7 play`. Picture time is music samples played x 2048 / 44100, read from the sound card's clock.
- `blood/host/host.m` only opens the window, shows pixels (Metal, no display sync) and plays samples.

## The 4K path (`w.hq`: `sharp.blood`, `draw_sharp` in `raster.blood`)
The exact path stays as it is. What had to change, and why:
- Light rays (0x32, 8): the original moves about 1.41 pixels a step, so its rays shrink on a big picture. The fade per pixel now follows the width,
  with 640 as the base. On the light plane each step also drops about half a level, which is what ends the rays, so that is kept.
- Soft blur (0xf): two flat passes at half size, as wide as 3x3 was at 640.
- Rays: the original adds a small step for each column. Past about 3,200 columns the rounding makes rays the wrong length, and solids shadow themselves.
- Textures and bumps blend 4 pixels. First rays are 16 pixels apart, not 8.
- Letters are 1-bit shapes 48 pixels tall. A smooth outline is rebuilt at load, 8 times larger.
- Object 877 is the drifting clouds and faces, not the credits. It must not be sharpened.
- Speed on an M3 Pro: about 20 ms a frame drawn, 44 frames a second over a whole windowed run, slowest frame 84 ms.

## Still to do
- Under 64 KB.
- A few reflection pixels (see above). Emulator not yet checked against a real Windows run.

## The browser version (`web/`)

`web/build.sh` copies the engine source, takes the threads out, and compiles it to WebAssembly in `build/web` (needs Homebrew `lld` and `binaryen`). `web/sync.sh SITE` also copies it into the website. `web/test.mjs` checks it against the Mac build.

- Sizes: 232,892 bytes, about 79 KB as Brotli. `OPT=z` gives about 162 KB (65 KB) but runs at half the speed at 640x352.
- Checks: 166 frames at 320x176 and 83 at 640x352, every pixel the same as the Mac build. 170 s of music, every sample the same.
- Each worker has its own copy of the demo and draws whole frames in turn. For the frames it skips it still runs the movement (`h7_frame` with paint 0), and `post.settle` lets the dust fall. 4 workers taking turns: 1,621 of 1,621 frames the same as one worker drawing all.
- Speed on the M3 Pro in Chrome with 9 workers: about 50 frames a second at 1920x1056, 15 at 3840x2112. All drawing is on the processor; WebGL only shows the picture. 4K at full speed in a browser needs the ray tracer moved to WebGPU, which is not started.
- An empty Blood program on the Mac is 69 KB. Its thread pool adds about 118 KB. WebAssembly has no threads, so it drops out there.
