"""Read a client's reference video: how fast does it cut, and what does it look like?
Only measurements leave this file. No frames, music or shots from the reference are reused.
The look test is a set of simple rules that knows three looks; anything else is reported as 'none'."""
import cv2, numpy as np

def measure(path, seconds=90):
    cap = cv2.VideoCapture(path); fps = cap.get(cv2.CAP_PROP_FPS) or 24
    ph = None; cuts = [0]; F = []; i = 0
    while i < seconds * fps:
        ok, f = cap.read()
        if not ok: break
        s = cv2.resize(f, (240, 135), interpolation=cv2.INTER_AREA)
        h = cv2.calcHist([s], [0, 1, 2], None, [8] * 3, [0, 256] * 3); h /= h.sum()
        if ph is not None and cv2.compareHist(ph, h, cv2.HISTCMP_BHATTACHARYYA) > .38 and i - cuts[-1] >= 4: cuts.append(i)
        ph = h
        if i % 12 == 0:
            y = cv2.cvtColor(cv2.resize(f, (960, 540)), cv2.COLOR_BGR2YCrCb).astype(np.float32); L = y[..., 0]
            b, g, r = [s[..., k].astype(float).mean() for k in range(3)]
            hsv = cv2.cvtColor(s, cv2.COLOR_BGR2HSV)
            F.append(dict(sat=hsv[..., 1].mean() / 255, bright=L.mean() / 255, warm=(r - b) / (r + b + 1),
                          black=np.percentile(L, 1) / 255,
                          lines=np.abs(L[1:-1] - (L[:-2] + L[2:]) / 2).mean() / (np.abs(L[:, 1:-1] - (L[:, :-2] + L[:, 2:]) / 2).mean() + .1)))
        i += 1
    d = np.diff(cuts + [i]) / fps
    med = {k: float(np.median([x[k] for x in F])) for k in F[0]}
    med["drawn"] = float(np.mean([x["sat"] < .12 and x["bright"] > .5 for x in F]))
    return dict(shots=len(d), typical_shot=round(float(np.median(d)), 2), **{k: round(v, 3) for k, v in med.items()})

def recipe(m):
    look = "sketch" if m["drawn"] > .25 else "vhs80" if m["lines"] > 1.6 else "film70" if m["warm"] > .16 and m["black"] > .045 else "none"
    pace = .5 if m["typical_shot"] < .45 else 1 if m["typical_shot"] < 1.4 else 2
    return dict(look=look, pace=pace)
