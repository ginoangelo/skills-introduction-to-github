"""beatcut: song + folder of clips -> beat-aware edit.
usage: python beatcut.py SONG CLIPS_DIR OUT_DIR [--looks clean,effects,film70,vhs80,sketch] [--like REFERENCE]"""
import argparse, csv, json, os, subprocess, tempfile
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
import analyze, catalog, plan, reference, render

def prep(a):
    src, dst = a
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-t", "60", "-an", "-vf",
                    f"scale={render.W}:{render.H}:force_original_aspect_ratio=increase,crop={render.W}:{render.H},fps={render.FPS}",
                    "-c:v", "libx264", "-preset", "ultrafast", "-crf", "16", "-g", "1", "-pix_fmt", "yuv420p", dst], check=True)
    return os.path.basename(dst), analyze.clip(dst)

def job(a): render.render(*a[:4], look=a[4], fx=a[5]); return a[3]

def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument("song"); p.add_argument("clips"); p.add_argument("out")
    p.add_argument("--looks", default="clean,effects,film70,vhs80,sketch"); p.add_argument("--like", help="reference video whose pace and look to match"); a = p.parse_args(); pace = 1
    if a.like:
        m = reference.measure(a.like); r = reference.recipe(m); pace = r["pace"]; a.looks = "effects" if r["look"] == "none" else r["look"]
        print("reference:", m, "->", r)
    os.makedirs(a.out, exist_ok=True)
    files = [f for f in sorted(os.listdir(a.clips)) if f.lower().endswith((".mp4", ".mov", ".webm", ".ogv", ".mkv", ".m4v"))]
    with tempfile.TemporaryDirectory() as tmp, ProcessPoolExecutor(4, mp_context=multiprocessing.get_context("spawn")) as ex:
        clips = dict(ex.map(prep, [(f"{a.clips}/{f}", f"{tmp}/{os.path.splitext(f)[0]}.mp4") for f in files]))
        print(catalog.save(clips, f"{a.out}/catalog.csv"), "shots catalogued")
        song = analyze.song(a.song); edl = render.effects_for(plan.choose(song, clips, pace))
        json.dump(dict(song=song, cuts=edl), open(f"{a.out}/edit.json", "w"), indent=1)
        with open(f"{a.out}/cutlist.csv", "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["cut", "start", "end", "section", "clip", "clip_start", "effects", "why"])
            for i, s in enumerate(edl, 1): w.writerow([i, f"{s['t0']:.2f}", f"{s['t1']:.2f}", s["kind"], s["clip"], f"{s['src']:.2f}", "+".join(s["fx"]), s["why"]])
        print(f"{song['tempo']:.1f} BPM, {len(edl)} cuts,", " ".join(b["kind"] + ("*" if b["drop"] else "") for b in song["bars"]))
        for o in ex.map(job, [(edl, tmp, a.song, f"{a.out}/{l}.mp4", "none" if l in ("clean", "effects") else l, l != "clean") for l in a.looks.split(",")]): print(o)

if __name__ == "__main__": main()
