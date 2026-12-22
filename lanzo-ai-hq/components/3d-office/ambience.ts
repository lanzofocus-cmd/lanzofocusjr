/**
 * Office ambience made in the browser with Web Audio (no audio files): a soft air-conditioning
 * hum, distant city traffic far below, and keyboard taps that get busier when more employees
 * are working. Starts only from a tap on the Sound button (browsers require that).
 */
type Ambience = { stop: () => void; setActivity: (working: number, night: number) => void };

function noiseBuffer(ctx: AudioContext, seconds: number, brown: boolean) {
  const len = Math.floor(ctx.sampleRate * seconds);
  const buf = ctx.createBuffer(1, len, ctx.sampleRate);
  const d = buf.getChannelData(0);
  let last = 0;
  for (let i = 0; i < len; i++) {
    const w = Math.random() * 2 - 1;
    if (brown) {
      last = (last + 0.02 * w) / 1.02;
      d[i] = last * 3.5;
    } else d[i] = w;
  }
  return buf;
}

export function startAmbience(): Ambience | null {
  const AC = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
  if (!AC) return null;
  const ctx = new AC();
  const master = ctx.createGain();
  master.gain.value = 0;
  master.gain.linearRampToValueAtTime(0.9, ctx.currentTime + 2);
  master.connect(ctx.destination);

  const loop = (buf: AudioBuffer, filter: BiquadFilterType, freq: number, gain: number) => {
    const src = ctx.createBufferSource();
    src.buffer = buf;
    src.loop = true;
    const f = ctx.createBiquadFilter();
    f.type = filter;
    f.frequency.value = freq;
    const g = ctx.createGain();
    g.gain.value = gain;
    src.connect(f).connect(g).connect(master);
    src.start();
    return g;
  };
  const brown = noiseBuffer(ctx, 6, true);
  const white = noiseBuffer(ctx, 2, false);
  loop(brown, "lowpass", 220, 0.22); // air conditioning
  const city = loop(brown, "bandpass", 650, 0.12); // traffic far below, through the glass

  let working = 1;
  let night = 0;
  let timer: ReturnType<typeof setTimeout> | null = null;
  const tap = (when: number) => {
    const src = ctx.createBufferSource();
    src.buffer = white;
    const f = ctx.createBiquadFilter();
    f.type = "bandpass";
    f.frequency.value = 2400 + Math.random() * 1800;
    f.Q.value = 4;
    const g = ctx.createGain();
    const v = 0.04 + Math.random() * 0.04;
    g.gain.setValueAtTime(0, when);
    g.gain.linearRampToValueAtTime(v, when + 0.002);
    g.gain.exponentialRampToValueAtTime(0.0001, when + 0.05);
    src.connect(f).connect(g).connect(master);
    src.start(when, Math.random() * 1.5, 0.06);
  };
  // Bursts of typing: busier with more employees working, quiet when nobody is.
  const schedule = () => {
    const t = ctx.currentTime + 0.05;
    if (working > 0) {
      const n = 3 + Math.floor(Math.random() * 10);
      let at = t;
      for (let i = 0; i < n; i++) {
        tap(at);
        at += 0.07 + Math.random() * 0.12;
      }
    }
    const gap = working > 0 ? (2.5 + Math.random() * 5) / Math.min(4, working) : 6;
    timer = setTimeout(schedule, gap * 1000);
  };
  schedule();

  return {
    stop: () => {
      if (timer) clearTimeout(timer);
      master.gain.linearRampToValueAtTime(0, ctx.currentTime + 0.4);
      setTimeout(() => void ctx.close(), 500);
    },
    setActivity: (w, n) => {
      working = w;
      night = n;
      city.gain.linearRampToValueAtTime(0.12 * (1 - 0.6 * night), ctx.currentTime + 1);
    },
  };
}
