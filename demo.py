"""Render independent reference and query clips using a textured plane."""

import subprocess, sys
import numpy as np
import cv2 as cv
from nav import rotate, scale, telemetry, at
from pathlib import Path

origin = np.array([32.0, 35.0])
rng = np.random.default_rng(7)
texture = cv.GaussianBlur(rng.integers(0, 256, (3000, 3000), np.uint8), (5, 5), 1)
for i in range(9000):
    cv.circle(
        texture,
        tuple(rng.integers(0, 3000, 2).tolist()),
        int(rng.integers(2, 17)),
        int(rng.integers(0, 255)),
        -1,
    )


def render(name, positions, angle, h):
    video = cv.VideoWriter(name + ".avi", cv.VideoWriter_fourcc(*"MJPG"), 2, (640, 360))
    assert video.isOpened()
    corners = np.float32([[0, 0], [639, 0], [639, 359], [0, 359]])
    f = 320 / np.tan(np.deg2rad(37))
    u, v = (corners - [320, 180]).T
    local = np.c_[np.sqrt(2) * u / (f + v), (f - v) / (f + v)] * h
    labels = []
    with open(name + ".srt", "w") as out:
        for i, pos in enumerate(positions):
            src = np.float32(1500 + (local @ rotate(angle).T + pos) * [5, -5])
            mat = cv.getPerspectiveTransform(src, corners)
            im = cv.warpPerspective(texture, mat, (640, 360))
            if name == "query":
                im = cv.convertScaleAbs(im, alpha=0.88, beta=18)
            video.write(cv.cvtColor(im, cv.COLOR_GRAY2BGR))
            lat, lon = origin + pos[::-1] / scale(origin)

            def stamp(j):
                return f"00:00:{j//2:02d},{(j%2)*500:03d}"

            print(
                f"{i+1}\n{stamp(i)} --> {stamp(i+1)}\n[latitude: {lat}] [longitude: {lon}] [rel_alt: {h} abs_alt: 740]\n",
                file=out,
            )
            labels.append(pos + rotate(angle) @ np.array([0, h]))
    video.release()
    return np.array(labels)


def cli(*args):
    subprocess.run(
        [sys.executable, str(Path(__file__).with_name("nav.py")), *args], check=True
    )


if __name__ == "__main__":
    path = np.c_[np.zeros(32), np.arange(32) * 2.0]
    if len(sys.argv) > 1:
        tr = telemetry(sys.argv[1])
        path = np.array(
            [
                (at(tr, t)[:2] - tr[0, 1:3]) * scale(tr[0, 1:3])
                for t in np.arange(32) / 2
            ]
        )[:, ::-1]
    render("ref", path, 0, 50)
    truth = render("query", path + [2, 1], 3, 49)
    cli("build", "ref.srt", "ref.avi", "--step", "4", "--yaw", "0")
    cli("strip", "query.srt")
    cli("run", "query.avi", "--step", "1", "--k", "8")
    cli(
        "score",
        "query.srt",
        "--plot",
        "demo.png",
        "--title",
        "Synthetic imagery | 45 degrees below horizontal",
    )
    a = np.genfromtxt("pred.csv", delimiter=",", skip_header=1)
    e = np.linalg.norm(((a[:, 3:5] - origin) * scale(origin))[:, ::-1] - truth, axis=1)
    print("view centre median/p95 m", np.nanpercentile(e, [50, 95]))
    assert np.isfinite(e).sum() >= 27 and np.nanmedian(e) < 1
