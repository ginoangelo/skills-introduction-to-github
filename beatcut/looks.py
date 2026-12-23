"""Whole-video looks. Each takes and returns a uint8 BGR frame."""
import cv2, numpy as np
rng = np.random.default_rng(7)
_c = {}

def _noise(h, w):
    """Unit noise from a small pool, flipped and shifted: looks random, costs almost nothing."""
    k = ("n", h, w)
    if k not in _c: _c[k] = rng.standard_normal((6, h + 64, w + 64)).astype(np.float32)
    y, x = rng.integers(64, size=2); v = _c[k][rng.integers(6), y:y + h, x:x + w]
    return v[::-1] if rng.random() < .5 else v[:, ::-1]

def _vig(h, w, s):
    k = (h, w, s)
    if k not in _c:
        y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]
        _c[k] = (1 - s * np.clip(x * x * .55 + y * y * .55, 0, 1) ** 1.5)[..., None].astype(np.float32)
    return _c[k]

def film70(f, n):
    """Faded warm stock: lifted blacks, halation, grain, gate weave, dust."""
    h, w = f.shape[:2]
    M = np.float32([[1.015, 0, 1.2 * np.sin(n * .7) + rng.normal(0, .4) - w * .0075], [0, 1.015, .9 * np.sin(n * .43) + rng.normal(0, .4) - h * .0075]])
    x = cv2.warpAffine(f, M, (w, h), borderMode=cv2.BORDER_REFLECT).astype(np.float32) / 255
    x = cv2.GaussianBlur(x, (0, 0), .8)
    g = x.mean(2, keepdims=True); x = g + (x - g) * .82
    x = x * np.float32([.70, .93, 1.08]) + np.float32([.075, .06, .085])
    hot = cv2.resize(cv2.GaussianBlur(cv2.resize(np.clip(g[..., 0] - .62, 0, 1), (w // 4, h // 4), interpolation=cv2.INTER_AREA), (0, 0), 3.5), (w, h))
    x += hot[..., None] * np.float32([.12, .35, 1.0])
    gr = cv2.resize(_noise(h * 2 // 3, w * 2 // 3), (w, h))
    x += gr[..., None] * .055 * (1.15 - g)
    x *= _vig(h, w, .5) * (1 + .025 * np.sin(n * 1.9) + rng.normal(0, .012))
    x = np.clip(x, 0, 1)
    for _ in range(rng.poisson(.7)):
        c = (int(rng.integers(w)), int(rng.integers(h)))
        cv2.ellipse(x, c, (int(rng.integers(1, 4)), int(rng.integers(1, 3))), float(rng.integers(180)), 0, 360, (.85, .9, .95), -1, cv2.LINE_AA)
    if n % 60 < 14: cv2.line(x, (int(w * .71 + np.sin(n)), 0), (int(w * .71 + np.sin(n)), h), (.55, .62, .66), 1)
    return (x * 255).astype(np.uint8)

def vhs80(f, n, hit=0.):
    """Real tape faults: soft luma, smeared late chroma, line jitter, tracking noise."""
    h, w = f.shape[:2]
    y = cv2.cvtColor(f, cv2.COLOR_BGR2YCrCb).astype(np.float32)
    L = cv2.GaussianBlur(cv2.resize(cv2.resize(y[..., 0], (w // 3, h // 2), interpolation=cv2.INTER_AREA), (w, h)), (0, 0), .6)
    L = L + 1.1 * (L - cv2.GaussianBlur(L, (0, 0), 3.2))
    C = cv2.resize(cv2.resize(y[..., 1:], (w // 14, h // 3), interpolation=cv2.INTER_AREA), (w, h))
    C = np.roll(C, 7, 1); C = (C - 128) * 1.45 + 128 + rng.normal(0, 5, (h, 1, 2))
    x = np.dstack([L * .92 + 12, C]).astype(np.float32)
    x[..., 0] += cv2.resize(9 * _noise(h // 2, w // 3), (w, h))
    sh = cv2.GaussianBlur(rng.normal(0, 2.2, (h, 1)).astype(np.float32), (1, 9), 0)[:, 0]
    sh += 14 * hit * np.sin(np.arange(h) / 23 + n)
    band = (n * 5) % (h * 3)
    if band < h: sh[band:band + 16] += rng.normal(0, 9, len(sh[band:band + 16])); x[band:band + 16, :, 0] += rng.normal(20, 45, x[band:band + 16, :, 0].shape)
    foot = h - 9; sh[foot:] += np.linspace(0, 55, 9) + rng.normal(0, 6, 9)
    X = (np.arange(w)[None] - sh[:, None]).astype(np.float32); Y = np.repeat(np.arange(h, dtype=np.float32)[:, None], w, 1)
    x = cv2.remap(np.clip(x, 0, 255), X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    x[1::2, :, 0] *= .88
    x = cv2.cvtColor(np.clip(x, 0, 255).astype(np.uint8), cv2.COLOR_YCrCb2BGR)
    s = n // 24
    for col, o, th in (((20, 20, 20), 2, 3), ((240, 240, 240), 0, 2)):
        cv2.putText(x, "PLAY", (int(w * .06) + o, int(h * .12) + o), cv2.FONT_HERSHEY_DUPLEX, h / 640, col, th, cv2.LINE_AA)
        cv2.putText(x, f"SP 0:00:{s:02d}", (int(w * .06) + o, int(h * .92) + o), cv2.FONT_HERSHEY_DUPLEX, h / 640, col, th, cv2.LINE_AA)
    return x

def _strokes(h, w, ang, seed):
    """Pencil-stroke texture: noise smeared along the hand's direction, so strokes vary and overlap."""
    k = ("st", h, w, ang, seed)
    if k not in _c:
        r = np.random.default_rng(seed); L = 31
        ker = np.zeros((L, L), np.float32); c = L // 2; dx, dy = np.cos(ang) * c, np.sin(ang) * c
        cv2.line(ker, (round(c - dx), round(c - dy)), (round(c + dx), round(c + dy)), 1., 1)
        x = cv2.filter2D(r.random((h, w)).astype(np.float32), -1, ker / ker.sum(), borderType=cv2.BORDER_REFLECT)
        _c[k] = np.clip((x - x.mean()) / (x.std() * 3.2) + .5, 0, 1)
    return _c[k]

def _wobble(h, w, seed):
    k = ("wb", h, w, seed)
    if k not in _c:
        r = np.random.default_rng(100 + seed); Y, X = np.mgrid[:h, :w].astype(np.float32)
        up = lambda a: cv2.resize(r.normal(0, a, (h // 34, w // 34)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
        a, b = up(1.3), up(1.3)
        _c[k] = (X + a, Y + b, X - b + 1.6, Y + a - 1.2, .955 - .02 * r.random((h, w)).astype(np.float32))
    return _c[k]

def sketch(f, n):
    """Hand-drawn pencil: double outlines over directional shading, redrawn 8 times a second."""
    h, w = f.shape[:2]; d = (n // 3) % 6
    g = cv2.GaussianBlur(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (0, 0), 1.0).astype(np.float32) / 255
    lo, hi = np.percentile(g[::6, ::6], (2, 97)); g = np.clip((g - lo) / max(hi - lo, .15), 0, 1)
    a, b = cv2.GaussianBlur(g, (0, 0), .9), cv2.GaussianBlur(g, (0, 0), 2.0)
    line = np.clip((b - a) * 13 - .28, 0, 1)               # dark side of real edges only; flat areas stay paper
    x1, y1, x2, y2, paper = _wobble(h, w, d)
    line = np.maximum(cv2.remap(line, x1, y1, 1), .5 * cv2.remap(line, x2, y2, 1))
    tone = cv2.GaussianBlur(g, (0, 0), 3)
    ink = np.zeros_like(g)
    for j, (ang, lim, dark) in enumerate(((-.95, .60, .50), (-.7, .36, .42), (.55, .17, .45))):
        depth = np.clip((lim - tone) / lim, 0, 1)
        ink = 1 - (1 - ink) * (1 - dark * np.clip((_strokes(h, w, ang, d * 3 + j) - .72 + .75 * depth) * 3.2, 0, 1) * np.minimum(depth * 5, 1))
    ink = 1 - (1 - ink) * (1 - np.clip(line * (.65 + .5 * _strokes(h, w, -.95, d * 3)), 0, 1) * .92)
    out = paper * (1 - .87 * ink)
    return (np.clip(out[..., None] * np.float32([.94, .985, 1.0]), 0, 1) * 255).astype(np.uint8)
