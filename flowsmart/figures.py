"""Generate dependency-free SVGs and an editable results chapter from audited rows."""
from __future__ import annotations

import csv
from html import escape
from statistics import fmean

from .model import ROOT, percentile

GREEN, BLUE, RUST, INK, GRAY = "#08745f", "#3856a4", "#b54825", "#102e3a", "#516875"
NAMES = dict(recorded="Template", fixed="Tuned fixed", actuated="Actuated", pressure="Pressure",
             mpc="Predictive", split="Re-split", persistence="Persistence", eco="Local + CO₂",
             coordinated="Coordinated", local="Local risk", noeco="Risk w/o CO₂",
             v8="FlowSmart V8", selector="Selector")


def label(x, y, s, size=16, color=INK, anchor="start", weight=400):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}"'
            f' text-anchor="{anchor}" fill="{color}">{escape(str(s))}</text>')


def line(x, y, x2, y2, color="#d8e4e4", width=1):
    return f'<path d="M{x} {y} L{x2} {y2}" fill="none" stroke="{color}" stroke-width="{width}"/>'


def svg(folder, name, title, caption, body, height):
    drawing = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {height}" width="900" height="{height}">
<title>{escape(title)}</title>
<rect width="900" height="{height}" fill="#ffffff"/>
<g font-family="Segoe UI, Arial, sans-serif">
{label(30,43,title,25,INK,weight=700)}
{label(30,72,caption,16,GRAY)}
{body}
</g></svg>"""
    (folder / f"{name}.svg").write_text(drawing, encoding="utf8")


def bars(folder, name, title, caption, pairs):
    values = [v for _, v in pairs]
    lo, hi = min([0] + values), max([0] + values)
    span = max(hi - lo, 1)
    x0 = 236 - lo * 540 / span
    body = line(x0, 94, x0, 104 + len(pairs) * 34, "#8c9ea3", 1.5)
    for i, (text, val) in enumerate(pairs):
        y = 115 + 34 * i
        x = x0 + val * 540 / span
        color = RUST if val > 0 else GREEN
        body += label(30, y + 5, text, 16, INK)
        body += line(x0, y, x, y, color, 15)
        body += label(870, y + 5, f"{val:+.2f}%", 16, color, "end", 600)
    svg(folder, name, title, caption, body, 128 + 34 * len(pairs))


def scatter(folder, totals, frontier):
    xs, ys = [r["co2_kg"] for r in totals], [r["person_s"] / 1000 for r in totals]
    x1, x2, y1, y2 = min(xs), max(xs), min(ys), max(ys)
    x = lambda v: 110 + 480 * (v - x1) / max(x2 - x1, 0.001)
    y = lambda v: 448 - 325 * (v - y1) / max(y2 - y1, 0.001)
    body = label(320, 512, "Mean CO₂ per run (kg)", 16, GRAY, "middle")
    body += label(32, 102, "Delay (thousand person-seconds)", 14, GRAY)
    for i in range(5):
        a, b = x1 + i * (x2 - x1) / 4, y1 + i * (y2 - y1) / 4
        body += line(x(a), 115, x(a), 453) + line(103, y(b), 600, y(b))
        body += label(x(a), 478, f"{a:.1f}", 14, GRAY, "middle")
        body += label(90, y(b) + 5, f"{b:.1f}", 14, GRAY, "end")
    for i, r in enumerate(totals):
        color = GREEN if r["method"] in frontier else BLUE
        px, py = x(xs[i]), y(ys[i])
        body += f'<circle cx="{px}" cy="{py}" r="6" fill="{color}" stroke="white"/>'
        ly = 118 + i * 27
        body += f'<circle cx="650" cy="{ly-5}" r="5" fill="{color}"/>'
        body += label(663, ly, NAMES[r["method"]], 15, color, weight=600)
        body += label(866, ly, f"{xs[i]:.2f}", 14, INK, "end")
        if r["method"] in frontier or r["method"] in ("v8", "fixed", "pressure"):
            dx, off = {"v8": (-18, 3), "fixed": (-8, -12),
                       "pressure": (22, 25)}.get(r["method"], (12, -12))
            body += label(px + dx, py + off, NAMES[r["method"]],
                          14, color, "end" if dx < 0 else "start", 700)
    svg(folder, "pareto", "CO₂ and person-delay", "Lower left is better. Green marks the non-dominated methods. The key gives mean CO₂ in kg.", body, 540)


def render(folder, totals, comparisons, risk, subgroups, result, regret):
    figs = folder / "figures"
    figs.mkdir(exist_ok=True)
    co2 = {r["reference"]: r for r in comparisons if r["metric"] == "co2_kg"}
    bars(figs, "results", "How V8 compares with each alternative",
         "Mean paired change in estimated CO₂. Green indicates lower emissions with V8.",
         [(NAMES[k], row["mean_pct"]) for k, row in co2.items()])
    bars(figs, "tail", "What happens in the upper tail?",
         "95th percentile of paired CO₂ changes relative to pressure control. Lower is better.",
         [(NAMES[r["method"]], r["p95_pct"]) for r in risk])
    bars(figs, "regimes", "Where performance changes",
         "Mean paired CO₂ change for V8 relative to pressure. Each row pools the other dimensions.",
         [(x["dimension"].title() + " / " + x["value"].replace("_", " "), x["mean_pct"])
          for x in subgroups if x["reference"] == "pressure" and x["metric"] == "co2_kg"])
    scatter(figs, totals, result["pareto"]["person_s"])
    with (ROOT / "evidence/legacy/calibration.csv").open(encoding="utf8") as f:
        calibration = list(csv.DictReader(f))
    names = {"U": "University", "D": "Darpan", "G": "Gurukul", "C": "Commerce"}
    bars(figs, "capacity", "Averages hide two large errors",
         "Vijay model capacity relative to the 2014 saturation observations. Zero is the target.",
         [(r["split"].title() + " / " + names[r["approach"]], float(r["error_pct"])) for r in calibration])
    decision = "met" if result["passed"] else "did not meet"
    md = ["# Results of the frozen queue study", "",
          f"V8 **{decision} the joint decision rule**. {result['blocks']:,} matched traffic tapes produced "
          f"{result['count']:,} runs. {len(result['invalid'])} runs were invalid. "
          "Each tape carries five minutes of synthetic demand, followed through clearance. "
          "The percentages below are within-tape changes. Negative means less of the named measure.", "",
          "## Primary comparisons", "",
          "| V8 relative to | Metric | Mean Δ | 95% interval | Lower / paired |",
          "|---|---|---:|---:|---:|"]
    for r in result["primary"]:
        interval = f"{r['low']:+.2f} to {r['high']:+.2f}%" if r["low"] is not None else "Guardrail only"
        key = "CO₂" if r["metric"] == "co2_kg" else "Person-delay"
        md.append(f"| {NAMES[r['reference']]} | {key} | {r['mean_pct']:+.2f}% | {interval} | {r['wins']} / {r['n']} |")
    md += ["", "![Paired comparisons](figures/results.svg)", "", "## Operating cost and trade-offs", "",
           "Values are run means. Decision times average the within-run p95, excluding sensing and simulator work. "
           "Bus waits use runs with at least one bus. Timings describe this computer under load.", "",
           "| Policy | CO₂ kg | Delay person·s | Ambulance s | Bus wait s | Worst phase s | p95 ms | Run ms |",
           "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in totals:
        md.append(f"| {NAMES[r['method']]} | {r['co2_kg']:.2f} | {r['person_s']:,.0f} | "
                  f"{r['ambulance_s']:.1f} | {r['bus_wait_s']:.1f} | {r['worst_phase_s']:.1f} | "
                  f"{r['p95_ms']:.3f} | {r['duration_ms']:.1f} |")
    md += ["", "![Trade-offs](figures/pareto.svg)", ""]
    terms = {"person_s": "person-delay", "ambulance_s": "ambulance time",
             "worst_phase_s": "worst phase wait"}
    for key, values in result["pareto"].items():
        md.append(f"- The CO₂ and {terms[key]} frontier contains " + " and ".join(NAMES[x] for x in values) + ".")
    md += ["", "## Tail losses against pressure", "",
           "| Method | Mean | Median | p95 | Worst | Worst run |", "|---|---:|---:|---:|---:|---|"]
    for r in risk:
        md.append(f"| {NAMES[r['method']]} | {r['mean_pct']:+.2f}% | {r['median_pct']:+.2f}% | "
                  f"{r['p95_pct']:+.2f}% | {r['worst_pct']:+.2f}% | {r['worst_id']} |")
    md += ["", "![Tail loss](figures/tail.svg)", "", "![Subgroups](figures/regimes.svg)", "",
           "## Hindsight comparison", "",
           "The reference is the lowest CO₂ among fixed, pressure and V8 on each tape. "
           "Only the analysis sees these outcomes. The selector can beat that reference by switching.", ""]
    for m in ("fixed", "pressure", "v8", "selector"):
        values = [r[m] for r in regret]
        md.append(f"- {NAMES[m]} averaged {fmean(values):+.2f}% above the reference. Its worst gap was {max(values):+.2f}%.")
    md += ["", "## Historical calibration", "", "![Capacity errors](figures/capacity.svg)", "",
           "The historical calibration applies to the Vijay SUMO model only. "
           "The four queue layouts have synthetic demand and capacity.", "",
           "See [all comparisons](comparisons.csv), [subgroups](subgroups.csv), [timings and means](means.csv), "
           "[the complete run table](metrics.csv) and [individual outcomes](runs.jsonl)."]
    (folder / "results.md").write_text("\n".join(md) + "\n", encoding="utf8", newline="\n")
