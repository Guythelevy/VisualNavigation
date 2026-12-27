"""Flat-ground visual localization. Coordinates are [east, north] in metres."""

import argparse, csv, re, time
from pathlib import Path
import cv2 as cv
import numpy as np

cv.setNumThreads(2)
def configure(method):
    global orb, bf
    if method == "orb":
        orb, norm = cv.ORB_create(nfeatures=1200), cv.NORM_HAMMING
    elif method == "sift":
        orb, norm = cv.SIFT_create(nfeatures=2000), cv.NORM_L2
    else:
        raise ValueError("Unknown feature method")
    bf = cv.BFMatcher(norm)


configure("orb")


def telemetry(file):
    rows = []
    for block in re.split(r"\n\s*\n", Path(file).read_text(encoding="utf-8-sig")):
        stamp = re.search(r"(\d+):(\d+):(\d+)[,.](\d{3})\s*-->", block)
        if not stamp:
            continue
        fields = dict(
            re.findall(r"(latitude|longitude|rel_alt):\s*([-+.\d]+)", block.lower())
        )
        rows.append(
            [
                np.dot(list(map(int, stamp.groups())), [3600, 60, 1, 0.001]),
                *[float(fields[k]) for k in ("latitude", "longitude", "rel_alt")],
            ]
        )
    a = np.array(rows)
    if len(a) < 2 or not np.isfinite(a).all() or min(np.diff(a[:, 0])) <= 0:
        raise ValueError("Invalid or missing SRT data")
    return a


def at(track, t):
    if (
        t < track[0, 0] - 0.05
        or t > track[-1, 0] + 0.05
        or np.min(abs(track[:, 0] - t)) > 0.25
    ):
        raise ValueError(f"Telemetry gap at {t:.3f}")
    return np.array([np.interp(t, track[:, 0], col) for col in track[:, 1:].T])


def scale(origin):
    return np.array([111132.0, 111320.0 * np.cos(np.deg2rad(origin[0]))])


def rotate(deg):
    c, s = np.cos(np.deg2rad(deg)), np.sin(np.deg2rad(deg))
    return np.array([[c, s], [-s, c]])


def ground(uv, h, pitch, hfov):
    # uv relative to optical centre in units of image width. v points down.
    x, y = (np.asarray(uv) * 2 * np.tan(np.deg2rad(hfov / 2))).T
    c, s = np.cos(np.deg2rad(pitch)), np.sin(np.deg2rad(pitch))
    down = s + y * c
    return (
        np.column_stack([x, c - y * s]) * h / np.maximum(down[:, None], 0.01),
        down > 0.15,
    )


def frames(a):
    cap = cv.VideoCapture(a.video)
    fps = cap.get(cv.CAP_PROP_FPS)
    if not fps > 0 or a.step < 1:
        raise ValueError("Check video, FPS and frame stride")
    i = 0
    while cap.grab():
        t = i / fps
        i += 1
        if t >= a.end:
            break
        if t < a.start or (i - 1 - getattr(a, "offset", 0)) % a.step:
            continue
        ok, im = cap.retrieve()
        if not ok:
            raise IOError("Decode failed")
        yield t, im
    cap.release()


def features(im, h, pitch, hfov):
    if h <= 0:
        raise ValueError("Use positive AGL height")
    H, W = im.shape[:2]
    g = cv.resize(
        cv.cvtColor(im, cv.COLOR_BGR2GRAY),
        (640, round(H * 640 / W)),
        interpolation=cv.INTER_AREA,
    )
    k, d = orb.detectAndCompute(g, None)
    if d is None or len(k) < 12:
        return None
    uv = (np.array([p.pt for p in k]) - np.array(g.shape[::-1]) / 2) / 640
    xy, valid = ground(uv, h, pitch, hfov)
    thumb = cv.resize(g, (24, 14), interpolation=cv.INTER_AREA).astype(float).ravel()
    thumb -= thumb.mean()
    return xy[valid], d[valid], thumb / (np.linalg.norm(thumb) + 1e-9)


def build(a):
    tr = telemetry(a.srt)
    origin = tr[0, 1:3]
    data = dict(origin=origin, feature=np.array(getattr(a, "feature", "orb")))
    thumbs = []
    for t, im in frames(a):
        lat, lon, h = at(tr, t)
        if h <= 0:
            continue
        f = features(im, h, a.pitch, a.hfov)
        if f is None or len(f[0]) < 12:
            continue
        xy, d, v = f
        pos = (([lat, lon] - origin) * scale(origin))[::-1]
        if a.yaw is None:
            delta = (
                at(tr, min(t + 1, tr[-1, 0]))[:2] - at(tr, max(t - 1, 0))[:2]
            ) * scale(origin)
            if np.linalg.norm(delta) < 2:
                continue
            yaw = np.degrees(np.arctan2(*delta[::-1]))
        else:
            yaw = a.yaw
        j = len(thumbs)
        data[f"p{j}"] = xy @ rotate(yaw).T + pos
        data[f"d{j}"] = d
        thumbs.append(v)
    if not thumbs:
        raise ValueError("No usable reference frames")
    np.savez_compressed(a.map, thumbs=thumbs, **data)
    print(len(thumbs), "keyframes")


def align(x, d, p, b):
    pairs = [m for m, n in bf.knnMatch(d, b, k=2) if m.distance < 0.76 * n.distance]
    if len(pairs) < 12:
        return
    src = np.float32([x[m.queryIdx] for m in pairs])
    dst = np.float32([p[m.trainIdx] for m in pairs])
    M, mask = cv.estimateAffinePartial2D(
        src, dst, method=cv.RANSAC, ransacReprojThreshold=1.5
    )
    if M is None or mask.sum() < 12 or mask.mean() < 0.4:
        return
    if not 0.85 < np.linalg.norm(M[:, 0]) < 1.15:
        return
    if (
        np.min(
            np.linalg.svd(
                src[mask.ravel() == 1] - src[mask.ravel() == 1].mean(0),
                compute_uv=False,
            )
        )
        < 3
    ):
        return
    return int(mask.sum()), M


def locate(db, im, h, pitch, hfov, k):
    if not (np.isfinite([h, pitch, hfov]).all() and h > 0 and 0 < pitch <= 90 and 0 < hfov < 180):
        return
    center, valid = ground([[0, 0]], h, pitch, hfov)
    if not valid[0]:
        return

    f = features(im, h, pitch, hfov)
    if f is None or len(f[0]) < 12:
        return
    x, d, v = f
    best = 0
    for j in np.argsort(-(db["thumbs"] @ v))[:k]:
        hit = align(x, d, db[f"p{j}"], db[f"d{j}"])
        if hit and hit[0] > best:
            best, M = hit
    if not best:
        return
    center = center[0]
    pos = M[:, 2]
    target = pos + M[:, :2] @ center
    return [
        *(db["origin"] + pos[::-1] / scale(db["origin"])),
        *(db["origin"] + target[::-1] / scale(db["origin"])),
        best,
    ]


def run(a):
    with np.load(a.map, allow_pickle=False) as z:
        db = dict(z)
    if str(db.get("feature", "orb")) != getattr(a, "feature", "orb"):
        raise ValueError("Map and query feature methods differ")
    alt = np.loadtxt(a.alt, delimiter=",", skiprows=1, ndmin=2)
    if alt.shape[1] != 2:
        raise ValueError("Expected t,h only")
    with open(a.out, "w", newline="") as out:
        w = csv.writer(out)
        w.writerow("t,lat,lon,center_lat,center_lon,inliers,ms".split(","))
        for t, im in frames(a):
            start = time.perf_counter()
            hit = locate(db, im, at(alt, t)[0], a.pitch, a.hfov, a.k)
            w.writerow(
                [t, *(hit or ["", "", "", "", 0]), 1000 * (time.perf_counter() - start)]
            )
            out.flush()


def score(a):
    tr = telemetry(a.srt)
    pred = np.genfromtxt(a.out, delimiter=",", skip_header=1, ndmin=2)
    truth = np.array([at(tr, t)[:2] for t in pred[:, 0]])
    err = np.linalg.norm((truth - pred[:, 1:3]) * scale(tr[0, 1:3]), axis=1)
    valid = err[np.isfinite(err)]
    print(
        "coverage",
        len(valid),
        "/",
        len(err),
        "median/p95 compute ms",
        np.percentile(pred[:, -1], [50, 95]),
    )
    if len(valid):
        print(
            "aircraft median/p95 m",
            np.percentile(valid, [50, 95]),
            "RMSE",
            np.sqrt(np.mean(valid**2)),
        )
    if a.plot:
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(7, 5), layout="constrained")
        for points, label, style in [
            (truth, "SRT aircraft", "-"),
            (pred[:, 1:3], "Visual aircraft", "."),
            (pred[:, 3:5], "Estimated view centre", "x"),
        ]:
            y, x = ((points - truth[0]) * scale(truth[0])).T
            ax.plot(x, y, style, label=label)
        ax.set(xlabel="East (m)", ylabel="North (m)", aspect="equal", title=a.title + f"\nCoverage {len(valid)}/{len(err)} | " + (f"RMSE {np.sqrt(np.mean(valid**2)):.1f} m | median {np.median(valid):.1f} m" if len(valid) else "RMSE/median N/A"))
        ax.legend(loc="center left", bbox_to_anchor=(1.05, 0.5))
        fig.savefig(a.plot, dpi=160)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ["build", "run", "score", "strip"]:
        p = sub.add_parser(name)
        if name != "run":
            p.add_argument("srt")
        if name in ["build", "run"]:
            p.add_argument("video")
            p.add_argument("--map", default="map.npz")
            for field, default in [
                ("start", 0),
                ("end", float("inf")),
                ("pitch", 45),
                ("hfov", 74),
            ]:
                p.add_argument("--" + field, type=float, default=default)
            p.add_argument("--step", type=int, default=30)
        p.add_argument("--offset", type=int, default=0)
        p.add_argument("--feature", choices=["orb", "sift"], default="orb")
        if name == "build":
            p.add_argument(
                "--yaw",
                type=float,
                help="Fixed camera bearing. Default assumes forward motion",
            )
        if name in ["strip", "run"]:
            p.add_argument("--alt", default="alt.csv")
        if name == "run":
            p.add_argument("--k", type=int, default=6)
        if name in ["run", "score"]:
            p.add_argument("--out", default="pred.csv")
        if name == "score":
            p.add_argument("--plot")
            p.add_argument("--title", default="Flight comparison")
    a = parser.parse_args()
    if a.cmd in ("build", "run"):
        configure(a.feature)
    if a.cmd == "strip":
        np.savetxt(
            a.alt, telemetry(a.srt)[:, [0, 3]], delimiter=",", header="t,h", comments=""
        )
    else:
        globals()[a.cmd](a)
