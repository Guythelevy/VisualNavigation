"""Reproduce interleaved same-flight or independent-flight localization."""
import argparse
import subprocess
import sys
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("mode", choices=["same", "independent"])
p.add_argument("reference_video")
p.add_argument("reference_srt")
p.add_argument("query_video")
p.add_argument("query_srt")
p.add_argument("workdir")
p.add_argument("--feature", choices=["orb", "sift"], default="sift")
p.add_argument("--pitch", type=float, default=45)
p.add_argument("--hfov", type=float, default=74)
a = p.parse_args()
same_file = Path(a.reference_video).resolve() == Path(a.query_video).resolve()
if same_file != (a.mode == "same"): raise ValueError("Mode must match video identity")
out = Path(a.workdir)
out.mkdir(parents=True, exist_ok=True)
nav = Path(__file__).with_name("nav.py")
def call(*args): subprocess.run([sys.executable, str(nav), *map(str, args)], check=True)

# Reference-only GPS creates the map. Offsets are frame indices modulo step.
step = 60 if a.mode == "same" else 30
mapfile, altitude, pred, plot = (out / n for n in ("map.npz", "alt.csv", "pred.csv", "trajectory.png"))
common = ["--feature", a.feature, "--pitch", a.pitch, "--hfov", a.hfov]
call("build", a.reference_srt, a.reference_video, "--map", mapfile, "--start", 10, "--end", 110, "--step", step, "--offset", 0, *common)
call("strip", a.query_srt, "--alt", altitude)
offset = 30 if a.mode == "same" else 0
end = 110 if a.mode == "same" else 130
call("run", a.query_video, "--map", mapfile, "--alt", altitude, "--out", pred, "--start", 10, "--end", end, "--step", step, "--offset", offset, "--k", 100000, *common)
# Ground truth is read only after predictions have been written.
call("score", a.query_srt, "--out", pred, "--plot", plot, "--title", f"{a.mode} flight / {a.feature.upper()}")
