"""Connect the dots: choose which moment goes where, and say why."""
import itertools
import numpy as np
PATTERN = dict(low=[4], mid=[2, 2], build=[2, 1, 1], high=[1, 1, 1, 1])
BURST = [.5, .5, .5, .5, 1, 1]

def slots(song, pace=1):
    """Cut points in beats, shaped by the song's sections, not one cut per beat."""
    beats = np.array(song["beats"]); at = lambda x: float(np.interp(x, range(len(beats)), beats))
    out = []; nb = nh = 0
    for bar in song["bars"]:
        k = bar["kind"]; n = bar["b"] - bar["a"]
        if k == "build": pat = [2, 1, 1] if nb == 0 else [1, 1, .5, .5, .5, .5]; nb += 1
        elif k == "high":
            pat = [2, 1, 1] if bar["drop"] else BURST if nh % 2 else PATTERN["high"]; nh += 1
        else: pat = PATTERN[k]
        if k != "build" and not bar["drop"]: pat = [min(4, max(.5, d * pace)) for d in pat]
        x = bar["a"]
        for d in itertools.cycle(pat):
            if x >= bar["b"]: break
            e = min(x + d, bar["b"])
            out.append(dict(t0=at(x), t1=at(e), kind=k, energy=bar["energy"], on_bar=x == bar["a"], drop=bar["drop"] and x == bar["a"]))
            x = e
    out[0]["t0"] = 0.; out[-1]["t1"] = song["duration"]
    return out

def choose(song, clips, pace=1):
    allm = np.concatenate([c[:, 1] for c in clips.values()]); rank = lambda v: float((allm < v).mean())
    alls = np.concatenate([c[:, 3] for c in clips.values()]); srank = lambda v: float((alls < v).mean())
    want = dict(low=.25, mid=.45, build=.65, high=.85)
    used = {k: [] for k in clips}; hist = []; prev_dx = 0.; edl = []
    for s in slots(song, pace):
        need = s["t1"] - s["t0"]; src_need = need * 1.35 + .1   # spare footage for speed ramps
        best = None
        for name, c in clips.items():
            for i in range(0, len(c), 2):
                a, b = c[i, 0], c[i, 0] + src_need
                if a < .15 or b > c[-1, 0] - .1: continue
                w = c[(c[:, 0] >= a) & (c[:, 0] <= b)]
                if len(w) < 2 or w[:, 6].any() or not 22 < w[:, 4].mean() < 235: continue
                overlap = sum(max(0, min(b, y) - max(a, x)) for x, y in used[name])
                m, dx = rank(w[:, 1].mean()), float(w[:3, 2].mean())
                parts = dict(energy=1.3 * (1 - abs(m - want[s["kind"]])), sharp=.4 * srank(w[:, 3].mean()),
                             face=.35 * (w[:, 5].max() > .01) * (1.5 if s["kind"] in ("low", "mid") or s["drop"] else 1),
                             flow=.3 if prev_dx * dx > .15 else 0.,
                             fresh=-.12 * len(used[name]) - (1.2 if name in hist[-1:] else .5 if name in hist[-3:] else 0) - 3 * overlap)
                if s["drop"]:                                   # hero shot: it freezes on frame one, so that must be sharp
                    parts["hero"] = 1.5 * srank(w[:2, 3].min()) + 1.2 * (w[:2, 5].min() > .01) - 1.5 * rank(w[:2, 1].max())
                sc = sum(parts.values())
                if best is None or sc > best[0]: best = (sc, name, a, m, parts, float(w[-3:, 2].mean()))
        if best is None: raise SystemExit("Not enough usable footage for this song. Add more or longer clips.")
        _, name, a, m, parts, prev_dx = best
        used[name].append((a, a + src_need)); hist.append(name)
        why = [f"{s['kind']} section wants {'calm' if want[s['kind']] < .4 else 'strong' if want[s['kind']] > .6 else 'medium'} movement; shot is {m:.0%} on the motion scale"]
        if s["drop"]: why = ["the drop: sharp, steady first frame to freeze on"]
        if parts["face"]: why.append("face visible")
        if parts["flow"]: why.append("movement continues from the previous shot")
        edl.append({**s, "clip": name, "src": float(a), "motion": round(m, 2), "why": "; ".join(why)})
    return edl
