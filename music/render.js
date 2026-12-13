#!/usr/bin/env node
// Render a project to MP4 (or still frames) with headless Chromium + ffmpeg.
//   node render.js projects/<name>                 full video -> output/<config.output>
//   node render.js projects/<name> --stills 2,7.4  PNG stills at those seconds -> output/stills/
//   node render.js projects/<name> --range 6 10    only seconds 6..10 (quick test clip)
// Options: --workers N (default 3)
//   node render.js projects/<name> --audio      redo only the audio of an existing render
//   node render.js projects/<name> --compress 25 make a ~25 MB HEVC copy of an existing render
//   node render.js projects/<name> --caption     write the TikTok caption (also done after every full render)
const http = require('http'), fs = require('fs'), path = require('path'), { spawn, execFileSync } = require('child_process');
const { chromium } = require('playwright');

const ROOT = __dirname;
const args = process.argv.slice(2);
const proj = args[0];
const opt = (k, d) => { const i = args.indexOf(k); return i < 0 ? d : args[i + 1]; };
const cfg = JSON.parse(fs.readFileSync(path.join(ROOT, proj, 'config.json')));
const an = JSON.parse(fs.readFileSync(path.join(ROOT, proj, 'analysis.json')));
const fps = an.fps, total = an.frames;
const outDir = path.join(ROOT, 'output'); fs.mkdirSync(outDir, { recursive: true });

const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.woff2': 'font/woff2', '.png': 'image/png', '.svg': 'image/svg+xml', '.jpg': 'image/jpeg', '.m4a': 'audio/mp4', '.mp3': 'audio/mpeg' };
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});

async function openPage(browser, port) {
  const page = await browser.newPage({ viewport: { width: 540, height: 960 } });
  page.on('pageerror', e => console.error('PAGE ERROR', e.message));
  page.on('console', m => { if (m.type() === 'error') console.error('console:', m.text()); });
  await page.goto(`http://127.0.0.1:${port}/template/index.html?project=../${proj}&mode=render`);
  await page.waitForFunction('window.ready === true', null, { timeout: 120000 });
  return page;
}

// Audio: fade in from silence, fade out to silence, then bring it up to TikTok music loudness
// (default -9 LUFS) with a limiter so peaks stay under -1 dBTP instead of clipping.
function muxAudio(videoInput, start, len, out) {
  const song = path.join(ROOT, proj, cfg.music);
  const fin = cfg.fadeIn ?? 0.8, fout = cfg.fadeOut ?? 1.0, target = cfg.loudness ?? -9;
  const fades = `afade=t=in:st=0:d=${fin},afade=t=out:st=${(len - fout).toFixed(3)}:d=${fout}`;
  const meas = require('child_process').spawnSync('ffmpeg', ['-hide_banner', '-ss', String(start), '-t', String(len), '-i', song,
    '-af', `${fades},ebur128`, '-f', 'null', '-'], { encoding: 'utf8' }).stderr;
  const m = [...meas.matchAll(/I:\s+(-?[\d.]+) LUFS/g)].pop();
  const gain = m ? target - parseFloat(m[1]) : 0;
  const af = `${fades},volume=${gain.toFixed(2)}dB,alimiter=limit=0.82:attack=3:release=60:level=disabled`;
  execFileSync('ffmpeg', ['-v', 'error', '-y', ...videoInput, '-ss', String(start), '-t', String(len), '-i', song,
    '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', af, '-c:a', 'aac', '-b:a', '256k', '-ar', '44100',
    '-movflags', '+faststart', '-shortest', out]);
  console.log(`audio: ${m ? m[1] : '?'} LUFS -> ${target} LUFS (gain ${gain.toFixed(1)} dB, limited at -1.7 dB)`);
}

// Shrink a finished render to about `mb` megabytes: two-pass HEVC (hvc1 tag so iPhone/TikTok play it),
// same resolution, fps and audio loudness.
function compress(src, mb) {
  const dur = parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src]).toString());
  const audioK = 192, videoK = Math.floor((mb * 0.94 * 8 * 1024 * 1024) / dur / 1000 - audioK);
  const out = src.replace(/\.mp4$/, `_${mb}mb.mp4`), log = path.join(outDir, `.x265_${path.basename(proj)}`);
  const base = ['-v', 'error', '-y', '-i', src, '-c:v', 'libx265', '-preset', 'slow', '-b:v', `${videoK}k`, '-pix_fmt', 'yuv420p'];
  execFileSync('ffmpeg', [...base, '-x265-params', `pass=1:stats=${log}:log-level=error`, '-an', '-f', 'null', '-']);
  execFileSync('ffmpeg', [...base, '-x265-params', `pass=2:stats=${log}:log-level=error`, '-map', '0:v', '-map', '0:a',
    '-tag:v', 'hvc1', '-c:a', 'aac', '-b:a', `${audioK}k`, '-movflags', '+faststart', out]);
  for (const f of fs.readdirSync(outDir)) if (f.startsWith(`.x265_${path.basename(proj)}`)) fs.unlinkSync(path.join(outDir, f));
  console.log(`compressed: ${out} (${(fs.statSync(out).size / 1048576).toFixed(1)} MB, video ${videoK} kbps)`);
}

// TikTok caption in the account's style; Unicode bold serif letters stay bold when pasted into TikTok.
function bold(str) {
  return [...str].map(ch => {
    const c = ch.codePointAt(0);
    if (c >= 65 && c <= 90) return String.fromCodePoint(0x1D400 + c - 65);
    if (c >= 97 && c <= 122) return String.fromCodePoint(0x1D41A + c - 97);
    if (c >= 48 && c <= 57) return String.fromCodePoint(0x1D7CE + c - 48);
    return ch;
  }).join('');
}
function writeCaption() {
  const song = (cfg.songName || cfg.title || '').toUpperCase();
  const tags = cfg.hashtags || ['#music', '#funk', '#phonk', '#phonk_music', '#brazilianphonk'];
  const B = cfg.captionBold ? bold : (x => x);  // plain text by default (user prefers normal font)
  const lines = [`PART ${cfg.part || 1} | ${B('Use Headset')} 🎧🔥 | ${B('Song Name:')} ${B(song)}`];
  if (cfg.artist && cfg.captionArtist !== false) lines.push(`${B('Artist:')} ${cfg.artist}`);
  lines.push('', tags.join(' '));
  const file = path.join(outDir, cfg.output.replace(/\.mp4$/, '_caption.txt'));
  fs.writeFileSync(file, lines.join('\n') + '\n');
  console.log(`caption: ${file}\n${lines.join('\n')}`);
}
const grab = async (page, f) => Buffer.from((await page.evaluate(f => window.renderFrame(f), f)).split(',')[1], 'base64');

(async () => {
  if (args.includes('--caption')) { writeCaption(); return; }
  if (args.includes('--compress')) { compress(path.join(outDir, cfg.output), +opt('--compress', cfg.maxSizeMB || 25)); return; }
  if (args.includes('--audio')) {
    const out = path.join(outDir, cfg.output), tmpv = out + '.video.mp4';
    fs.renameSync(out, tmpv);
    try { muxAudio(['-i', tmpv], cfg.musicStart || 0, total / fps, out); fs.unlinkSync(tmpv); }
    catch (e) { fs.renameSync(tmpv, out); throw e; }
    return;
  }
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const port = server.address().port;
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  try {
    if (args.includes('--stills')) {
      const page = await openPage(browser, port);
      const dir = path.join(outDir, 'stills'); fs.mkdirSync(dir, { recursive: true });
      for (const s of opt('--stills').split(',').map(Number)) {
        const t0 = Date.now(); const buf = await grab(page, Math.round(s * fps));
        fs.writeFileSync(path.join(dir, `${path.basename(proj)}_${s.toFixed(2)}.jpg`), buf);
        console.log(`still ${s}s (${Date.now() - t0} ms)`);
      }
      return;
    }
    let f0 = 0, f1 = total;
    if (args.includes('--range')) { const i = args.indexOf('--range'); f0 = Math.round(+args[i + 1] * fps); f1 = Math.min(total, Math.round(+args[i + 2] * fps)); }
    const workers = +opt('--workers', 3);
    const tmp = path.join(outDir, `.chunks_${path.basename(proj)}`); fs.rmSync(tmp, { recursive: true, force: true }); fs.mkdirSync(tmp);
    const per = Math.ceil((f1 - f0) / workers);
    let done = 0; const tStart = Date.now();
    const jobs = Array.from({ length: workers }, async (_, w) => {
      const a = f0 + w * per, b = Math.min(f1, a + per); if (a >= b) return null;
      const page = await openPage(browser, port);
      const file = path.join(tmp, `c${w}.mp4`);
      const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
        '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-maxrate', '45M', '-bufsize', '90M', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-r', String(fps), file], { stdio: ['pipe', 'inherit', 'inherit'] });
      for (let f = a; f < b; f++) {
        const buf = await grab(page, f);
        if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
        if (++done % 60 === 0) { const el = (Date.now() - tStart) / 1000; process.stdout.write(`\r${done}/${f1 - f0} frames, ${el.toFixed(0)}s elapsed, ~${(el / done * (f1 - f0 - done)).toFixed(0)}s left   `); }
      }
      ff.stdin.end(); await new Promise(r => ff.on('close', r)); await page.close();
      return file;
    });
    const files = (await Promise.all(jobs)).filter(Boolean);
    console.log();
    fs.writeFileSync(path.join(tmp, 'list.txt'), files.map(f => `file '${f}'`).join('\n'));
    const out = path.join(outDir, args.includes('--range') ? `test_${path.basename(proj)}.mp4` : cfg.output);
    muxAudio(['-f', 'concat', '-safe', '0', '-i', path.join(tmp, 'list.txt')], (cfg.musicStart || 0) + f0 / fps, (f1 - f0) / fps, out);
    fs.rmSync(tmp, { recursive: true, force: true });
    if (cfg.maxSizeMB && !args.includes('--range')) compress(out, cfg.maxSizeMB);
    if (!args.includes('--range')) writeCaption();
    console.log(`wrote ${out} in ${((Date.now() - tStart) / 1000).toFixed(0)}s`);
  } finally { await browser.close(); server.close(); }
})().catch(e => { console.error(e); process.exit(1); });
