"""Extract two independent operating points per vehicle type from SUMO 1.29."""
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import sumo

ROOT = Path(__file__).resolve().parents[1]
CLASSES = {
    "2w": "MC_4S_le250cc_Euro-4",
    "car": "PC_petrol_Euro-4",
    "auto": "PC_CNG_petrol_Euro-4_(CNG)",
    "bus": "UBus_Std_gt15-18t_Euro-IV_SCR",
    "lcv": "LCV_diesel_N1-III_Euro-4",
}
BIN = Path(sumo.SUMO_HOME) / "bin" / "emissionsDrivingCycle"
POLLUTANTS = ["CO2", "NOx", "PMx", "fuel"]


def generate():
    version = subprocess.check_output([str(BIN), "--version"], text=True)
    if "1.29.0" not in version:
        raise RuntimeError(version)
    rates = {}
    with TemporaryDirectory() as work:
        for name, model in CLASSES.items():
            pair = []
            for speed in (0, 10):
                Path(work, "sample.csv").write_text(f"0;{speed};0\n", encoding="ascii")
                log = subprocess.check_output(
                    [str(BIN), "-t", "sample.csv", "-e", "HBEFA4/" + model,
                     "-o", "out.txt", "--precision", "8"], cwd=work, text=True)
                totals = dict(x.split(":", 1) for x in log.splitlines() if ":" in x)
                pair.append([float(totals[key]) for key in POLLUTANTS])
            rates[name] = pair
    result = dict(model="SUMO 1.29.0 HBEFA4", units="mg/s", speeds_m_s=[0, 10],
                  acceleration=0, slope=0, columns=POLLUTANTS, classes=CLASSES, rates=rates)
    (ROOT / "configs/factors.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    generate()
