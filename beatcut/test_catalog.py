import numpy as np, catalog

def test_splits_at_cuts_and_tags():
    c = np.zeros((40, 7)); c[:, 0] = np.arange(40) / 8; c[:, 4] = 100
    c[20, 6] = 1; c[20:, 1] = 9; c[20:, 5] = .2; c[:20, 4] = 20
    a, b = catalog.shots({"x.mp4": c})
    assert "calm" in a["tags"] and "dark" in a["tags"] and "close-up" not in a["tags"]
    assert "action" in b["tags"] and "close-up" in b["tags"] and b["start"] == 2.5
