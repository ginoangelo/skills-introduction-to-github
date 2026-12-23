"""Listen to the song, watch the footage."""
import cv2, librosa, numpy as np

def align(y, sr, t, p, dur):
    """Trackers can lock onto off-beat hi-hats. Kick and bass say where the beat really is."""
    hop = 128
    S = np.abs(librosa.stft(y, n_fft=1024, hop_length=hop)); f = librosa.fft_frequencies(sr=sr, n_fft=1024)
    flux = lambda b: np.r_[0, np.maximum(0, np.diff(np.log1p(20 * S[b]), axis=1)).sum(0)]
    low, full = flux(f < 160), flux(f < 8000)
    score = lambda env, d: np.interp(t + d, np.arange(len(env)) * hop / sr, env).mean()
    half = max((0, p / 2, -p / 2), key=lambda d: max(score(low, d + e) for e in np.arange(-.04, .041, .01)) - (1e-6 if d else 0))
    fine = max(np.arange(-.06, .061, .005), key=lambda e: score(low, half + e) / (low.mean() + 1e-9) + score(full, half + e) / (full.mean() + 1e-9))
    t = t + half + fine
    while t[0] > p * .6: t = np.insert(t, 0, t[0] - p)
    return np.clip(t[(t > -.1) & (t < dur)], 0, None)

def steady(t, dur):
    """If most beats sit on one constant grid (a click track), use it everywhere, so quiet parts don't drift."""
    i = np.arange(len(t)); keep = np.ones(len(t), bool)
    for _ in range(8):
        p, o = np.polyfit(i[keep], t[keep], 1); r = np.abs(t - (o + p * i)); keep = r <= max(.02, np.quantile(r, .6))
    if (r < .035).mean() < .6: return t                    # live drummer: keep the tracked beats
    g = np.arange(o % p, dur, p)
    return np.insert(g, 0, 0.) if g[0] > .6 * p else g

def song(path):
    y, sr = librosa.load(path, sr=22050)
    hop = 256
    onset = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    tempo, beats = librosa.beat.beat_track(onset_envelope=onset, sr=sr, hop_length=hop, trim=False)
    tempo = float(np.atleast_1d(tempo)[0])
    t = librosa.frames_to_time(beats, sr=sr, hop_length=hop)
    dur = len(y) / sr
    # Extend the grid to both ends of the track (trackers often miss quiet intros).
    p = float(np.median(np.diff(t)))
    while t[0] - p > -.06: t = np.insert(t, 0, max(0, t[0] - p))
    while t[-1] + p < dur - .1: t = np.append(t, t[-1] + p)
    t = steady(align(y, sr, t, p, dur), dur)
    # Bar phase: chords usually change on the downbeat.
    ch = librosa.util.normalize(librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop), axis=0)
    fr = librosa.time_to_frames(t, sr=sr, hop_length=hop)
    per = np.array([ch[:, a:max(b, a + 1)].mean(1) for a, b in zip(fr[:-1], fr[1:])])
    change = np.r_[0, np.linalg.norm(np.diff(per, axis=0), axis=1)]
    phase = int(np.argmax([change[k::4].mean() for k in range(4)]))
    rms = librosa.feature.rms(y=y, hop_length=hop)[0]
    starts = list(range(phase, len(t) - 3, 4))
    if phase: starts = [0] + starts
    ends = starts[1:] + [len(t) - 1]
    e = np.array([rms[fr[a]:max(fr[b], fr[a] + 1)].mean() for a, b in zip(starts, ends)])
    n = (e - e.min()) / (np.ptp(e) + 1e-9)
    # The drop is the biggest lasting jump in loudness between neighbouring bars.
    jump = [n[i:i + 2].mean() - n[i - 2:i].mean() if 2 <= i < len(n) - 1 else -1 for i in range(len(n))]
    drop = int(np.argmax(jump))
    has_drop = jump[drop] > .3
    bars = []
    for i, (a, b) in enumerate(zip(starts, ends)):
        kind = "high" if n[i] > .62 else "low" if n[i] < .2 else "mid"
        if has_drop and drop - 2 <= i < drop: kind = "build"
        if has_drop and i == drop: kind = "high"
        bars.append(dict(a=a, b=b, energy=round(float(n[i]), 3), kind=kind, drop=bool(has_drop and i == drop)))
    return dict(beats=t.tolist(), tempo=tempo, bars=bars, duration=dur)

def clip(path, step=3):
    """Per-window motion, direction, sharpness, exposure, faces and existing cuts."""
    cap = cv2.VideoCapture(path); fps = cap.get(cv2.CAP_PROP_FPS)
    face = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml") \
        if hasattr(cv2, "CascadeClassifier") else None
    eye = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_eye.xml") if face is not None else None
    prev = ph = None; rows = []; i = 0; last_face = 0.
    while True:
        ok, f = cap.read()
        if not ok: break
        if i % step == 0:
            g = cv2.cvtColor(cv2.resize(f, (240, 135)), cv2.COLOR_BGR2GRAY)
            h = cv2.calcHist([g], [0], None, [32], [0, 256]); h /= h.sum()
            cut = ph is not None and cv2.compareHist(ph, h, cv2.HISTCMP_BHATTACHARYYA) > .32
            dx = mag = 0.
            if prev is not None and not cut:
                fl = cv2.calcOpticalFlowFarneback(prev, g, None, .5, 2, 13, 2, 5, 1.1, 0)
                dx, mag = float(np.median(fl[..., 0])), float(np.percentile(np.hypot(fl[..., 0], fl[..., 1]), 85))
            if face is not None and (len(rows) % 4 == 0):
                G = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (640, 360))
                fs = [(x, y, w, hh) for x, y, w, hh in face.detectMultiScale(G, 1.12, 8, minSize=(64, 64))
                      if len(eye.detectMultiScale(cv2.resize(G[y:y + hh * 3 // 5, x:x + w], None, fx=2, fy=2), 1.1, 6))]
                last_face = max([w * hh / (640 * 360) for _, _, w, hh in fs], default=0.)
            rows.append((i / fps, mag, dx, cv2.Laplacian(g, cv2.CV_64F).var(), g.mean(), last_face, float(cut)))
            prev, ph = g, h
        i += 1
    return np.array(rows)
