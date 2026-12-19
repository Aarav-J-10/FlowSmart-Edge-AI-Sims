"""Print the two-page blueprint and one-page brief from the release tables.

Optional dependency: reportlab==4.4.10. Run from a checkout of the release.
"""
from pathlib import Path
import csv
import json

import reportlab
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
W, H = A4
NAVY, GRAY, GREEN, RUST = "#112f39", "#44606a", "#006750", "#ad4025"
MINT, PAPER = "#e3f6ef", "#f1f5f5"
LEFT, RIGHT = 43, W - 43
for key, win, linux, generic in [("R","segoeui","DejaVuSans","Vera"),
                                  ("B","segoeuib","DejaVuSans-Bold","VeraBd")]:
    files = [Path("C:/Windows/Fonts") / (win+".ttf"),
             Path("/usr/share/fonts/truetype/dejavu") / (linux+".ttf"),
             Path(reportlab.__file__).parent / "fonts" / (generic+".ttf")]
    pdfmetrics.registerFont(TTFont(key, str(next(f for f in files if f.is_file()))))


def rows(name):
    with (ROOT / "evidence" / name).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


comparisons = rows("standard/comparisons.csv")
means = {r["method"]: r for r in rows("standard/means.csv")}
co2 = {r["reference"]: float(r["mean_pct"]) for r in comparisons if r["metric"] == "co2_kg"}
trial = [float(r["pct"]) for r in rows("vijay30/paired.csv")
         if r["reference"] == "mpc" and r["metric"] == "co2_kg"]
assert len(trial) == 30
effect = sum(trial) / len(trial)
n = sum(v < 0 for v in trial)
gap = [float(r["pct"]) for r in rows("vijay-actuated/paired.csv") if r["metric"] == "co2_kg"]
assert len(gap) == 30
actuation = sum(gap) / len(gap)


def text(x, y, msg, size=11, color=NAVY, font="R", right=False):
    c.setFillColor(HexColor(color))
    c.setFont(font, size)
    width = pdfmetrics.stringWidth(msg, font, size)
    assert x - width >= 0 if right else x + width <= W - 8, msg
    (c.drawRightString if right else c.drawString)(x, H-y, msg)


def box(x, y, width, height, color):
    c.setFillColor(HexColor(color))
    c.rect(x, H-y-height, width, height, fill=1, stroke=0)


def para(x, y, msg, width=509, size=11.2, leading=16, color=NAVY, last=760):
    for line in simpleSplit(msg, "R", size, width):
        text(x, y, line, size, color)
        y += leading
    assert y - leading <= last, (msg, y - leading, last)


def header(title, number, heading, desc):
    box(0, 0, W, 7, GREEN)
    text(LEFT, 42, "FlowSmart", 17, GREEN, "B")
    text(RIGHT, 41, title.upper(), 9.4, GRAY, "B", True)
    box(LEFT, 58, RIGHT-LEFT, 1, "#cedeDC")
    text(LEFT, 105, heading, 27.5, NAVY, "B")
    para(LEFT, 132, desc, size=12.2, leading=17, color=GRAY, last=167)
    box(LEFT, 784, RIGHT-LEFT, 1, "#cedeDC")
    text(LEFT, 806, "Aarav Jalan  /  Darsh Zaveri     •     Ahmedabad, India", 9.4, GRAY)
    text(RIGHT, 806, f"Simulation research     /     {number}", 9.4, GREEN, "B", True)


def h(y, msg):
    text(LEFT, y, msg, 15, GREEN, "B")


def callout(y, title, msg):
    box(LEFT, y, RIGHT-LEFT, 84, MINT)
    box(LEFT, y, 3, 84, GREEN)
    text(LEFT+14, y+23, title, 12.2, GREEN, "B")
    para(LEFT+14, y+43, msg, 475, 10.7, 15, last=y+75)


def chart(y):
    text(LEFT, y, "V8 compared with the same traffic under three other policies", 13, NAVY, "B")
    text(LEFT, y+19, "Mean paired change in estimated tailpipe CO2 across 300 demand samples", 10.5, GRAY)
    for i, (key, label) in enumerate([("fixed","Tuned fixed timing"), ("pressure","Pressure control"),
                                      ("actuated","Actuated control")]):
        dy = y + 46 + i * 30
        val = co2[key]
        text(LEFT, dy, label, 11)
        box(min(333,333+val*14), dy-10, abs(val)*14, 12, GREEN if val < 0 else RUST)
        text(RIGHT, dy, f"{val:+.2f}%", 12, GREEN if val < 0 else RUST, "B", True)
    box(332.5, y+29, 1, 88, "#648088")
    text(333, y+133, "0", 9.5, GRAY)
    text(211, y+133, "Lower with V8", 9.5, GREEN)
    text(385, y+133, "Higher with V8", 9.5, RUST)


def open_pdf(name, title):
    canvas = Canvas(str(ROOT / "report" / name), pagesize=A4, pageCompression=1, invariant=1)
    canvas.setTitle(title)
    canvas.setAuthor("FlowSmart | Aarav Jalan and Darsh Zaveri")
    return canvas


if __name__ == "__main__":
    c = open_pdf("blueprint.pdf", "FlowSmart | Earth Prize 2027 research blueprint")
    header("Earth Prize 2027   /   Research blueprint", "1 of 2", "Who gets the next green?",
           "A bus, an ambulance and a line of two-wheelers can be waiting at the same signal. Giving one approach more time changes how long everyone else waits.")
    h(196, "The idea")
    para(LEFT, 217, "FlowSmart estimates how many people are waiting, how fast vehicles are arriving and whether there is room on the next road. It tries several green durations and scores the delay, idle exhaust and cost of a bad forecast. Only the next duration is used. If readings disappear, the model returns to a fixed plan.", last=279)
    h(304, "A fair comparison")
    para(LEFT, 325, "Every policy faced the same scheduled vehicles, routes and crossing requests. We kept counting until the last trip finished. We ran 13 approaches across four layouts, five traffic patterns and three sensor conditions. All 3,900 runs cleared.", last=372)
    chart(408)
    callout(570, "The simplest detector rule won on two measures",
            "A rule that extends green while vehicles keep arriving had the lowest average CO2 and person-delay. V8 cleared the 5% emissions goal against fixed timing only. It missed the goal against pressure control.")
    h(690, "Why the difference matters")
    para(LEFT, 712, "The fast model gives each vehicle one moving rate and one idle rate. That makes it useful for testing queues but weak at describing acceleration. The next test uses individual vehicles and changing speeds in SUMO. Neither test measures outdoor air.", last=763)
    c.showPage()
    header("Earth Prize 2027   /   Research blueprint", "2 of 2", "What would earn a field trial?",
           "The next decision is whether the extra forecasting work beats a well-tuned, simpler controller when the traffic, sensors and hardware are real.")
    h(193, "A second test at Vijay Cross Road")
    para(LEFT, 215, f"In SUMO, V8 averaged {abs(effect):.2f}% less estimated CO2 than deterministic prediction and won {n} of 30 pairs. When we added actuated control on the same samples, V8 averaged {abs(actuation):.2f}% less CO2. This reversal calls for a new test. The model uses a 2014 survey and assumed arrivals and fleet mix.", last=280)
    h(300, "Three checks before any deployment")
    steps = [
        ("01", "Count traffic again", "With permission, record aggregate turns, queues, timings and discharge on weekdays and weekends. Reserve separate periods for validation."),
        ("02", "Try to break the prototype", "Use a disconnected signal emulator. Measure missed sirens, false calls, power and end-to-end delays during rain, noise and outages."),
        ("03", "Invite independent review", "Give a transport engineer the code and failed cases. Seek approval for observation only. Any road control would need a separate safety case and permission.")]
    for i,(num,title,msg) in enumerate(steps):
        y = 331 + i*67
        text(LEFT, y, num, 12.5, GREEN, "B")
        text(LEFT+35, y, title, 12.2, NAVY, "B")
        para(LEFT+35, y+18, msg, 466, 10.8, 14, last=y+47)
    h(541, "Proposed use of USD 10,000")
    for i, (item, cost) in enumerate([("Bench units, cameras, microphones, enclosures and spares",4000),
                ("Independent evaluation and sensor calibration",2500),
                ("Pedestrian and transit integration, permits, counts and travel",1800),
                ("Filing support subject to review and contingency",1700)]):
        box(LEFT,555+i*24,RIGHT-LEFT,23,PAPER if i%2==0 else "#ffffff")
        text(LEFT+8,571+i*24,item,10.5)
        text(RIGHT-9,571+i*24,f"{cost:,}",10.7,GREEN,"B",True)
    callout(672, "How to check this proposal",
            "Open dashboard/index.html after extracting the release. Compare V8 with actuated control on the same traffic. The report, full tables and evidence register explain every comparison, including the cases where V8 loses.")
    c.showPage()
    c.save()
    c = open_pdf("executive-brief.pdf", "FlowSmart | Decision brief")
    header("Decision brief   /   FS8.0", "1 of 1", "Keep the simpler controller in play",
           "Fund a measured comparison before a roadside trial. An inexpensive detector rule beat the more complex controller on average in a synthetic traffic study.")
    chart(203)
    h(379, "The traffic behind the percentages")
    para(LEFT, 401, f"The same 300 traffic samples were replayed under 13 policies. Average estimates were {float(means['actuated']['co2_kg']):.2f} kg per run for actuated control, {float(means['v8']['co2_kg']):.2f} kg for V8 and {float(means['fixed']['co2_kg']):.2f} kg for tuned fixed timing. All trips cleared. The tuned fixed plan had the shortest mean ambulance time. No single policy led every measure.", last=456)
    h(487, "Where the evidence stops")
    para(LEFT, 508, f"In a historical Ahmedabad junction model, V8 averaged {abs(effect):.2f}% less CO2 than deterministic prediction across 30 SUMO pairs. It also beat actuation by {abs(actuation):.2f}% in a follow-up using the same traffic. The model assumes the fleet and demand. Field safety, hardware accuracy and air-quality benefits remain unverified.", last=569)
    h(593, "What to fund first")
    para(LEFT, 614, "Collect classified counts with permission. Use an isolated bench to compare actuation, deterministic prediction and V8 on the same recordings. Ask an independent reviewer to repeat the tests and inspect the largest losses before selecting a controller.", last=658)
    callout(683, "Read the evidence",
            "The release includes a two-page research blueprint, a side-by-side replay, raw results, uncertainty intervals and code. Start with README.md and report/study.md. Negative changes in the chart favour V8.")
    c.showPage()
    c.save()
