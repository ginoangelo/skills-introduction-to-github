"""Turn the plan into frames: cuts, beat-driven effects, then a look."""
import subprocess, cv2, numpy as np, looks
W, H, FPS = 960, 540, 24

def reveal(n, t, dur):
    """Ragged hand-torn wipe, used to move between live action and drawing."""
    Y, X = np.mgrid[:H, :W].astype(np.float32); r = np.random.default_rng(n // 3)
    e = cv2.resize(r.normal(0, 26, (24, 24)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    return np.clip(((X + Y * .5 + e) / (W + H * .5) < -.1 + 1.2 * t / dur).astype(np.float32), 0, 1)[..., None]

def effects_for(edl):
    """Effects budget: loud sections get hits, quiet ones stay clean, the drop gets the biggest move."""
    for i, s in enumerate(edl):
        nxt = edl[i + 1] if i + 1 < len(edl) else None; fx = []
        if s["drop"]: fx = ["freeze", "flash", "shake"]
        elif s["kind"] == "high":
            if s["on_bar"]: fx = ["punch", "flash"]
            elif s["t1"] - s["t0"] < .35: fx = ["rgb"]
            elif i % 2: fx = ["punch"]
        elif s["kind"] == "build": fx = ["ramp"]
        if nxt and nxt["drop"]: fx = ["ramp", "zoom"]
        s["fx"] = fx
    return edl

def render(edl, clipdir, audio, out, look="none", fx=True):
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", audio, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20" if look == "none" else "27", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    cv2.setNumThreads(1)                                    # looks already render in parallel
    caps = {}; rng = np.random.default_rng(3); total = round(edl[-1]["t1"] * FPS); k = 0
    drop = next((s["t0"] for s in edl if s["drop"]), None)
    cur = None
    for n in range(total):
        t = n / FPS
        while k + 1 < len(edl) and t >= edl[k + 1]["t0"] - .5 / FPS: k += 1
        s = edl[k]; F = s["fx"] if fx else []; u = max(0, t - s["t0"]); D = s["t1"] - s["t0"]; src = u
        if "freeze" in F: src = 0 if u < .32 else u - .32
        if "ramp" in F: src = D * 1.3 * (u / D) ** 1.7       # slow in, fast out
        cap = caps.setdefault(s["clip"], cv2.VideoCapture(f"{clipdir}/{s['clip']}"))
        idx = int(round((s["src"] + src) * cap.get(cv2.CAP_PROP_FPS)))
        if (s["clip"], idx) != cur:
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx); ok, fr = cap.read()
            if ok: frame, cur = fr, (s["clip"], idx)
        f = frame.copy(); z = 1.; ox = oy = 0.; hit = 0.
        if "punch" in F: z += .13 * np.exp(-u * 9)
        if "zoom" in F: z += .35 * (u / D) ** 3
        if "freeze" in F: z += .10 * min(u / .32, 1)
        if "shake" in F and u > .32: a = 13 * np.exp(-(u - .32) * 5); ox, oy = rng.normal(0, a, 2); z += .05
        if z > 1:
            M = np.float32([[z, 0, W / 2 * (1 - z) + ox], [0, z, H / 2 * (1 - z) + oy]])
            f = cv2.warpAffine(f, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        if "rgb" in F:
            hit = np.exp(-u * 10); o = int(16 * hit)
            if o: f = np.dstack([np.roll(f[..., 0], -o, 1), f[..., 1], np.roll(f[..., 2], o, 1)])
        if look == "film70": f = looks.film70(f, n)
        elif look == "vhs80": f = looks.vhs80(f, n, hit)
        elif look == "sketch":
            # Live action in the quiet half; the drawing takes over in the bar before the drop.
            t0 = (drop or 0) - 1.0
            if drop is None or t >= t0:
                sk = looks.sketch(f, n); m = reveal(n, t - t0, .9) if drop and t < t0 + .9 else 1.
                f = (sk * m + f * (1 - m)).astype(np.uint8)
        # One soft flash per loud bar at most: under 3 a second, for photosensitive viewers.
        if "flash" in F: f = cv2.addWeighted(f, 1, np.full_like(f, 255), (.55 if s["drop"] else .22) * np.exp(-u * 12), 0)
        ff.stdin.write(f.tobytes())
    ff.stdin.close()
    if ff.wait(): raise SystemExit("ffmpeg failed")
