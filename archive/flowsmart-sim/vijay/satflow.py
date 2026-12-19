"""Calibrate SUMO discharge (saturation) flow against measured values at Vijay Cross Road (IJERT 2016, Table IV, IRC PCU)."""
import sys, os, random, statistics as st, json
sys.path.insert(0, '..'); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import sumolib, libsumo as traci
import build_vijay as V
SUMO = os.path.join(V.B.SH, 'bin', 'sumo')
NET = sumolib.net.readNet('net/vijay.net.xml')
CONN = NET.getTLSSecure('X').getConnections()
NL = max(c[2] for c in CONN) + 1
GRP = {idx: inl.getEdge().getID()[0] for inl, outl, idx in CONN}

SUPPLY = 14000
def measure(kt, kg, lat=0.0, cycles=5, seed=1, G=40):
    random.seed(seed)
    rou = ['<routes>', V.vtypes(kt, kg)]
    for a in V.APP:
        for dest, sh in ((V.OPP[a], .7), (V.LEFT[a], .15), (V.RIGHT[a], .15)):
            rou.append(f'  <flow id="s_{a}{dest}" type="mix" begin="0" end="2000" from="{a}_in" to="{dest}_out" period="exp({SUPPLY*sh/3600:.4f})" departLane="best" departSpeed="max"/>')
    rou.append('</routes>'); open('out_sat.rou.xml', 'w').write('\n'.join(rou))
    opts = ['--lateral-resolution', str(lat)] if lat else []
    traci.start([SUMO, '-n', 'net/vijay.net.xml', '-r', 'out_sat.rou.xml', '--seed', str(seed), '--no-step-log', '--no-warnings',
                 '--time-to-teleport', '-1', '--collision.action', 'warn'] + opts)
    global TELE, COLL; TELE = COLL = 0
    order = list(V.APP); per = G + 3; T = len(order) * per * cycles
    typ, prev, pcu, secs = {}, {a: set() for a in order}, {a: 0.0 for a in order}, {a: 0 for a in order}
    for t in range(T):
        a = order[(t // per) % len(order)]; tin = t % per
        traci.trafficlight.setRedYellowGreenState('X', ''.join('G' if GRP[i] == a and tin < G else ('y' if GRP[i] == a else 'r') for i in range(NL)))
        traci.simulationStep(); TELE += traci.simulation.getStartingTeleportNumber(); COLL += traci.simulation.getCollidingVehiclesNumber()
        ids = set(traci.edge.getLastStepVehicleIDs(f'{a}_in'))
        for v in ids: typ[v] = traci.vehicle.getTypeID(v)
        gone = prev[a] - ids
        if t >= len(order) * per and 6 <= tin < G:          # skip warm-up cycle and start-up lost time
            pcu[a] += sum(V.PCU[typ[v].split('@')[0]] for v in gone); secs[a] += 1
        prev[a] = ids
    traci.close()
    return {a: pcu[a] / secs[a] * 3600 for a in order}

if __name__ == '__main__':
    import itertools
    rows = []
    for kt, kg in [(1.0, 1.0), (0.7, 0.7), (0.5, 0.5), (0.4, 0.5)]:
        m = measure(kt, kg)
        err = {a: (m[a] - V.SAT_PCU[a]) / V.SAT_PCU[a] * 100 for a in m}
        rows.append(dict(k_tau=kt, k_gap=kg, sim=m, err=err, mape=st.mean(abs(e) for e in err.values())))
        print(kt, kg, {a: round(v) for a, v in m.items()}, 'MAPE', round(rows[-1]['mape'], 1), flush=True)
    json.dump(rows, open('satflow_calibration.json', 'w'), indent=1)
