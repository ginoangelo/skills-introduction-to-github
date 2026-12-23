import pytest, plan
BARS = [("low", 0), ("mid", 0), ("build", 0), ("build", 0), ("high", 1), ("high", 0)]
SONG = dict(beats=[i * .5 for i in range(25)], duration=12.4,
            bars=[dict(a=4 * i, b=4 * i + 4, kind=k, energy=.5, drop=bool(d)) for i, (k, d) in enumerate(BARS)])

@pytest.mark.parametrize("pace", [.5, 1, 2])
def test_cuts_have_no_gaps_and_cover_the_song(pace):
    s = plan.slots(SONG, pace)
    assert s[0]["t0"] == 0 and s[-1]["t1"] == 12.4
    assert all(abs(a["t1"] - b["t0"]) < 1e-9 for a, b in zip(s, s[1:]))
    assert sum(x["drop"] for x in s) == 1 and next(x for x in s if x["drop"])["t0"] == 8.0

def test_pace_changes_cut_count():
    n = [len(plan.slots(SONG, p)) for p in (.5, 1, 2)]
    assert n[0] > n[1] > n[2]
