# Ex1 · Visual navigation from a mapped drone flight

Guy Levy

Python/OpenCV prototype for a short, previously mapped corridor. Each accepted frame gives two geographic estimates: the aircraft ground projection and the terrain point on the central viewing ray.

![Synthetic comparison](results/replay.png)

**Evidence so far:** A disjoint, temporally adjacent same-flight split accepted 50/50 queries: SIFT aircraft RMSE 1.624 m and median 1.322 m; ORB RMSE 1.811 m and median 1.288 m. This is intermediate validation, not independent-flight accuracy. The original independent-flight ORB trial accepted 0/120. See [the experiment report](EXPERIMENT.md) for full results, assumptions and reproducible commands, and [alternatives](REVIEW.md).**

Use `--feature sift` for SIFT/L2 matching; ORB/Hamming is the default. Use the same feature type for map construction and inference. The end-to-end same-flight and independent-flight commands are in the experiment report.

## Run in a fresh directory

Use Python 3.12. In Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest -v
python demo.py
```

On macOS/Linux activate with `source .venv/bin/activate`. The demo creates or replaces ref/query AVI and SRT files, map.npz, alt.csv, pred.csv and demo.png in the current directory. It needs no credentials, trained weights or drone data. For the course-derived trajectory use `python demo.py DJI_20260427152735_0019_D.SRT`. Use uppercase extensions as provided.

## Recorded flights

Download two geographically overlapping video/SRT pairs from the [course folder](https://drive.google.com/drive/folders/1UnJIRpjtdLXDm6mmHdGWE9yallkxSAam). Use the original constant-frame-rate files starting at SRT time zero. For the commands below, use reference and test as the respective stems. Set the actual pitch and horizontal field of view separately for each camera. The example angles are assumptions. Only use the default course-derived reference heading when the camera points along travel. Use e.g. `--yaw 80` for a known constant 80° bearing.

```sh
python nav.py build reference.SRT reference.MP4 --pitch 45 --hfov 74 --step 30
python nav.py strip test.SRT
python nav.py run test.MP4 --pitch 45 --hfov 74 --step 10 --k 6 --start 25 --end 85
python nav.py score test.SRT --plot comparison.png
```

The example window skips takeoff. Choose a valid positive-height interval with coverage in the map. Strip is a simulation harness run by the evaluator. For live data provide only a CSV headed t,h with increasing seconds and metres above terrain. The run command accepts no test SRT. Pass decoded BGR images and synchronized heights directly to locate() for streaming. Load the NPZ once as in run(). Each result is emitted immediately. A missing match returns None and writes empty coordinates with zero inliers. **Do not replace failures with GNSS.** Video stride controls sampling, not processing capacity. For a small map try --k equal to map size to isolate retrieval failures.

## Algorithm

1. Parse DJI subtitle timestamps and named latitude, longitude and rel_alt fields. Interpolate by time, rejecting gaps beyond 0.25 s from a sample. Approximate local east/north using longitude scaled by cosine latitude and latitude scaled by 111132 m per degree. Use relative altitude as AGL only on approximately flat land at launch elevation.
2. Resize to 640 px wide, extract up to 1,200 ORB descriptors and normalize a 24×14 grayscale thumbnail. For a pixel with centered coordinates divided by focal length (x,y), y down, let θ be the depression below horizontal. Assume square pixels, zero roll, negligible distortion and central principal point. Set f = width / (2 tan(HFOV/2)). Intersect the camera ray with the ground:

   D = sin θ + y cos θ

   (right, forward) = h (x, cos θ − y sin θ) / D

   Discard D ≤ 0.15. Rotate reference offsets clockwise from north into east/north and add the reference aircraft position. Without fixed yaw use a ±1 s track chord and skip displacements below 2 m. This approximation fails in sideways flight. Save world points, binary descriptors, thumbnails and origin.
3. Rank by thumbnail correlation. For each top candidate, match query ORB descriptors by Hamming distance and nearest/second-nearest ratio below 0.76. Fit a similarity M from query ground coordinates to reference world coordinates with OpenCV RANSAC. The flat-plane projection accounts for perspective before matching geometry. Rotation recovers query heading and fitted scale accommodates small height error. Require 12 inliers within 1.5 m, ≥40% support, scale 0.85–1.15 and a second singular value ≥3 m for centered inlier locations. These are starting thresholds, not calibrated confidence scores.
4. Pick the largest consensus. Apply M to (0,0) for the aircraft and to (0,h cot θ) for the view centre. Convert both to latitude/longitude. At 45° and 50 m the view centre is 50 m ahead. At 60° and 119 m it is about 68.7 m ahead. A 10° bearing error rotates a 50 m offset by about 8.7 m.
5. Score the aircraft against withheld GNSS by timestamp. Report coverage alongside conditional errors. For real centre accuracy use surveyed landmarks, a georeferenced orthophoto with manual correspondences, or calibrated pose and a terrain model.



## Independent real-flight diagnostic

Reference flight 0019 and query flight 0024 produced 0 accepted positions out of 120 sampled query frames (0%). No real-trajectory position error can be calculated from this run. Camera pose and intrinsics were not measured, and GPS proximity does not prove visual overlap. Exploratory SIFT inliers are not a verified match. See EXPERIMENT.md for assumptions and diagnostics.

The [diagnostic plot](trajectory-diagnostic.png) shows query GPS only; no estimated track is available, so it is not a trajectory comparison.

![Query GPS diagnostic; no estimated positions](trajectory-diagnostic.png)