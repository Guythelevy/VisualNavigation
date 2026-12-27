# Preliminary results and class demonstration

## What came from the course

The [original folder](https://drive.google.com/drive/folders/1UnJIRpjtdLXDm6mmHdGWE9yallkxSAam) included the following pairs. The table summarizes SRT records; a preliminary video smoke test is described below.

| DJI file stem | Parsed records | Last cue start | Relative altitude |
|---|---:|---:|---:|
| DJI_20260427152735_0019_D | 3,535 | 117.917 s | 49.7–49.9 m |
| DJI_20260609083433_0024_D | 4,153 | 138.526 s | 0–33.7 m |

Both contain relative and absolute altitude. The observed telemetry lacks measured camera bearing and pitch. The 24 mm focal field alone is insufficient to determine precise video intrinsics. Flight 0024 includes ascent and descent. Comparing these two flights directly is challenging due to scale change and unknown heading.

## Controlled video test

Run demo.py with the 0019 SRT. Use its first 15.5 seconds of horizontal displacement at 2 Hz to drive a virtual camera over a seeded textured plane. The query flight is translated by 2 m east and 1 m north, rotated 3°, darkened and lowered from 50 to 49 m. Both views use 45° pitch and 74° HFOV. Eight reference keyframes are searched exhaustively. The generator uses the course path to render both videos and create simulated labels. Inference receives the rendered query video and height only. This measures numerical consistency under favorable geometry and near-duplicate scenery.

| Measurement | Course-shaped simulation | Straight synthetic path |
|---|---:|---:|
| Accepted frames | 32/32 | 32/32 |
| Aircraft median error | 0.021 m | 0.020 m |
| Aircraft RMSE | 0.025 m | 0.025 m |
| View centre median error | 0.015 m | 0.011 m |
| View centre 95th percentile | 0.033 m | 0.020 m |
| Median / p95 compute | 47.6 / 74.7 ms | 45.3 / 61.1 ms |

Python 3.12, NumPy 2.3.5, OpenCV 5.1.0, two OpenCV threads. Timings exclude decoding, map loading and file output. At 30 fps the frame budget is 33.3 ms. These results support sampled processing on this small map. Full-rate performance remains unproven. A separate negative check accepted 0/16 independent noise images. That check is easier than rejecting similar-looking unmapped streets.

## Preliminary real-video smoke test

Built a map from flight 0019 (10-110 s, every 30th frame; 85 usable keyframes) and queried flight 0024 (10-130 s, every 30th frame). Inference received imagery and SRT relative altitude only, not query GPS.

With assumed 45-degree pitch, 74-degree horizontal FOV and reference bearing inferred from motion, 0 of 120 query frames were accepted. The output coordinates were blank for every rejection, so position error cannot be measured from this run.

This is a smoke test, not a calibrated validation: camera pitch, bearing and intrinsics were not measured, and shared visual coverage and altitude assumptions remain uncertain. The result does not establish a root cause or real-world accuracy or full-rate performance. A calibrated, synchronized held-out evaluation is still required.


## Required real experiment still pending

Use the designated test folder when available. Freeze parameters before scoring. Confirm overlap and synchronized clocks. Build the map from a different flight. Provide only height and imagery to inference. Retain rejected rows and compare estimated aircraft positions to SRT using horizontal Euclidean error. Report accepted/attempted, median, p95, RMSE, tail latency and longest outage. Check GNSS bias and time offset separately. Do not equate aircraft track error with centre error.

## Three-minute presentation

1. Draw the right triangle. Ask why a correct view centre could appear 50 m away from GPS.
2. Run the demo. Show that alt.csv has only two fields and pred.csv has two coordinate pairs.
3. Open demo.png. The line and dots should coincide. The crosses should lie ahead. Explain how RANSAC discounts inconsistent matches.
4. State the main limitation: the simulated scene agrees with the plane model. Show why a roof, slope or side-facing camera changes the answer and outline the held-out test.


## Additional independent-flight diagnostics (local)
GPS positions were used only offline for this diagnostic, not for visual inference. At integer seconds in reference 10-109 s and query 10-129 s, the nearest reference aircraft position to each query position was 1.4 / 23.9 / 61.0 / 74.8 m (min / median / p95 / max).
The map was built using reference GPS. Of 120 query seconds, 18 / 77 / 105 / 120 were within 10 / 25 / 50 / 100 m of a sampled reference aircraft position. Proximity is not proof of image-footprint overlap.
Relative altitude min / median / max was 49.7 / 49.8 / 49.9 m for reference and 12.8 / 31.3 / 33.3 m for query. These are relative to each flight's takeoff datum, not necessarily height above the same ground plane.

Camera pitch, yaw and intrinsics were not measured in the supplied telemetry. The closest aircraft pair (reference 37 s, query 81 s) appeared to show different views. A 10 s contact-sheet review suggested shared campus features but did not establish calibrated overlap.
An exploratory SIFT pair at reference 0 s / query 40 s used 960x540 images, 2,500 features, a 0.75 ratio and 3 px RANSAC: 23 tentative matches, 6 inliers. This is not a validated localization.
A 10-second grid search nominated reference 10 s / query 90 s; a separate BF SIFT check with 2,000 features and the same ratio and threshold yielded 32 tentative matches and 10 RANSAC inliers. Repetitive surfaces and weak support prevent treating this as a confirmed match.
The [diagnostic plot](trajectory-diagnostic.png) shows query GPS at output timestamps and no estimates. Acceptance: 0/120 (0%); median, p95 and RMSE are undefined, not zero. A comparison requires estimates.

## Real-flight validation update

Flight 0019 was split by frame index: reference 10-110 s at stride 60, offset 0; query at the same stride, offset 30 (about 1 s). The sets are disjoint but temporally adjacent, so this is an easy correlated intermediate check, not independent-flight validation. The SIFT map retained 43 reference frames; inference exhaustively considered the map, without query GPS. Query SRT supplied relative altitude only; GPS was used separately after prediction for scoring.

| Method | Coverage | Aircraft RMSE | Median | p95 | Median compute |
|---|---:|---:|---:|---:|---:|
| ORB | 50/50 (100%) | 1.811 m | 1.288 m | 3.832 m | 162 ms |
| SIFT | 50/50 (100%) | 1.624 m | 1.322 m | 3.190 m | 1040 ms |

[SIFT trajectory](results/same-sift.png) and [ORB trajectory](results/same-orb.png) compare estimated aircraft positions against SRT in local east/north coordinates. Green crosses are estimated view centres, not aircraft GPS. Errors are conditional on accepted frames and against non-survey-grade SRT GPS. Compute excludes decoding and file I/O; this exhaustive search is not real-time at video frame rate.

Implementation: `--feature sift` selects OpenCV SIFT with L2 matching; ORB uses Hamming. The map records its descriptor type and a mismatched query method is rejected. Frame offset enables the disjoint split. Ten unit tests passed, including synthetic geometry, rejection, frame offsets and feature selection. These tests do not prove independent-flight localization.

LightGlue was reviewed at https://github.com/cvg/LightGlue: it is a learned matcher with pretrained SIFT support, not a drop-in ORB extractor. It requires additional PyTorch/Kornia and model weights. It was not installed, integrated or benchmarked here; no performance claim is made. A valid comparison needs the same held-out frames, geometry checks and acceptance thresholds.

Reproduce with local MP4/SRT pairs and `pip install -r requirements.txt`:
`python real_experiment.py same REF.mp4 REF.srt REF.mp4 REF.srt OUT_SAME --feature sift`
`python real_experiment.py independent REF.mp4 REF.srt QUERY.mp4 QUERY.srt OUT_INDEPENDENT --feature sift`

Replace `sift` with `orb` for the baseline and use a separate output directory. `strip` writes time and relative altitude only; `run` receives the query video and that two-column file, while `score` reads query GPS after prediction. Replay requires the original videos and subtitles, which are not committed.

## Independent-flight SIFT trial

With flight 0019 as reference and 0024 as query, the exhaustive SIFT run accepted 0/120 frames (0% coverage). Query GPS was withheld from inference; only stripped relative altitude and video were supplied. RMSE and median are undefined, not zero. The [plot](results/independent-sift.png) shows SRT ground truth only and no visual estimates. The assumed 45-degree pitch, 74-degree HFOV, course-derived reference bearing and relative-altitude-as-AGL model are uncalibrated; proximity does not establish visual overlap. SIFT therefore did not fix this independent-flight case. Calibrated pose/intrinsics, a common terrain datum and verified overlapping imagery are needed before claiming a real-flight solution.