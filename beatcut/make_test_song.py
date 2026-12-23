"""Synthesise a royalty-free 80s-style test track: intro, verse, build, drop, outro."""
import sys
import numpy as np, soundfile as sf
SR, BPM = 44100, 112.0
B = 60 / BPM
SECTIONS = [("intro", 2), ("verse", 4), ("build", 2), ("drop", 6), ("outro", 2)]
CHORDS = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
rng = np.random.default_rng(1)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)

def saw(f, d):
    t = np.arange(int(d * SR)) / SR
    return sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 9)) * .5

def kick():
    t = np.arange(int(.28 * SR)) / SR
    return np.sin(2 * np.pi * (45 * t + 6 * (1 - np.exp(-t * 30)))) * np.exp(-t * 11)

def noise(d, decay):
    t = np.arange(int(d * SR)) / SR
    return rng.standard_normal(len(t)) * np.exp(-t * decay)

def main(path):
    bars = [s for s, n in SECTIONS for _ in range(n)]
    out = np.zeros(int((len(bars) * 4 * B + 1) * SR))
    def add(x, t, g):
        i = int(t * SR); x = x[:len(out) - i]; out[i:i + len(x)] += g * x
    for b, sec in enumerate(bars):
        t0, ch = b * 4 * B, CHORDS[b % 4]
        full = sec == "drop"
        for n in ch:                                   # pad
            p = saw(hz(n), 4 * B); env = np.minimum(1, np.arange(len(p)) / 4000)
            env = env * np.minimum(1, np.arange(len(p))[::-1] / 4000)
            add(p * env, t0, .05 if not full else .08)
        if sec != "intro" and sec != "outro":          # bass
            for e in range(8):
                p = saw(hz(ch[0] - 24), B / 2)
                add(p * np.exp(-np.arange(len(p)) / SR * 6), t0 + e * B / 2, .28 if full else .14)
        for q in range(4):
            if full or (sec == "verse" and q % 2 == 0): add(kick(), t0 + q * B, .8 if full else .4)
            if full or sec == "verse":
                if q % 2: add(noise(.2, 22), t0 + q * B, .35 if full else .13)
                add(noise(.05, 90), t0 + (q + .5) * B, .16 if full else .06)
        if sec == "build":                             # accelerating snare roll
            div = 2 if bars[b - 1] != "build" else 4
            for k in range(4 * div):
                add(noise(.1, 35), t0 + k * B / div, .08 + .1 * k / (4 * div))
        if full:                                       # lead
            for e in range(8):
                p = saw(hz(ch[[0, 1, 2, 1, 2, 0, 1, 2][e]] + 12), B / 2)
                add(p * np.exp(-np.arange(len(p)) / SR * 7), t0 + e * B / 2, .13)
    sf.write(path, np.tanh(out * .9) * .85, SR)

if __name__ == "__main__":
    main(sys.argv[1])
