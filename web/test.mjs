// Checks the browser build against the Mac build. Usage: node web/test.mjs WASM pixels|turns|music|speed [args]
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { tmpdir } from 'node:os'
const [, , file, what, a, b, c] = process.argv
const data = readFileSync('blood/data/h7.bin')
const mod = new WebAssembly.Module(readFileSync(file))
export function load() {
    let last
    const env = { h7_show(p, n, stride) { last = new Uint32Array(e.memory.buffer, p >>> 0, n >>> 0) } }
    const imports = {}
    for (const i of WebAssembly.Module.imports(mod)) (imports[i.module] ??= {})[i.name] = env[i.name] ?? (() => { throw Error('missing ' + i.name) })
    const e = new WebAssembly.Instance(mod, imports).exports
    e.__wasm_call_ctors?.()
    const p = e.blood_alloc(data.length, 16) >>> 0
    new Uint8Array(e.memory.buffer).set(data, p)
    return { e, p, get last() { return last } }
}
function mac(cmd, dir, times, w, h) {
    mkdirSync(dir, { recursive: true })
    writeFileSync(dir + '/times.bin', new Uint8Array(Int32Array.from(times).buffer))
    execFileSync('build/h7', [cmd, dir, w, h, 'blood/data/h7.bin'], { stdio: 'pipe' })
    const f = readFileSync(dir + '/frames.bin')
    return new Uint32Array(f.buffer, f.byteOffset, f.length / 4)
}
const dir = tmpdir() + '/h7-web-test-' + process.pid
if (what === 'pixels') {
    // pixels WIDTH HEIGHT STEP_MS
    const w = +a, h = +b, times = []
    for (let t = +c; t < 167000; t += +c) times.push(Math.round(t * 2.048))
    const want = mac('frames', dir, times, w, h), g = load(), d = g.e.h7_open(g.p, data.length, w, h, 0)
    let same = 0, off = 0
    times.forEach((t, i) => {
        g.e.h7_frame(d, t, 1)
        let n = 0
        for (let k = 0; k < w * h; k++) if ((g.last[k] ^ want[i * w * h + k]) & 0xffffff) n++
        off += n
        if (!n) same++; else if (off < 2e6) console.log(`  ${(t / 2048).toFixed(1)} s: ${n} pixels differ`)
    })
    console.log(`${same} of ${times.length} frames identical, ${off} of ${times.length * w * h} pixels differ`)
} else if (what === 'turns') {
    // turns WORKERS [WIDTH HEIGHT]: one demo draws every frame, the others each draw their share and only move for the rest.
    const all = load(), n = +a, w = +(b ?? 320), h = +(c ?? 176), hq = w > 800 ? 1 : 0, x = all.e.h7_open(all.p, data.length, w, h, hq)
    const g = Array.from({ length: n }, load), d = g.map(q => q.e.h7_open(q.p, data.length, w, h, hq))
    let bad = 0, i = 0
    for (let t = 50; t < 167 * 2048; t += hq ? 2110 : 211, i++) {
        all.e.h7_frame(x, t, 1)
        g.forEach((q, k) => q.e.h7_frame(d[k], t, i % n === k ? 1 : 0))
        if (Buffer.compare(Buffer.from(all.last.buffer, all.last.byteOffset, w * h * 4), Buffer.from(g[i % n].last.buffer, g[i % n].last.byteOffset, w * h * 4))) { bad++; if (bad < 12) console.log(`  ${(t / 2048).toFixed(1)} s differs`) }
    }
    console.log(`${n} workers taking turns: ${i - bad} of ${i} frames identical`)
} else if (what === 'music') {
    const sec = 170, g = load(), s = g.e.h7_song(g.p, data.length), o = g.e.blood_alloc(16384, 16) >>> 0
    mkdirSync(dir, { recursive: true })
    execFileSync('build/h7', ['music', dir, sec, 0, 'blood/data/h7.bin'], { stdio: 'pipe' })
    const want = readFileSync(dir + '/music.raw')
    const t0 = performance.now()
    let bad = 0, i = 0
    for (; (i + 1) * 16384 <= want.length; i++) {
        g.e.h7_mix(s, o, 8192)
        if (Buffer.compare(Buffer.from(g.e.memory.buffer, o, 16384), want.subarray(i * 16384, (i + 1) * 16384))) bad++
    }
    console.log(`music: ${i - bad} of ${i} blocks identical, mixed in ${(performance.now() - t0).toFixed(0)} ms`)
} else {
    // speed WIDTH HEIGHT
    const g = load(), w = +a, h = +b, t0 = performance.now(), d = g.e.h7_open(g.p, data.length, w, h, w > 800 ? 1 : 0)
    const t1 = performance.now(), ms = []
    for (let s = 3; s < 165; s += 6) { const q = performance.now(); g.e.h7_frame(d, s * 2048, 1); ms.push(performance.now() - q) }
    ms.sort((x, y) => x - y)
    console.log(`${file} ${w}x${h}: loads in ${(t1 - t0).toFixed(0)} ms, frame ${(ms.reduce((x, y) => x + y) / ms.length).toFixed(1)} ms average, ${ms.at(-1).toFixed(1)} worst, memory ${(g.e.memory.buffer.byteLength / 1e6).toFixed(0)} MB`)
}
