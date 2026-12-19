![FlowSmart. Traffic signal research in Ahmedabad.](assets/cover.svg)

# FlowSmart

**How much does a traffic light gain from looking ahead?** FlowSmart compares a signal that predicts the next queue with simpler rules that react to traffic already waiting. It estimates tailpipe emissions, counts delays for people as well as vehicles, and checks what happens when a road fills up or a detector drops out.

[Two-page blueprint](report/blueprint.pdf) · [Research report](report/study.md) · [Evidence register](docs/claims.md) · [Reproduce the runs](docs/reproduce.md)

## Watch two signals handle the same traffic

Extract the whole ZIP and open [dashboard/index.html](dashboard/index.html) in a browser. Everything runs locally. On GitHub, use **Code → Download ZIP** first.

Choose the **five-signal corridor**, a **demand surge** and **noisy** sensing. Watch what builds up on the side streets, then switch one controller to **Actuated**. Both sides use the same vehicles. The screen animates queue counts and crossings from recorded simulations. A single replay shows how a policy behaves. The tables below show how often it helps.

[![Side-by-side replay with signal states, queues, trip times and cumulative CO₂](dashboard/preview.png)](dashboard/index.html)

## What we found

**The simplest detector rule deserves a place in the next experiment.** In the [fast queue study](evidence/standard/results.md), actuated control had the lowest mean CO₂ and person-delay. Tuned fixed timing had the shortest average ambulance trip. No policy led every measure.

| V8 compared with | Mean paired CO₂ change | 95% interval | Lower CO₂ with V8 |
|---|---:|---:|---:|
| Tuned fixed timing | −8.47% | −9.23% to −7.74% | 212 / 300 |
| Cyclic pressure control | −3.52% | −4.17% to −2.88% | 195 / 300 |
| Actuated control | +7.99% | Exploratory | 65 / 300 |

The [plan](docs/preregistration.md) required at least a 5% improvement against **both** fixed and pressure control, accounting for uncertainty. V8 cleared that threshold against fixed timing only. All 3,900 runs cleared their scheduled demand. The queue model uses two emission rates per vehicle class, so it misses the effects of acceleration.

A separate [SUMO experiment at Vijay Cross Road](evidence/vijay30/summary.md) used 30 new demand samples and four policies. V8 averaged **1.03% lower modelled CO₂** than deterministic predictive control. The [two-sample pilot](evidence/vijay/summary.md) went the other way. When we [added actuation afterwards](evidence/vijay-actuated/summary.md) on those 30 samples, V8 averaged **1.46% less CO₂** than actuation. That reversal is a reason to test both methods again on new sites. The historical model uses assumed traffic. No roadside improvement has been measured.

## Run it yourself

Python 3.12 is enough for the queue model, audit and tests. Run these commands in the extracted folder. On Windows you can replace `python` with `py -3.12`.

```sh
python -m flowsmart smoke --workers 1
python -m unittest discover -s tests -v
python -m flowsmart verify
```

To rerun all 300 matched samples without overwriting the release, use `python -m flowsmart standard --fresh` followed by `python -m flowsmart verify --fresh`. The [reproduction guide](docs/reproduce.md) covers SUMO 1.29.0, Windows, expected runtimes and the optional larger design.

## Find your way around

| If you want to… | Start here |
|---|---|
| Read a one-page decision brief | [Executive brief](report/executive-brief.pdf) |
| Understand one green decision | [Control equations and worked example](docs/control.md) · [Python policies](flowsmart/policies.py) |
| Trace traffic through the model | [Network diagrams](docs/networks.md) · [Simulator](flowsmart/simulate.py) |
| Check the numbers | [Run table](evidence/standard/metrics.csv) · [Paired effects](evidence/standard/comparisons.csv) · [Vijay trip data](evidence/vijay30/) |
| Audit the original claims | [Archive review](docs/archive.md) · [Unmodified repository](archive/flowsmart-sim/) · [Original dossier](archive/docs/FlowSmart_Earth_Prize_Dossier.pdf) |
| Prepare for a review | [Student guide](docs/defence.md) · [Storyboard](report/storyboard.md) · [Field and bench plan](docs/validation.md) |
| Check scope and provenance | [Release notes](docs/release.md) · [Technical appendix](docs/appendix.md) · [Sources](docs/reading.md) |

## Project

**Aarav Jalan and Darsh Zaveri** · Ahmedabad, India

The original study and this research extension are kept separate. The extension is an AI-assisted implementation for review by the project team. The authors should verify the findings and explain the assumptions before submitting them. Independent human review remains open.

Simulation only. The repository has no interface to roadside signal hardware. [MIT licence](LICENSE) · [Citation metadata](CITATION.cff) · [Contributing](CONTRIBUTING.md)
