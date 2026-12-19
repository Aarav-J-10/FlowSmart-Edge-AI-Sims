"""Vijay Cross Road experiments: 4-phase controllers (one phase per approach, as in the existing plan).
Modes: 'existing' (published 155 s plan), 'fixed' (optimised 4-phase plan), 'flowsmart2' (adaptive + discharge gap-out + watchdog fallback)."""
import os, sys, json, statistics as st
import xml.etree.ElementTree as ET
sys.path.insert(0, '..'); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import sumolib, libsumo as traci
import build_vijay as V

SUMO = os.path.join(V.B.SH, 'bin', 'sumo')
K_TAU = K_GAP = 1.0   # lane-based, default driver parameters; capacity calibrated via effective lanes (satflow_best.json)
ORDER = ['U', 'D', 'G', 'C']
FS = dict(ming=10, maxg=60, stall=3, wd_check=60, wd_rises=3, wd_q=40, fb_dur=300)
# cycle-based split adaptation (multi-phase junctions): long cycle kept, greens re-split each cycle by measured demand
SP = dict(C=155, alpha=0.3, gmin=12, gmax=70, adapt=False, Cmin=68, Cmax=155, margin=0.15)
DETECT = 120.0


class SignalN:
    def __init__(self, net, mode, greens, amber, allred):
        self.mode, self.greens, self.YEL, self.AR = mode, greens, amber, allred
        conns = net.getTLSSecure('X').getConnections(); n = max(c[2] for c in conns) + 1
        self.grp = {idx: inl.getEdge().getID()[0] for inl, outl, idx in conns}
        self.lanes = {a: sorted({inl.getID() for inl, o, i in conns if inl.getEdge().getID()[0] == a}) for a in ORDER}
        self.n = n
        self.k, self.stage, self.t = 0, 'G', 0
        self.prev, self.dis = set(), []
        self.wd, self.fb_until, self.fb_count = [], -1, 0
        self.w = {a: float(V.EXIST_G[a]) for a in ORDER}   # green-need weights (s), start = existing plan
        self.served = 0; self.gcur = None; self.Ccur = SP['Cmin']
        self.set()

    @property
    def cur(self): return ORDER[self.k]

    def set(self):
        a = self.cur
        st_ = ''.join(('G' if self.stage == 'G' else 'y' if self.stage == 'y' else 'r') if self.grp[i] == a else 'r' for i in range(self.n))
        traci.trafficlight.setRedYellowGreenState('X', st_)

    def queue(self, a):
        q = 0
        for ln in self.lanes[a]:
            L = traci.lane.getLength(ln)
            for v in traci.lane.getLastStepVehicleIDs(ln):
                if L - traci.vehicle.getLanePosition(v) <= DETECT and traci.vehicle.getSpeed(v) < 1.0: q += 1
        return q

    def approaching(self, a, d=60.0):
        n = 0
        for ln in self.lanes[a]:
            L = traci.lane.getLength(ln)
            n += sum(1 for v in traci.lane.getLastStepVehicleIDs(ln) if L - traci.vehicle.getLanePosition(v) <= d)
        return n

    def next_phase(self):
        """sequential order, skipping approaches with no demand (adaptive only)"""
        for j in range(1, len(ORDER) + 1):
            k = (self.k + j) % len(ORDER)
            if self.mode != 'flowsmart2' or self.queue(ORDER[k]) > 0 or self.approaching(ORDER[k]) > 0 or j == len(ORDER):
                return k
        return (self.k + 1) % len(ORDER)

    def step(self, t):
        self.t += 1
        ids = set()
        for ln in self.lanes[self.cur]: ids.update(traci.lane.getLastStepVehicleIDs(ln))
        self.dis.append(len(self.prev - ids) if self.stage == 'G' else 0); self.dis = self.dis[-10:]; self.prev = ids
        if self.mode == 'flowsmart2' and t % FS['wd_check'] == 0:
            self.wd.append(sum(self.queue(a) for a in ORDER)); self.wd = self.wd[-(FS['wd_rises'] + 1):]
            h = self.wd
            if t > self.fb_until and len(h) == FS['wd_rises'] + 1 and all(h[i + 1] > h[i] for i in range(len(h) - 1)) and h[-1] >= FS['wd_q']:
                self.fb_until = t + FS['fb_dur']; self.fb_count += 1
        if self.stage == 'y':
            if self.t >= self.YEL:
                if self.AR > 0: self.stage, self.t = 'r', 0; self.set()
                else: self.k, self.stage, self.t = self.target, 'G', 0; self.prev, self.dis = set(), []; self.set()
            return
        if self.stage == 'r':
            if self.t >= self.AR: self.k, self.stage, self.t = self.target, 'G', 0; self.prev, self.dis = set(), []; self.set()
            return
        if self.mode == 'flowsmart_split':
            # green needed by each approach = vehicles demanded / its saturation discharge rate (veh/s), smoothed over cycles
            self.served += self.dis[-1]
            tot = (self.Ccur if SP['adapt'] else SP['C']) - len(ORDER) * (self.YEL + self.AR)
            if self.gcur is None:
                self.gcur = min(SP['gmax'] if not SP['adapt'] else 999, max(SP['gmin'], round(tot * self.w[self.cur] / sum(self.w.values()))))
            a = self.cur; q = self.queue(a)
            stalled = q > 0 and self.t >= SP['gmin'] and sum(self.dis[-FS['stall']:]) == 0 and self.served > 0
            if self.t >= self.gcur or stalled:
                sat = V.SAT_MODEL[a] / V.PCU_PER_VEH / 3600.0          # veh/s, measured on site during commissioning
                needed = (self.served + q) / sat                        # seconds of green this demand would need
                self.w[a] = (1 - SP['alpha']) * self.w[a] + SP['alpha'] * needed
                self.served = 0; self.gcur = None
                if SP['adapt'] and self.k == len(ORDER) - 1:            # once per cycle: size the cycle to total green need
                    lost = len(ORDER) * (self.YEL + self.AR)
                    self.Ccur = min(SP['Cmax'], max(SP['Cmin'], sum(self.w.values()) * (1 + SP['margin']) + lost))
                self.target = (self.k + 1) % len(ORDER); self.stage, self.t = 'y', 0; self.set()
            return
        if self.mode in ('existing', 'fixed') or t <= self.fb_until:
            if self.t >= self.greens[self.cur]:
                self.target = (self.k + 1) % len(ORDER); self.stage, self.t = 'y', 0; self.set()
            return
        if self.t < FS['ming']: return
        a = self.cur; q = self.queue(a)
        others = sum(self.queue(b) + self.approaching(b) for b in ORDER if b != a)
        stalled = q > 0 and sum(self.dis[-FS['stall']:]) == 0
        if others > 0 and (self.t >= FS['maxg'] or (q == 0 and self.approaching(a) == 0) or stalled):
            self.target = self.next_phase(); self.stage, self.t = 'y', 0; self.set()


def run(mode, seed, greens=None, X=0.85, scale=1.0, pattern='base', tag='', clear=(3, 2)):
    os.makedirs('out', exist_ok=True)
    pid = os.getpid(); rou = f'out/v_{seed}_{X}_{scale}_{pattern}_{pid}.rou.xml'; tri = f'out/v_{mode}_{seed}_{X}_{scale}_{pattern}{tag}_{pid}.tripinfo.xml'
    open(rou, 'w').write(V.demand(seed, X, K_TAU, K_GAP, scale, pattern))
    traci.start([SUMO, '-n', 'net/vijay.net.xml', '-r', rou, '--seed', str(seed), '--no-step-log', '--no-warnings', '--collision.action', 'warn',
                 '--time-to-teleport', '300', '--end', '7200', '--device.emissions.probability', '1', '--tripinfo-output', tri])
    net = sumolib.net.readNet('net/vijay.net.xml')
    if mode == 'existing':
        sig = SignalN(net, mode, V.EXIST_G, V.EXIST_A, 0)
    else:
        sig = SignalN(net, mode, greens or FB_GREENS, clear[0], clear[1])
    idle = co2 = 0.0; t = 0; resid = None; tele = coll = 0
    while traci.simulation.getMinExpectedNumber() > 0 and t < 7200:
        traci.simulationStep(); t += 1; sig.step(t)
        tele += traci.simulation.getStartingTeleportNumber(); coll += traci.simulation.getCollidingVehiclesNumber()
        for v in traci.vehicle.getIDList():
            co2 += traci.vehicle.getCO2Emission(v)
            if traci.vehicle.getSpeed(v) < 0.1: idle += 1
        if t == 3600:
            resid = dict(net=traci.vehicle.getIDCount(), pending=len(traci.simulation.getPendingVehicles()))
    traci.close()
    trips = ET.parse(tri).getroot().findall('tripinfo')
    return dict(mode=mode, seed=seed, clear=list(clear), X=X, scale=scale, pattern=pattern, idle_veh_s=idle, co2_kg=co2 / 1e6, trips_done=len(trips),
                teleports=tele, depart_delay_s=sum(float(x.get('departDelay')) for x in trips),
                mean_timeloss=st.mean(float(x.get('timeLoss')) for x in trips), resid=resid, end_t=t, fallbacks=sig.fb_count, collisions=coll)


FB_GREENS = dict(zip(ORDER, (34, 30, 48, 35)))   # replaced by the optimised plan after tuning
