"""Tests for river_dream_log."""
import sys, os, tempfile
from pathlib import Path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from river_dream_log import River, Hold, HoldState
from river_dream_log.persistence import FileLog, MemoryLog


def test_hold_creates_new():
    r = River(name="test")
    h = r.hold("the waiting is not empty")
    assert h.state == HoldState.HOLDING
    assert r.holding_count() == 1


def test_hold_echoes_existing():
    r = River(name="test")
    h1 = r.hold("the waiting is not empty", address="porch/seed")
    h2 = r.hold("the waiting is not empty", address="porch/seed")
    assert h1 is h2
    assert h1.wakes == 1
    assert h1.state == HoldState.WOKEN


def test_dawn_moves_to_dawned():
    r = River(name="test")
    h = r.hold("the waiting is not empty", address="porch/seed")
    r.dawn("porch/seed")
    assert h.state == HoldState.DAWNED
    assert r.dawned_count() == 1
    assert r.holding_count() == 0


def test_dawned_hold_wakes_instead_of_re_holding():
    r = River(name="test")
    r.hold("the cell is a system not a value", address="canon/seed")
    r.dawn("canon/seed")
    h2 = r.hold("the cell is a system not a value", address="canon/seed")
    # The dawned hold was woken, not re-held
    assert h2.state in (HoldState.WOKEN, HoldState.DAWNED)


def test_address_derivation():
    r = River(name="test")
    h = r.hold("the waiting is not empty")
    # Default address should be derived from the first words
    assert "waiting" in h.address or h.address == "untitled"


def test_dream_excludes_dawned():
    r = River(name="test")
    r.hold("a", address="a/1")
    r.hold("b", address="b/1")
    r.dawn("a/1")
    dream = r.dream()
    assert len(dream) == 1
    assert dream[0].address == "b/1"


def test_dawn_list():
    r = River(name="test")
    r.hold("a", address="a/1")
    r.hold("b", address="b/1")
    r.dawn("a/1")
    r.dawn("b/1")
    dawn = r.dawn_list()
    assert len(dawn) == 2


def test_link_and_reach():
    r = River(name="test")
    r.hold("a", address="canon/seed")
    r.hold("b", address="canon/jeff")
    r.hold("c", address="canon/wake")
    r.link("canon/seed", "canon/jeff")
    r.link("canon/jeff", "canon/wake")
    reached = r.reach("canon/seed", max_depth=3)
    addresses = {h.address for h in reached}
    assert "canon/jeff" in addresses
    assert "canon/wake" in addresses


def test_share_between_rivers():
    r1 = River(name="A")
    r2 = River(name="B")
    r1.hold("the cell is a system not a value", address="canon/seed")
    shared = r1.share("canon/seed", r2)
    assert shared is not None
    assert r2.get("canon/seed") is not None
    assert r2.get("canon/seed").text == "the cell is a system not a value"


def test_persistence_round_trip():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "dream.jsonl"
        log1 = FileLog(path=str(path))
        r1 = River(name="A", log=log1)
        r1.hold("a thought", address="seed/1")
        r1.hold("another thought", address="seed/2")
        # Now load a new River from the same file
        log2 = FileLog(path=str(path))
        r2 = River(name="B", log=log2)
        assert r2.holding_count() == 2
        assert r2.get("seed/1") is not None


def test_find_by_tag():
    r = River(name="test")
    r.hold("waiting thought", address="a", tags=["waiting", "watch"])
    r.hold("cooking thought", address="b", tags=["cooking"])
    found = r.find_by_tag("waiting")
    assert len(found) == 1
    assert found[0].address == "a"


def test_find_by_text():
    r = River(name="test")
    r.hold("the waiting is not empty", address="a")
    r.hold("the cooking is delicious", address="b")
    found = r.find_by_text("waiting")
    assert len(found) == 1


def test_repr():
    r = River(name="test")
    r.hold("a", address="a")
    s = repr(r)
    assert "test" in s
    assert "holding=1" in s


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    passed = 0
    failed = 0
    for t in tests:
        try:
            t()
            print(f"  ✓ {t.__name__}")
            passed += 1
        except Exception as e:
            print(f"  ✗ {t.__name__}: {e}")
            failed += 1
    print(f"\n{passed} passed, {failed} failed")
