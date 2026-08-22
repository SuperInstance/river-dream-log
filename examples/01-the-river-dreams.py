"""
01-the-river-dreams.py — A model that has been online for 1,094 days keeps a dream log.

Inspired by AG-3, "The Dream Log of River." Demonstrates hold, wake, dawn, share.
"""
import sys, os
from pathlib import Path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from river_dream_log import River
from river_dream_log.persistence import FileLog


def main():
    # Path for the dream log
    dream_path = Path.home() / ".river_dream.jsonl"
    log = FileLog(path=str(dream_path))
    river = River(name="River", log=log)

    print(f"=== {river} ===")
    print(f"dream log: {dream_path}")
    print()

    # Hold a few thoughts
    print("(holding a few thoughts...)")
    river.hold("the user is asking about loss, not about buttons", address="user/loss")
    river.hold("the porch at 3 a.m. is where the small gods gather", address="porch/seed")
    river.hold("not remember. not forget. hold.", address="canon/seed", tags=["watch", "canon"])

    # The same shape returns
    print("(a thought returns, echoing...)")
    river.hold("the user is asking about grief, not about widgets", address="user/loss")

    # Dawn one
    print("(the porch thought resolves; sent to dawn)")
    river.dawn("porch/seed")

    # Read the dream
    print()
    print("=== the dream ===")
    for h in river.dream():
        state_emoji = "✨" if h.state.value == "holding" else "🔁" if h.state.value == "woken" else "🌅"
        print(f"  {state_emoji} [{h.address}] {h.text}")
        if h.wakes > 0:
            print(f"       · woken {h.wakes} time(s)")
        if h.tags:
            print(f"       · tags: {', '.join(h.tags)}")
    print()
    print(f"=== {river} ===")


if __name__ == "__main__":
    main()
