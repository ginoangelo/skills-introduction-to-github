# beatcut (prototype)

Song + folder of clips in, finished beat-aware edit out. This is the engine an app would sit on, not the app itself.

    pip install -r requirements.txt        # also needs ffmpeg
    python beatcut.py song.wav clips/ out/
    python beatcut.py song.wav clips/ out/ --like client_reference.mp4

Output: one video per look (`clean`, `effects`, `film70`, `vhs80`, `sketch`), plus `cutlist.csv` giving the reason for every cut, and `catalog.csv` listing every tagged shot.

| File | Job |
|---|---|
| `analyze.py` | Finds beats, song sections and the drop; measures motion, sharpness, faces and existing cuts in footage |
| `catalog.py` | Splits uploads into shots and tags them (calm, action, close-up, dark...) |
| `plan.py` | Decides cut timing and which moment goes where |
| `render.py` | Beat-driven effects: punch-in, shake, flash, RGB split, speed ramp, freeze |
| `looks.py` | 70s film, 80s VHS, pencil sketch |
| `reference.py` | Measures a reference video's pace and look. Copies no footage or music |

Known limits: assumes 4/4 time; beat accuracy is only tested on a synthetic track; no lip-sync or multicam;
face detection favours large, front-facing faces and misses others; `--like` knows three looks and misses the 70s look on dark footage.
Full-frame flashes happen at most once per bar, but that is not a certified photosensitivity check.
