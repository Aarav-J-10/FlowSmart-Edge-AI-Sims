#!/usr/bin/env bash
# Reproduces every number in the FlowSmart Earth Prize blueprint and technical appendix (~5 min on 2 cores).
set -euo pipefail
pip install -r requirements.txt
cd src
python build_nets.py          # networks (left-hand traffic)
python experiments.py A B demand miss emis Aopt Bopt mix rob2 pattern   # all experiments -> src/results/raw_*.json
python analyse2.py            # final statistics -> src/results/summary_v2.json
# optional tuning (dev seeds 101-110): python tune.py; python tune_fixed.py A; python tune_fixed.py B; python tune_fixed_B_local.py 0; python tune_fixed_B_local.py 1
