import sys; sys.path.insert(0,"/home/user/lanzofocusjr/video")
import songedit as se, numpy as np
y=se.load(sys.argv[1],0,None); e=se.vocal_env(y); p=se.peaks(e)
for a,b in [tuple(map(float,s.split(":"))) for s in sys.argv[2:]]:
    print(f"{a}-{b}:", " ".join(f"{i*se.DT:.2f}" for i in p if a<=i*se.DT<=b))
