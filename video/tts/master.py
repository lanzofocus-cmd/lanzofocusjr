"""Film-narrator mastering for a Kokoro voice track (free: ffmpeg only)."""
import subprocess

CHAIN = ("highpass=f=75,equalizer=f=150:t=q:w=1.0:g=2.5,equalizer=f=3200:t=q:w=1.2:g=2.0,"
         "equalizer=f=7800:t=q:w=2.0:g=-3.5,"                      # tame the digital sibilance
         "acompressor=threshold=-21dB:ratio=2.6:attack=10:release=140:makeup=3,"
         "aecho=0.8:0.35:38:0.10,"                                  # a hint of room, not a cathedral
         "loudnorm=I=-16:TP=-1.5:LRA=9")


def master(src, dst, bitrate="192k"):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", CHAIN, "-b:a", bitrate, dst], check=True)
