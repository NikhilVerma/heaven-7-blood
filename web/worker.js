// One copy of the demo per worker. Each draws whole pictures in turn, so no shared memory is needed.
let e, data, demo, last, song
onmessage = async ({ data: m }) => {
  try {
    if (m.mod) {
      const show = (p, n, stride) => { last = [p >>> 0, n >>> 0, stride] }
      e = (await WebAssembly.instantiate(m.mod, { env: { h7_show: show } })).exports
      e.__wasm_call_ctors?.()
      data = e.blood_alloc(m.data.byteLength, 16) >>> 0
      new Uint8Array(e.memory.buffer).set(new Uint8Array(m.data), data)
      if (m.music) return music(m.data.byteLength, m.music)
      demo = e.h7_open(data, m.data.byteLength, m.w, m.h, m.smooth)
      return postMessage({ ready: 1 })
    }
    // Every frame of the others moves this copy too, so that all copies stay the same.
    for (const t of m.skip) e.h7_frame(demo, t, 0)
    const t0 = performance.now(), on = e.h7_frame(demo, m.time, 1), px = new Uint8Array(m.px ?? last[1] * 4)
    px.set(new Uint8Array(e.memory.buffer, last[0], last[1] * 4))
    postMessage({ time: m.time, on, stride: last[2], ms: performance.now() - t0, px: px.buffer }, [px.buffer])
  } catch (x) { postMessage({ error: String(x) }) }
}
function music(size, seconds) {
  const n = 8192, out = e.blood_alloc(n * 2, 16) >>> 0, all = seconds * 44100 | 0, l = new Float32Array(all), r = new Float32Array(all)
  song = e.h7_song(data, size)
  for (let at = 0; at < all; at += n / 2) {
    e.h7_mix(song, out, n)
    const s = new Int16Array(e.memory.buffer, out, n)
    for (let i = 0; i < n / 2 && at + i < all; i++) { l[at + i] = s[i * 2] / 32768; r[at + i] = s[i * 2 + 1] / 32768 }
  }
  postMessage({ l, r }, [l.buffer, r.buffer])
}
