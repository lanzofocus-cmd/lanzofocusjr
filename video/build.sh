#!/usr/bin/env bash
# Usage: ./build.sh projects/<name>
# Renders <project>/scenes.py with <project>/timings.json, mixes <project>/voiceover.mp3 over the
# shared ducked music (assets/music.m4a) and writes output/<OUTPUT from scenes.py>.
set -euo pipefail
cd "$(dirname "$0")"
PROJ=${1:?usage: ./build.sh projects/<name>}
OUTNAME=$(python3 -c "import ast,sys;t=ast.parse(open('$PROJ/scenes.py').read());print([n.value.value for n in t.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='OUTPUT'][0])")
# optional MUSIC = "twofaced" | "vyzee" in scenes.py: a beat-cut track (tools_track.py) whose drop lands on the
# line marked drop=True in SPEC (or on frame 0 when no line is marked); scene cuts and pulses follow its beats.
MUSIC=$(python3 -c "import ast;t=ast.parse(open('$PROJ/scenes.py').read());print(([n.value.value for n in t.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='MUSIC']+[''])[0])")
FORMAT=$(python3 -c "import ast;t=ast.parse(open('$PROJ/scenes.py').read());print(([n.value.value for n in t.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='FORMAT']+[''])[0])")
if [ "$FORMAT" = "9:16" ]; then export LF_VERTICAL=1; fi
# optional MOTION = "<story>" in scenes.py: motion/<story>.js draws full frames into <project>/motion/frames
MOTION=$(python3 -c "import ast;t=ast.parse(open('$PROJ/scenes.py').read());print(([n.value.value for n in t.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='MOTION']+[''])[0])")
if [ -n "$MOTION" ] && [ -z "${AUDIO_ONLY:-}" ]; then
  python3 motion/prep.py "$PROJ"
  NODE_PATH=$(npm root -g) node motion/render.js "$PROJ" "$MOTION"
fi
mkdir -p output
TMP=$(mktemp -d)
MUVOL=0.6
if [ "$MUSIC" = "viral" ]; then   # the user's trending sound: its drop lands where line DROP_LINE takes over
  DROP=$(python3 -c "
import json,ast;t=ast.parse(open('$PROJ/scenes.py').read())
i=[n.value.value for n in t.body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='DROP_LINE'][0]
lead=([n.value.value for n in t.body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='DROP_LEAD']+[0.5])[0]
print(round(json.load(open('$PROJ/timings.json'))['segments'][i][0]-lead,3))")
  python3 tools_viral.py viral "$PROJ/timings.json" "$DROP" "$TMP/music.wav" "$TMP/beats.json"
  TRACK="$TMP/music.wav"; LOOP=""; FADEIN=0.02; MUVOL=0.4
elif [ -n "$MUSIC" ]; then
  DROP=$(python3 -c "
import sys,json,importlib.util as u;sys.path.insert(0,'.')
s=u.spec_from_file_location('s','$PROJ/scenes.py');m=u.module_from_spec(s);s.loader.exec_module(m)
i=[k for k,it in enumerate(m.SPEC) if len(it)>2 and isinstance(it[2],dict) and it[2].get('drop')]
i=[m.DROP_LINE] if hasattr(m,'DROP_LINE') else i
print(json.load(open('$PROJ/timings.json'))['segments'][i[0]][0] if i else -1)")
  # optional SILENCE = (first_line, last_line): music cuts to silence + heartbeat for those lines
  SIL=$(python3 -c "
import sys,json,importlib.util as u;sys.path.insert(0,'.')
s=u.spec_from_file_location('s','$PROJ/scenes.py');m=u.module_from_spec(s);s.loader.exec_module(m)
g=json.load(open('$PROJ/timings.json'))['segments']
a,b=getattr(m,'SILENCE',(None,None))
print(f'{g[a][0]-0.3:.2f},{g[b+1][0]-0.4:.2f}' if a is not None else '')")
  TRACKGEN=tools_track.py; [ "$MUSIC" = "score" ] && TRACKGEN=tools_score.py
  python3 $TRACKGEN "$MUSIC" "$PROJ/timings.json" "$DROP" "$TMP/music.wav" "$TMP/beats.json" $SIL
  TRACK="$TMP/music.wav"; LOOP=""; FADEIN=0.02
else
  TRACK=assets/music.m4a; LOOP="-stream_loop -1"; FADEIN=1.5
fi
# optional MUSIC_VOL = 0.4 in scenes.py: how loud the song sits under the voice
MUVOL=$(python3 -c "import ast;t=ast.parse(open('$PROJ/scenes.py').read());print(([n.value.value for n in t.body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='MUSIC_VOL']+[$MUVOL])[0])")
if [ -n "${AUDIO_ONLY:-}" ]; then   # AUDIO_ONLY=1 ./build.sh ...: keep the finished picture, remix only the sound
  ffmpeg -v error -y -i "output/$OUTNAME" -map 0:v -c copy "$TMP/silent.mp4"
else
python3 render.py "$PROJ/timings.json" "$TMP/silent.mp4" "$PROJ/scenes.py" "$TMP/beats.json" "$TMP/cuts.json"
fi
python3 tools_hookfx.py "$PROJ" "$TMP/hookfx.wav"
J="$PROJ/timings.json"
END=$(python3 -c "import json;print(json.load(open('$J'))['end'])")
INTRO_MS=$(python3 -c "import json;print(int(json.load(open('$J'))['intro']*1000))")
FADE=$(python3 -c "print($END-2.5)")
# The music levels here were set for voice files at about -29 LUFS. The user's own voice (tts/me.py) is saved much louder,
# so bring it to -26: still 3 dB more voice against the music than before ("a little louder"). Old files are untouched.
VOGAIN=$(ffmpeg -nostats -i "$PROJ/voiceover.mp3" -af ebur128 -f null - 2>&1 | awk '/^ +I:/{v=$2} END{print (v > -20) ? -26 - v : 0}')
ffmpeg -v error -y -i "$TMP/silent.mp4" -i "$PROJ/voiceover.mp3" $LOOP -i "$TRACK" -i "$TMP/hookfx.wav" -filter_complex "\
[1:a]volume=${VOGAIN}dB,adelay=$INTRO_MS|$INTRO_MS,aresample=44100,aformat=channel_layouts=stereo,apad,atrim=0:$END,asplit=2[vo][sc];\
[2:a]aresample=44100,aformat=channel_layouts=stereo,atrim=0:$END,volume=$MUVOL,afade=t=in:d=$FADEIN,afade=t=out:st=$FADE:d=2.5[mu];\
[mu][sc]sidechaincompress=threshold=0.04:ratio=2.5:attack=20:release=400[duck];\
[3:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.6,atrim=0:$END[hx];\
[vo][duck][hx]amix=inputs=3:normalize=0[a]" \
  -map "[a]" -t "$END" "$TMP/mix.wav"
NORM="loudnorm=I=-14:TP=-1.5:LRA=11"
if [ "$MUSIC" = "viral" ]; then   # one fixed gain + limiter, so the drop keeps its jump in loudness
  I=$(ffmpeg -nostats -i "$TMP/mix.wav" -af ebur128 -f null - 2>&1 | awk '/^ +I:/{v=$2} END{print v}')
  NORM="volume=$(python3 -c "print(-14-($I))")dB,alimiter=limit=0.84:level=false"
fi
ffmpeg -v error -y -i "$TMP/silent.mp4" -i "$TMP/mix.wav" -af "$NORM" -ar 44100 \
  -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -t "$END" -movflags +faststart "output/$OUTNAME"
rm -rf "$TMP"
echo "output/$OUTNAME"
