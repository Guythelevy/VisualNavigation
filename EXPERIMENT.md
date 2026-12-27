# Preliminary results and class demonstration

## What came from the course

The [original folder](https://drive.google.com/drive/folders/1UnJIRpjtdLXDm6mmHdGWE9yallkxSAam) included the following pairs. The table summarizes SRT records; a preliminary video smoke test is described below.

| DJI file stem | Parsed records | Last cue start | Relative altitude |
|---|---:|---:|---:|
| DJI_20260427152735_0019_D | 3,535 | 117.917 s | 49.7–49.9 m |
| DJI_20260609083433_0024_D | 4,153 | 138.526 s | 0–33.7 m |

Both contain relative and absolute altitude. The observed telemetry lacks measured camera bearing and pitch. The 24 mm focal field alone is insufficient to determine precise video intrinsics. Flight 0024 includes ascent and descent. Comparing these two flights directly is challenging due to scale change and unknown heading.

## Controlled video test


| Measurement | Course-shaped simulation | Straight synthetic path |
|---|---:|---:|
| Accepted frames | 32/32 | 32/32 |
| Aircraft median error | 0.021 m | 0.020 m |
| Aircraft RMSE | 0.025 m | 0.025 m |
| View centre median error | 0.015 m | 0.011 m |
| View centre 95th percentile | 0.033 m | 0.020 m |
| Median / p95 compute | 47.6 / 74.7 ms | 45.3 / 61.1 ms |


## Preliminary real-video smoke test

Built a map from flight 0019 (10-110 s, every 30th frame; 85 usable keyframes) and queried flight 0024 (10-130 s, every 30th frame). Inference received imagery and SRT relative altitude only, not query GPS.

With assumed 45-degree pitch, 74-degree horizontal FOV and reference bearing inferred from motion, 0 of 120 query frames were accepted. The output coordinates were blank for every rejection, so position error cannot be measured from this run.

This is a smoke test, not a calibrated validation: camera pitch, bearing and intrinsics were not measured, and shared visual coverage and altitude assumptions remain uncertain. The result does not establish a root cause or real-world accuracy or full-rate performance. A calibrated, synchronized held-out evaluation is still required.


## Additional independent-flight diagnostics (local)
GPS positions were used only offline for this diagnostic, not for visual inference. At integer seconds in reference 10-109 s and query 10-129 s, the nearest reference aircraft position to each query position was 1.4 / 23.9 / 61.0 / 74.8 m (min / median / p95 / max).
The map was built using reference GPS. Of 120 query seconds, 18 / 77 / 105 / 120 were within 10 / 25 / 50 / 100 m of a sampled reference aircraft position. Proximity is not proof of image-footprint overlap.
Relative altitude min / median / max was 49.7 / 49.8 / 49.9 m for reference and 12.8 / 31.3 / 33.3 m for query. These are relative to each flight's takeoff datum, not necessarily height above the same ground plane.

Camera pitch, yaw and intrinsics were not measured in the supplied telemetry. The closest aircraft pair (reference 37 s, query 81 s) appeared to show different views. A 10 s contact-sheet review suggested shared campus features but did not establish calibrated overlap.
An exploratory SIFT pair at reference 0 s / query 40 s used 960x540 images, 2,500 features, a 0.75 ratio and 3 px RANSAC: 23 tentative matches, 6 inliers. This is not a validated localization.
A 10-second grid search nominated reference 10 s / query 90 s; a separate BF SIFT check with 2,000 features and the same ratio and threshold yielded 32 tentative matches and 10 RANSAC inliers. Repetitive surfaces and weak support prevent treating this as a confirmed match.
The [diagnostic plot](trajectory-diagnostic.png) shows query GPS at output timestamps and no estimates. Acceptance: 0/120 (0%); median, p95 and RMSE are undefined, not zero. A comparison requires estimates.



With flight 0019 as reference and 0024 as query, the exhaustive SIFT run accepted 0/120 frames (0% coverage). Query GPS was withheld from inference; only stripped relative altitude and video were supplied. RMSE and median are undefined, not zero. The [plot](results/independent-sift.png) shows SRT ground truth only and no visual estimates. The assumed 45-degree pitch, 74-degree HFOV, course-derived reference bearing and relative-altitude-as-AGL model are uncalibrated; proximity does not establish visual overlap. SIFT therefore did not fix this independent-flight case. Calibrated pose/intrinsics, a common terrain datum and verified overlapping imagery are needed before claiming a real-flight solution.
