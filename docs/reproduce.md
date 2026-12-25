# Reproducing the release

Start from an extracted copy. The root contains `README.md`, `flowsmart/` and `evidence/`. Commands below assume **64-bit CPython 3.12**. The release was built on Windows with Python 3.12.3. No installation is needed for the browser replay. The queue engine, unit tests and release verification use the standard library.

## A quick first check

Run these before regenerating files. A checksum is a check on file contents, not a signature.

```sh
python scripts/check_release.py
python scripts/inventory.py --check
python -m unittest discover -s tests -v
python -m flowsmart smoke --workers 1
python -m flowsmart verify
python dashboard/check.py standard --rerun
```

The smoke test creates two new paired blocks in `.build/smoke`. Verification reconstructs all 300 demand digests and checks the 3,900 rows against the frozen inputs. The dashboard check validates the 100 displayed runs and re-simulates each sample. In Windows PowerShell use `py -3.12` in place of `python` if required.

## Rerun the queue experiments

```sh
python -m flowsmart standard --fresh --workers 1
python -m flowsmart verify --fresh
```

A fresh run writes to `.build/repeat-standard/`. The second command compares all non-timing values to the release with absolute tolerance 1e−8 and relative tolerance 1e−9. These commands also work on systems that block multiprocessing pipes. Two workers are the default.

| Command | What it does |
|---|---|
| `python -m flowsmart pilot` | Time 52 small runs, measure one Python allocation peak and estimate larger designs. |
| `python -m flowsmart tune` | Repeat the three-choice search and validation. Check the selected configuration against the frozen study. |
| `python -m flowsmart standard` | Resume missing blocks in the standard ledger. A complete bundled ledger results in zero new blocks. |
| `python -m flowsmart evaluate-frozen --fresh` | Equivalent to a fresh standard rerun unless a different suite is specified. |
| `python -m flowsmart full` | Generate a separate manifest on first use and run 23,400 simulations. This extension has no bundled outcomes. |
| `python -m flowsmart analyse` | Rebuild the standard metrics, tables, chart SVGs and editable results chapter. `figures` and `report` invoke the same pipeline. |
| `python -m flowsmart sensitivity` | Repeat 840 exploratory policy runs on a separate 60-tape set. |
| `python -m flowsmart replay` | Rebuild the viewer data and decision samples from the standard manifest. |
| `python scripts/forecast.py` | Regenerate forecasts and coverage from 1,000 separate tapes. |
| `python scripts/scenarios.py` | Regenerate conditional annual arithmetic. |

For the larger study use `--suite full` on verification and analysis. Running replay for a different suite replaces the viewer's data. Use a disposable copy for regenerated tables, timing logs or an experimental branch. A manifest is tied to exact source and configuration bytes. Keep an original checkout for comparison. The study checks the checkpoint's method list and code digest. If a power loss leaves a truncated last line, preserve the broken file and use a clean `--fresh` run. Do not remove a failing seed.

The initial pilot under load projected 6.75 minutes for standard and 40.53 minutes for full using two workers. The actual single-worker repeat took 176 seconds. Demand, hardware and contention change those times. Allow about 50 MB of raw ledger space for full, plus generated analyses and temporary files.

## Install the optional SUMO environment

Use a virtual environment. Leave room for installer downloads, the simulator and XML scratch files. Several GB of free space are advisable for the simulator checks. The original full workflow may require substantially more.

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe scripts/legacy.py quick
.\.venv\Scripts\python.exe scripts/vijay_followup.py
```

**Linux or macOS with compatible Python wheels**

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.lock
python scripts/legacy.py quick
python scripts/vijay_followup.py
```

On Windows keep using the virtual environment's Python executable for the commands below. No global simulator installation is required with compatible wheels. Linux and macOS simulator runs were not tested for this release.

## Historical and microscopic studies

```sh
python -m flowsmart.legacy
python scripts/legacy_stats.py
python scripts/legacy.py calibrate
python scripts/factors.py
python scripts/vijay_check.py
python scripts/vijay_followup.py
python scripts/vijay_actuated.py
python scripts/vijay_stats.py
python scripts/actuated_stats.py
python scripts/rollouts.py
```

The archived calculation and the statistics scripts check bundled data. The SUMO drivers write to new directories under `runs/` by default. Read the printed path, then pass it as `--input` to the corresponding statistics script to analyse a new run. `scripts/rollouts.py` reads the bundled decision observations. `scripts/factors.py` uses SUMO's emissionsDrivingCycle directly. Use a working copy because regenerating that file can change its platform line endings.

The [archive guide](archive.md) covers the 1,080-run historical suite and tuning. The six-case replay took about 84 seconds and the 10-run capacity check about 287 seconds on this machine. Extra-long sweeps are optional. `python -m flowsmart reproduce-baseline` and `python -m flowsmart calibrate` rebuild archive tables from the supplied records. For actual simulation use the explicit SUMO drivers above.

## Make shortcuts and printable files

If Make is installed, use `make setup` inside the virtual environment, then `make smoke`, `make reproduce-baseline`, `make calibrate`, `make tune`, `make evaluate-frozen`, `make analyse`, `make figures` or `make report`. The Make calibration and baseline targets run SUMO. The other targets use the queue workflow. Set `WORKERS=1` if needed. The Windows commands and all verification were run directly with Python. Hosted CI and Make were not run here.

The [study](../report/study.md) and [results](../evidence/standard/results.md) are editable Markdown. To regenerate the [blueprint](../report/blueprint.pdf) and [one-page brief](../report/executive-brief.pdf) for this release, install the separate optional renderer with `python -m pip install reportlab==4.4.10` and run `python scripts/briefs.py`. The script draws from the released tables and includes editorial descriptions specific to these results. Review them and check line wrapping after changing data or fonts.
