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
mkdir -p output
TMP=$(mktemp -d)
MUVOL=0.6
if [ "$MUSIC" = "viral" ]; then   # the user's trending sound, played from its start
  TRACK=assets/music_viral.m4a; LOOP=""; FADEIN=0.02; MUVOL=0.45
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
python3 render.py "$PROJ/timings.json" "$TMP/silent.mp4" "$PROJ/scenes.py" "$TMP/beats.json" "$TMP/cuts.json"
python3 tools_hookfx.py "$PROJ" "$TMP/hookfx.wav"
J="$PROJ/timings.json"
END=$(python3 -c "import json;print(json.load(open('$J'))['end'])")
INTRO_MS=$(python3 -c "import json;print(int(json.load(open('$J'))['intro']*1000))")
FADE=$(python3 -c "print($END-2.5)")
ffmpeg -v error -y -i "$TMP/silent.mp4" -i "$PROJ/voiceover.mp3" $LOOP -i "$TRACK" -i "$TMP/hookfx.wav" -filter_complex "\
[1:a]adelay=$INTRO_MS|$INTRO_MS,aresample=44100,aformat=channel_layouts=stereo,apad,atrim=0:$END,asplit=2[vo][sc];\
[2:a]aresample=44100,aformat=channel_layouts=stereo,atrim=0:$END,volume=$MUVOL,afade=t=in:d=$FADEIN,afade=t=out:st=$FADE:d=2.5[mu];\
[mu][sc]sidechaincompress=threshold=0.04:ratio=2.5:attack=20:release=400[duck];\
[3:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.6,atrim=0:$END[hx];\
[vo][duck][hx]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -t "$END" -movflags +faststart "output/$OUTNAME"
rm -rf "$TMP"
echo "output/$OUTNAME"
