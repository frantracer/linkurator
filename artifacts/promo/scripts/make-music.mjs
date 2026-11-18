// Synthesizes the promo's background music (original, no samples) into assets/music.wav.
// Upbeat 120 BPM house-style track whose beats land on the film's scene cuts.
// Run: node scripts/make-music.mjs
import { writeFileSync } from "node:fs";

const SR = 44100;
const BEAT = 0.5; // 120 BPM
const STEP = BEAT / 4;
const BAR = BEAT * 4;
const OFFSET = 0.6; // bar lines at 0.6 + 2n s, so beats fall on the cuts (4.6, 13.6, 25.1, 29.1, 42.1...)
const LENGTH = 47.6;
const N = Math.ceil(LENGTH * SR);
const L = new Float64Array(N);
const R = new Float64Array(N);

// Arrangement, in film seconds.
const BUILD_1 = 2.6; // "¿Y si lo decidieras tú?"
const DROP_1 = 4.6; // logo reveal
const BREAK = 24.6; // "Sin algoritmos"
const BUILD_2 = 26.6;
const DROP_2 = 28.6; // "Comparte"
const END_HIT = 46.6; // final chord under the call to action

const section = (t) => {
  const e = 0.001;
  if (t < BUILD_1 - e) return "intro";
  if (t < DROP_1 - e) return "build";
  if (t < BREAK - e) return "full";
  if (t < BUILD_2 - e) return "break";
  if (t < DROP_2 - e) return "build";
  if (t < END_HIT - e) return "full";
  return "end";
};

const TAU = Math.PI * 2;
const midi = (n) => 440 * 2 ** ((n - 69) / 12);

const CHORDS = [
  { bass: 36, notes: [60, 64, 67, 72], lead: [[0, 76], [3, 79], [6, 84], [8, 79], [11, 76], [14, 79]] }, // C
  { bass: 43, notes: [59, 62, 67, 74], lead: [[0, 74], [3, 79], [6, 83], [8, 79], [11, 74], [14, 79]] }, // G
  { bass: 45, notes: [60, 64, 69, 72], lead: [[0, 76], [3, 81], [6, 84], [8, 81], [11, 76], [14, 81]] }, // Am
  { bass: 41, notes: [60, 65, 69, 72], lead: [[0, 77], [3, 81], [6, 84], [8, 81], [10, 79], [12, 77], [14, 79]] }, // F
];

let seed = 20261111;
const rand = () => {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 2 ** 32 - 0.5;
};

const add = (start, dur, pan, fn) => {
  const from = Math.max(0, Math.round(start * SR));
  const to = Math.min(N, Math.round((start + dur) * SR));
  const gl = Math.cos(((pan + 1) * Math.PI) / 4);
  const gr = Math.sin(((pan + 1) * Math.PI) / 4);
  for (let i = from; i < to; i++) {
    const v = fn(i / SR - start);
    L[i] += v * gl;
    R[i] += v * gr;
  }
};

const saw = (x, harmonics) => {
  let v = 0;
  for (let n = 1; n <= harmonics; n++) v += Math.sin(n * x) / n;
  return v;
};
const square = (x, harmonics) => {
  let v = 0;
  for (let n = 1; n <= harmonics; n += 2) v += Math.sin(n * x) / n;
  return v;
};

// Sidechain-style ducking keyed to the kick grid.
const pump = (t) => {
  if (section(t) !== "full") return 1;
  const pos = (((t - OFFSET) % BEAT) + BEAT) % BEAT;
  return 1 - 0.65 * Math.exp(-pos / 0.09);
};

const kick = (start, amp) => {
  add(start, 0.3, 0, (t) => {
    const phase = TAU * (48 * t + 160 * 0.025 * (1 - Math.exp(-t / 0.025)));
    const body = Math.exp(-t / 0.13) * Math.sin(phase);
    const click = Math.exp(-t / 0.003) * 0.5;
    return amp * Math.min(1, (0.3 - t) / 0.02) * (body + click);
  });
};

const noise = (start, dur, amp, pan, passes, envelope) => {
  const prev = new Array(passes).fill(0);
  add(start, dur, pan, (t) => {
    let v = rand();
    for (let p = 0; p < passes; p++) {
      const hp = v - prev[p];
      prev[p] = v;
      v = hp;
    }
    return amp * envelope(t) * v;
  });
};

const clap = (start, amp) => {
  [0, 0.011, 0.023].forEach((d) => noise(start + d, 0.03, amp * 0.7, 0.1, 1, (t) => Math.exp(-t / 0.008)));
  noise(start + 0.03, 0.22, amp, -0.1, 1, (t) => Math.exp(-t / 0.07));
};
const snare = (start, amp) => {
  noise(start, 0.14, amp, 0, 1, (t) => Math.exp(-t / 0.04));
  add(start, 0.1, 0, (t) => amp * 0.6 * Math.exp(-t / 0.03) * Math.sin(TAU * 190 * t));
};
const hat = (start, amp, open, pan) => noise(start, open ? 0.2 : 0.05, amp, pan, 2, (t) => Math.exp(-t / (open ? 0.06 : 0.012)));
const crash = (start, amp) => noise(start, 1.6, amp, 0, 2, (t) => Math.exp(-t / 0.45));
const riser = (start, dur, amp) => noise(start, dur, amp, 0, 2, (t) => (t / dur) ** 2.5);

const bass = (start, note, amp, dur) => {
  const f = midi(note);
  add(start, dur, 0, (t) => {
    const env = Math.min(1, t / 0.004) * Math.exp(-t / 0.16) * Math.min(1, (dur - t) / 0.015);
    const x = TAU * f * t;
    return amp * env * pump(start + t) * (saw(x, 7) * 0.7 + Math.sin(x * 0.5) * 0.6);
  });
};

const stab = (start, notes, amp) => {
  notes.forEach((note, i) => {
    [-1, 1].forEach((side) => {
      const f = midi(note) * 2 ** ((side * 7) / 1200);
      add(start, 0.35, side * 0.55, (t) => {
        const env = Math.min(1, t / 0.003) * Math.exp(-t / 0.085);
        return amp * env * saw(TAU * f * t + i, 9);
      });
    });
  });
};

const lead = (start, note, amp, bright) => {
  const f = midi(note);
  [
    [0, 1, -0.25],
    [BEAT * 0.75, 0.33, 0.6],
    [BEAT * 1.5, 0.13, -0.6],
  ].forEach(([delay, gain, pan]) => {
    add(start + delay, 0.6, pan, (t) => {
      const env = Math.min(1, t / 0.003) * Math.exp(-t / 0.11);
      const x = TAU * f * t;
      return amp * gain * env * (square(x, bright ? 9 : 3) + 0.4 * Math.sin(2 * x));
    });
  });
};

const pad = (start, dur, note, amp) => {
  [-1, 1].forEach((side) => {
    const f = midi(note) * 2 ** ((side * 6) / 1200);
    add(start, dur + 0.3, side * 0.6, (t) => {
      const env = Math.min(1, t / 0.25) * Math.min(1, Math.max(0, (dur + 0.3 - t) / 0.3));
      return amp * env * pump(start + t) * saw(TAU * f * t, 4);
    });
  });
};

const BARS = Math.ceil((END_HIT - OFFSET) / BAR);
for (let bar = -1; bar < BARS; bar++) {
  const t0 = OFFSET + bar * BAR;
  const chord = CHORDS[((bar % 4) + 4) % 4];
  const lift = t0 >= DROP_2 - 0.001; // second half: extra octave and brighter hats

  chord.notes.forEach((note) => pad(t0, BAR, note, 0.022));

  chord.lead.forEach(([step, note]) => {
    const t = t0 + step * STEP;
    const s = section(t);
    if (s === "end") return;
    const full = s === "full";
    lead(t, note, full ? 0.11 : 0.07, full);
    if (full && lift) lead(t, note + 12, 0.035, true);
  });

  for (let step = 0; step < 16; step++) {
    const t = t0 + step * STEP;
    const s = section(t);
    if (s === "end") continue;
    const inBeat = step % 4;

    if (s === "full") {
      if (inBeat === 0) kick(t, 0.9);
      if (step === 4 || step === 12) clap(t, 0.5);
      if (inBeat === 2) {
        hat(t, lift ? 0.26 : 0.2, true, 0.25);
        bass(t, chord.bass, 0.34, 0.2);
        stab(t, chord.notes, 0.028);
      } else {
        hat(t, inBeat === 0 ? 0.07 : 0.11, false, -0.25);
      }
      if (inBeat === 3) bass(t, chord.bass + 12, 0.2, 0.12);
      if (step === 15 && bar % 4 === 3) snare(t, 0.3);
    } else {
      // intro / break / build: pulsing bass, light hats, no kick
      if (step % 2 === 0) bass(t, chord.bass + 12, s === "break" ? 0.12 : 0.17, 0.2);
      if (inBeat === 2) hat(t, 0.1, false, 0.25);
      if (s === "build") {
        const progress = (t - (t < DROP_1 ? BUILD_1 : BUILD_2)) / BAR;
        if (progress >= 0.5 || step % 2 === 0) snare(t, 0.14 + 0.3 * progress);
      }
    }
  }
}

riser(BUILD_1, DROP_1 - BUILD_1, 0.28);
riser(BUILD_2, DROP_2 - BUILD_2, 0.28);
crash(DROP_1, 0.5);
crash(DROP_2, 0.5);
[8.1, 13.6, 19.1, 35.6, 42.1].forEach((t) => crash(t, 0.18)); // scene cuts

// Final hit: tonic chord rings out under the call to action.
kick(END_HIT, 0.9);
crash(END_HIT, 0.4);
stab(END_HIT, CHORDS[0].notes, 0.05);
CHORDS[0].notes.forEach((note) => pad(END_HIT, LENGTH - END_HIT, note, 0.05));
bass(END_HIT, CHORDS[0].bass, 0.4, 0.6);
lead(END_HIT, 84, 0.12, true);

// Master: soft clip, fades, normalize.
let peak = 0;
for (let i = 0; i < N; i++) {
  const t = i / SR;
  const fade = Math.min(1, t / 0.03) * Math.min(1, (LENGTH - t) / 0.9);
  L[i] = Math.tanh(L[i] * 1.5) * fade;
  R[i] = Math.tanh(R[i] * 1.5) * fade;
  peak = Math.max(peak, Math.abs(L[i]), Math.abs(R[i]));
}
const gain = 0.8 / peak;

const data = Buffer.alloc(N * 4);
for (let i = 0; i < N; i++) {
  data.writeInt16LE(Math.round(L[i] * gain * 32767), i * 4);
  data.writeInt16LE(Math.round(R[i] * gain * 32767), i * 4 + 2);
}
const header = Buffer.alloc(44);
header.write("RIFF", 0);
header.writeUInt32LE(36 + data.length, 4);
header.write("WAVEfmt ", 8);
header.writeUInt32LE(16, 16);
header.writeUInt16LE(1, 20);
header.writeUInt16LE(2, 22);
header.writeUInt32LE(SR, 24);
header.writeUInt32LE(SR * 4, 28);
header.writeUInt16LE(4, 32);
header.writeUInt16LE(16, 34);
header.write("data", 36);
header.writeUInt32LE(data.length, 40);

writeFileSync(new URL("../assets/music.wav", import.meta.url), Buffer.concat([header, data]));
console.log(`music.wav written: ${LENGTH}s, peak before normalize ${peak.toFixed(3)}`);
