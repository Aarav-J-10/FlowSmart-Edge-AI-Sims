"""Repeat the two-seed SUMO pilot on 30 fresh tapes without changing settings.

Fixed before running this follow-up

* use seeds 807201 through 807230, all four original methods and the same inputs
* primary contrast is paired percent change in trip CO2, V8 versus MPC
* secondary contrast is paired percent change in person delay for that same pair
* report t intervals over 30 changes, all failures and all four controller means
* if any run fails or loses trips, mark the suite incomplete and do not claim a win

This comparison was chosen after the pilot, and remains exploratory.
"""

import json
import sys

import vijay_check as study


if __name__ == "__main__":
    pilot = json.loads((study.ROOT / "evidence" / "vijay" / "config.json").read_bytes())
    for filename, expected in pilot["hashes"].items():
        if study.sha(study.ROOT / filename) != expected:
            raise SystemExit(f"Changed input since pilot: {filename}")
    study.SEEDS = tuple(range(807201, 807231))
    sys.exit(study.main())
