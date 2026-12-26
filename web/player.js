// Plays the demo on a canvas, in time with its music.
const TICKS = 2048, SECONDS = 172
let loaded
const get = name => fetch(new URL(name, import.meta.url)).then(r => { if (!r.ok) throw Error(name + ' is missing.'); return r.arrayBuffer() })
const files = () => loaded ??= Promise.all([get('h7.wasm').then(b => WebAssembly.compile(b)), get('h7.bin')])

function screen(canvas, w, h) {
  canvas.width = w; canvas.height = h
  const g = canvas.getContext('webgl2', { alpha: false, antialias: false })
  if (!g) throw Error('This browser has no WebGL 2.')
  const p = g.createProgram()
  for (const [k, s] of [[g.VERTEX_SHADER, 'out vec2 t;void main(){t=vec2(gl_VertexID&1,gl_VertexID>>1);gl_Position=vec4(t*vec2(2,-2)+vec2(-1,1),0,1);}'],
    [g.FRAGMENT_SHADER, 'precision highp float;in vec2 t;uniform sampler2D s;out vec4 c;void main(){c=vec4(texture(s,t).bgr,1);}']]) {
    const x = g.createShader(k); g.shaderSource(x, '#version 300 es\n' + s); g.compileShader(x); g.attachShader(p, x)
  }
  g.linkProgram(p); g.useProgram(p)
  g.bindTexture(g.TEXTURE_2D, g.createTexture())
  g.texStorage2D(g.TEXTURE_2D, 1, g.RGBA8, w, h)
  for (const k of [g.TEXTURE_MIN_FILTER, g.TEXTURE_MAG_FILTER]) g.texParameteri(g.TEXTURE_2D, k, g.NEAREST)
  g.viewport(0, 0, w, h)
  return f => {
    g.pixelStorei(g.UNPACK_ROW_LENGTH, f.stride)
    g.texSubImage2D(g.TEXTURE_2D, 0, 0, 0, w, h, g.RGBA, g.UNSIGNED_BYTE, new Uint8Array(f.px))
    g.drawArrays(g.TRIANGLE_STRIP, 0, 4)
  }
}

/** Pictures the screen can show each second. Drawing more only wastes power. */
const refresh = () => new Promise(done => {
  const at = []
  const tick = t => { at.push(t); if (at.length < 12) requestAnimationFrame(tick); else { const d = at.slice(1).map((x, i) => x - at[i]).sort((a, b) => a - b); done(Math.min(240, Math.max(30, 1000 / d[5]))) } }
  requestAnimationFrame(tick)
})

/**
 * Call from a click, so the browser allows sound. Ends with the demo, or on Esc, and answers with a line of statistics.
 * `onstart` gets { toggle, stop, full, mute }; `onpause(paused)`, `onmute(muted)` and `ontime(seconds)` report back.
 */
export async function play({ canvas, frame = canvas, w, h, volume = 1, workers = 0, onstart, onpause, onmute, ontime }) {
  const smooth = w > 800 ? 1 : 0
  const ctx = new AudioContext({ sampleRate: 44100 })
  const [[mod, data], hertz] = await Promise.all([files(), refresh()]), show = screen(canvas, w, h)
  const count = workers || Math.max(1, Math.min(10, (navigator.hardwareConcurrency || 4) - 2))
  const team = Array.from({ length: count }, () => new Worker(new URL('worker.js', import.meta.url))), all = [...team]
  let stop, fail
  const over = new Promise((a, b) => { stop = a; fail = b })
  over.catch(() => {})
  const ask = (k, m) => new Promise(a => {
    k.onmessage = ({ data }) => data.error ? fail(Error(data.error)) : a(data)
    k.onerror = x => fail(Error(x.message))
    k.postMessage(m)
  })
  const stats = play.stats = { shown: 0, made: 0, late: 0, ms: 0, slowest: 0, workers: count, w, h }
  const gain = ctx.createGain()
  gain.gain.value = volume
  gain.connect(ctx.destination)
  let muted = false
  const toggle = () => ctx.state === 'running' ? ctx.suspend() : ctx.resume()
  const mute = () => { muted = !muted; gain.gain.value = muted ? 0 : volume; onmute?.(muted) }
  const full = () => document.fullscreenElement ? document.exitFullscreen() : frame.requestFullscreen?.().catch(() => {})
  // The picture stops when the tab is hidden, so the music waits too.
  const hide = () => { if (document.hidden) ctx.suspend() }
  const keys = x => {
    if (x.metaKey || x.ctrlKey || x.altKey) return
    // A focused button handles its own space bar.
    if (x.key === ' ' && x.target.closest?.('button, a, select, summary')) return
    if (x.key === 'Escape') stop()
    else if (x.key === ' ') { toggle(); x.preventDefault() }
    else if (x.key === 'f') full()
    else if (x.key === 'm') mute()
  }
  try {
    const mixer = new Worker(new URL('worker.js', import.meta.url)); all.push(mixer)
    const [tune] = await Promise.race([over, Promise.all([ask(mixer, { mod, data, music: SECONDS }), ...team.map(k => ask(k, { mod, data, w, h, smooth }))])])
    mixer.terminate()
    const buf = ctx.createBuffer(2, tune.l.length, 44100)
    buf.copyToChannel(tune.l, 0); buf.copyToChannel(tune.r, 1)
    const node = ctx.createBufferSource()
    node.buffer = buf; node.connect(gain)

    const times = [], ready = [], spare = []
    let ended = Infinity, next = 0, pace = TICKS / hertz, begin = 0, first = 0
    const now = () => (ctx.currentTime - begin - (ctx.outputLatency || 0)) * TICKS
    const run = async k => {
      let seen = 0, mine = 0
      while (next < ended) {
        // Never draw far ahead: the memory for waiting pictures is not free.
        if (ready.length > count + 2) { await new Promise(a => setTimeout(a, 4)); continue }
        const wait = begin ? now() + (mine ? mine * TICKS / 1000 : 0) : 0
        next = Math.max(Math.round(next + pace), Math.round(wait))
        const time = next, skip = times.slice(seen)
        times.push(time); seen = times.length
        const f = await ask(k, { time, skip, px: spare.pop() })
        mine = mine ? mine * .8 + f.ms * .2 : f.ms
        pace = Math.max(TICKS / hertz, pace * .9 + .1 * mine / count * TICKS / 1000)
        stats.made++; stats.ms += f.ms
        if (!f.on) { ended = Math.min(ended, time); return }
        ready.push(f); ready.sort((a, b) => a.time - b.time); first++
      }
    }
    team.forEach(k => run(k).catch(fail))
    while (first < Math.min(count, 4) && ended === Infinity) await Promise.race([over, new Promise(a => setTimeout(a, 5))])
    onstart?.({ toggle, stop, full, mute })
    addEventListener('keydown', keys)
    document.addEventListener('visibilitychange', hide)
    canvas.addEventListener('click', toggle)
    await ctx.resume()
    begin = ctx.currentTime + .05
    node.start(begin)
    ctx.onstatechange = () => { if (!stats.done) onpause?.(ctx.state !== 'running') }
    stats.start = performance.now()
    let before = 0
    const tick = stamp => {
      if (stats.done) return
      if (ctx.state !== 'running') before = 0
      const t = now()
      let f
      while (ready.length && ready[0].time <= t) { if (f) { spare.push(f.px); stats.late++ } f = ready.shift() }
      if (f) {
        show(f); spare.push(f.px); stats.shown++
        if (before) stats.slowest = Math.max(stats.slowest, stamp - before)
        before = stamp
      }
      stats.at = t / TICKS
      ontime?.(Math.max(0, stats.at))
      if (t >= ended || t > SECONDS * TICKS) stop(); else requestAnimationFrame(tick)
    }
    requestAnimationFrame(tick)
    await over
  } finally {
    stats.done = performance.now()
    removeEventListener('keydown', keys)
    document.removeEventListener('visibilitychange', hide)
    canvas.removeEventListener('click', toggle)
    all.forEach(k => k.terminate())
    ctx.close()
    if (document.fullscreenElement) document.exitFullscreen()
  }
  const s = Math.max(.1, stats.at ?? 0)
  return `${stats.shown} pictures in ${s.toFixed(0)} s, ${(stats.shown / s).toFixed(0)} a second.`
}
