"""Sort uploaded footage into a searchable list of shots."""
import csv
import numpy as np

def shots(clips):
    allm = np.concatenate([c[:, 1] for c in clips.values()]); out = []
    for name, c in clips.items():
        edges = [0, *np.flatnonzero(c[:, 6]).tolist(), len(c)]
        for a, b in zip(edges, edges[1:]):
            w = c[a:b]
            if len(w) < 4: continue                        # under half a second: too short to use
            v = w[:, 1].mean(); m = float((allm < v).mean() + (allm == v).mean() / 2); dx = float(np.median(w[:, 2]))
            tags = ["calm" if m < .35 else "action" if m > .7 else "medium"]
            close = w[:, 5].max()
            if close > .01: tags.append("close-up" if close > .10 else "person")
            tags.append("dark" if w[:, 4].mean() < 50 else "bright" if w[:, 4].mean() > 140 else "normal light")
            if abs(dx) > .8: tags.append("moving right" if dx > 0 else "moving left")
            out.append(dict(clip=name, start=round(float(w[0, 0]), 2), end=round(float(w[-1, 0]), 2), motion=round(m, 2), tags=", ".join(tags)))
    return out

def save(clips, path):
    rows = shots(clips)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, ["clip", "start", "end", "motion", "tags"]); w.writeheader(); w.writerows(rows)
    return len(rows)
