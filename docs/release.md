# FlowSmart 8.0.0 · Research release

The package is a Git snapshot, ready to import into a repository. No remote was created. [Release commit](../release-commit.txt) gives the local source revision. [SHA256SUMS](../SHA256SUMS) covers the payload apart from the checksum file itself and the commit stamp added by Git during export.

## Provenance

The supplied ZIP contained 105 files and no Git history. They are preserved byte for byte under [archive/flowsmart-sim](../archive/flowsmart-sim/). The original dossier is an additional source document. [Inventory](../evidence/sources/inventory.csv) records sizes, content digests, roles and six duplicate files. It preserves negative and superseded evidence. Use the root commands for this version. The old README and shell script remain historical artefacts.

| Source or gate | Identifier |
|---|---|
| Supplied repository ZIP, SHA-256 | `182ecbf523d88b5e13f571420f774c3d887f96b0f56a895e32f3a2d1de20f61a` |
| Implementation brief, SHA-256 | `a7810ccebea1089b0b4a1ddce9cfd330241cb27461937296e9466401cb4258c4` |
| Archive and local protocol commit | `37672a9522bd6727bda9fce49f0d9923dcf74cfb` |
| Simulator and policy source commit | `5decea891b943c1544aa29d9210bf76e0d284ecf` |
| Development freeze commit | `5b269c60e2c8b6c2d4e832efcfb19b7d2e2c74f0` |

The implementation brief is represented by the scope, protocol and delivery notes. It is not needed to execute the repository. The source PDFs are retained as historical documentation. Review their personal names, supporting claims and permission to share before a public upload. The original MIT licence applies to the software. Third-party documentation and cited publications retain their own terms.

## Execution record

| Gate | Commands executed and output | Review point |
|---|---|---|
| Audit | `python scripts/inventory.py --zip <input>`, `python -m flowsmart.legacy`, `python scripts/legacy_stats.py` | [61 recomputed comparisons](../evidence/legacy/signed-rank.csv) plus seven extra contrasts and a [run audit](../evidence/legacy/audit.csv). Original observations are unavailable. |
| Environment and calibration | Clean Python 3.12.3 environment, [pins](../requirements.lock), `python scripts/legacy.py quick`, `python scripts/legacy.py calibrate`, `python scripts/factors.py` | Six original cases and ten historical capacity cases matched. [Environment](../evidence/legacy/rerun-environment.json). No fresh counts. |
| Policies and tuning | `python -m flowsmart pilot`, `python -m flowsmart tune` | [Pilot](../evidence/development/budget.json), [456 development rows](../evidence/development/search.csv), [312 validation rows](../evidence/development/validation.csv), [freeze](../evidence/development/freeze.json). |
| Evaluation | `python -m flowsmart standard`, `python -m flowsmart standard --workers 1 --fresh`, `python -m flowsmart verify --fresh` | 300 blocks, 3,900 valid rows. A [separate complete repeat](../evidence/standard/repeat-execution.json) confirmed all non-timing metrics. The second ledger duplicates the observations and is omitted. |
| Stress and forecasts | `python -m flowsmart sensitivity`, `python scripts/forecast.py`, `python scripts/scenarios.py` | [840 sensitivity runs](../evidence/standard/sensitivity-runs.csv) and [1,000 synthetic forecast tapes](forecast.md). Assumed mixtures and regimes. |
| Microscopic check | `python scripts/vijay_check.py`, `python scripts/vijay_followup.py`, `python scripts/vijay_actuated.py` with separate output directories and the [statistics commands](reproduce.md) | 8 pilot, 120 follow-up and 30 post hoc runs. [SUMO method](vijay-check.md) and [one-step check](../evidence/vijay30/queue-check.csv). |
| Presentation | `python -m flowsmart analyse`, `python -m flowsmart replay`, `python dashboard/check.py standard --rerun`, `python scripts/briefs.py` | 100 verified replay traces. Two-page blueprint and executive brief rendered and checked. |
| Handoff | `python -m unittest discover -s tests -v`, `python -m flowsmart smoke`, `python -m flowsmart verify` | [Automated checks](../tests/). Independent human replication and approval remain pending. |

The informal plumbing check on seed 800001 covered the layouts before the timed pilot. It was never used for selection or final inference. The grid was withheld from tuning, not from software development. Python multiprocessing initially lacked Windows pipe permissions. The two-worker run used local process permissions, and the single-worker repeat needed no process pipes.

The temporary simulator outputs exhausted available disk space during execution. The queue ledger's first 84 complete blocks were parsed, then 216 were resumed on the same manifest. The [execution time](../evidence/standard/execution.json) covers just the resumed segment. The capacity check and microscopic follow-up restarted with unchanged inputs. [Interrupted capacity results](../evidence/legacy/interrupted-capacity.json) and [interrupted follow-up rows](../evidence/legacy/interrupted-vijay30.csv) are kept for audit and excluded as duplicates. There was no performance-based rerun or seed removal.

## Boundaries

The 23,400-run extension and complete historical 1,080-run re-simulation with retuning were not executed. The released historical statistics use all supplied records. No hardware, camera or siren system was validated. No field collection, filing verification, external approval or human peer review took place. The [evidence register](claims.md) separates these gaps from simulations and projections.
