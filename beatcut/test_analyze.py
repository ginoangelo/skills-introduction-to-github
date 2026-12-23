"""The detector never sees the song's true tempo or layout, so check it against them."""
import numpy as np, pytest, analyze, make_test_song as m

@pytest.fixture(scope="module")
def song(tmp_path_factory):
    p = str(tmp_path_factory.mktemp("s") / "song.wav"); m.main(p); return analyze.song(p)

def test_beats_within_one_and_a_half_frames(song):
    true = np.arange(0, song["duration"] + 1, m.B); b = np.array(song["beats"])
    err = [min(abs(true - x)) for x in b]
    assert np.median(err) < .03 and np.percentile(err, 95) < .0625, (np.median(err), max(err))

def test_drop_and_sections(song):
    drop = next(b for b in song["bars"] if b["drop"])
    assert abs(song["beats"][drop["a"]] - 8 * 4 * m.B) < .0625
    kinds = [b["kind"] for b in song["bars"]]
    assert kinds[6:14] == ["build"] * 2 + ["high"] * 6
