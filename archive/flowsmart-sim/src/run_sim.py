"""FlowSmart SUMO experiments: (A) idling at one junction, (B) ambulance corridor. Usage: python run_sim.py A|B"""
import os, sys, json, random, statistics as st
import xml.etree.ElementTree as ET
import sumolib
import libsumo as traci
from libsumo import TraCIException
import build_nets as B

SUMO = os.path.join(B.SH, 'bin', 'sumo')
YEL, AR, MING, MAXG = 3, 2, 8, 60
PARAMS = dict(ming=15, maxg=45, ratio=1.5, add=3)
# v2: discharge-aware gap-out + watchdog fallback to the optimised fixed plan
V2 = dict(stall=3, wd_check=60, wd_rises=3, wd_q=20, fb_dur=300, fb_splits=(42, 23))   # tuned: tune_v2.py
# coordinated FlowSmart (corridor): backbone cycle/offset from the optimised green wave, actuated within it
CO = dict(C=70, gA=27, gB=33, minB=5, qext=5, ext=0)   # tuned: tune_coord.py
CO_OFFSET = 36   # amber 3 s + all-red 2 s = safe clearance interval
DETECT = 120.0                      # camera range (m) for queue counting
MISS = 0.0                          # fraction of vehicles the camera fails to detect (robustness test)
_rng = random.Random(0)


class Signal:
    """Two-group signal (main road vs cross street) with our own phase program."""
    def __init__(self, net, tls, main_edges, mode, splits=(40, 40), offset=0):
        self.id, self.mode, self.splits = tls, mode, splits
        conns = net.getTLSSecure(tls).getConnections()
        n = max(c[2] for c in conns) + 1
        grp, turn = ['B'] * n, ['s'] * n
        self.in_lanes = {'A': set(), 'B': set()}
        for inl, outl, idx in conns:
            g = 'A' if inl.getEdge().getID() in main_edges else 'B'
            grp[idx] = g
            self.in_lanes[g].add(inl.getID())
            for c in inl.getEdge().getConnections(outl.getEdge()):
                turn[idx] = c.getDirection()
        def state(green, kind):
            return ''.join(('g' if turn[i] == 'r' else 'G') if (grp[i] == green and kind == 'G') else
                           ('y' if (grp[i] == green and kind == 'y') else 'r') for i in range(n))
        self.phases = {('A', 'G'): state('A', 'G'), ('A', 'y'): state('A', 'y'), ('B', 'G'): state('B', 'G'),
                       ('B', 'y'): state('B', 'y'), ('X', 'r'): 'r' * n}
        self.cur, self.stage, self.t = 'A', 'G', 0   # current group, stage (G/y/r), seconds in stage
        if mode == 'fixed' and offset:                # start part-way through the cycle (coordination offset)
            gA, gB = splits; C = gA + gB + 2 * (YEL + AR); p = offset % C
            for g, gl in (('A', gA), ('B', gB)):
                if p < gl: self.cur, self.stage, self.t = g, 'G', p; break
                p -= gl
                if p < YEL: self.cur, self.stage, self.t = g, 'y', p; break
                p -= YEL
                if p < AR: self.cur, self.stage, self.t = g, 'r', p; break
                p -= AR
        self.target, self.hold = None, False
        self.prev_ids = set(); self.dis_hist = []      # discharge tracking (vehicles leaving the green approach)
        self.wd_hist = []; self.fb_until = -1; self.fb_count = 0; self.fb_t = 0; self.fb_cur = 'A'
        self.offset = offset
        self.set()

    def set(self):
        key = (self.cur, self.stage) if self.stage != 'r' else ('X', 'r')
        traci.trafficlight.setRedYellowGreenState(self.id, self.phases[key])

    def queue(self, g):
        q = 0
        for ln in self.in_lanes[g]:
            L = traci.lane.getLength(ln)
            for v in traci.lane.getLastStepVehicleIDs(ln):
                if L - traci.vehicle.getLanePosition(v) <= DETECT and traci.vehicle.getSpeed(v) < 1.0 and _rng.random() >= MISS:
                    q += 1
        return q

    def approaching(self, g, dist=60.0):
        n = 0
        for ln in self.in_lanes[g]:
            L = traci.lane.getLength(ln)
            for v in traci.lane.getLastStepVehicleIDs(ln):
                if L - traci.vehicle.getLanePosition(v) <= dist and _rng.random() >= MISS:
                    n += 1
        return n

    def ambulance_group(self, rng=200.0):
        for g in ('A', 'B'):
            for ln in self.in_lanes[g]:
                for v in traci.lane.getLastStepVehicleIDs(ln):
                    if v == 'ambulance' and traci.lane.getLength(ln) - traci.vehicle.getLanePosition(v) <= rng:
                        return g
        return None

    def discharged(self):
        ids = set()
        for ln in self.in_lanes[self.cur]:
            ids.update(traci.lane.getLastStepVehicleIDs(ln))
        left = len(self.prev_ids - ids) if self.stage == 'G' else 0
        self.prev_ids = ids
        self.dis_hist.append(left); self.dis_hist = self.dis_hist[-10:]
        return sum(self.dis_hist[-V2['stall']:])

    def step(self, sim_t):
        if self.mode == 'flowsmart2':
            return self.step_v2(sim_t)
        if self.mode in ('flowsmart_coord', 'flowsmart_coord_nosiren'):
            return self.step_coord(sim_t)
        self.t += 1
        other = 'B' if self.cur == 'A' else 'A'
        if self.stage == 'y' and self.t >= YEL:
            self.stage, self.t = 'r', 0; self.set(); return
        if self.stage == 'r' and self.t >= AR:
            self.cur, self.stage, self.t = other, 'G', 0; self.set(); return
        if self.stage != 'G':
            return
        switch = False
        if self.mode == 'fixed':
            switch = self.t >= (self.splits[0] if self.cur == 'A' else self.splits[1])
        else:  # FlowSmart: queue-responsive, plus siren priority
            amb = self.ambulance_group() if self.mode == 'flowsmart_priority' else None
            if amb is not None:
                switch = (amb != self.cur)            # serve ambulance approach (after clearance)
            elif self.t >= PARAMS['ming']:
                qc, qo = self.queue(self.cur), self.queue(other)
                if qo > 0 and (self.t >= PARAMS['maxg'] or (qc == 0 and self.approaching(self.cur) == 0) or qo > PARAMS['ratio'] * qc + PARAMS['add']):
                    switch = True
        if switch:
            self.stage, self.t = 'y', 0; self.set()


    def begin_switch(self):
        self.stage, self.t = 'y', 0; self.set()

    def clearance(self, other):
        """advance amber/all-red; returns True while in clearance"""
        if self.stage == 'y' and self.t >= YEL:
            self.stage, self.t = 'r', 0; self.set(); return True
        if self.stage == 'r' and self.t >= AR:
            self.cur, self.stage, self.t = other, 'G', 0; self.set(); self.prev_ids = set(); self.dis_hist = []; return True
        return self.stage != 'G'

    def step_v2(self, sim_t):
        self.t += 1
        other = 'B' if self.cur == 'A' else 'A'
        recent = self.discharged()
        # watchdog: total queue sampled every wd_check s
        if sim_t % V2['wd_check'] == 0:
            self.wd_hist.append(self.queue('A') + self.queue('B')); self.wd_hist = self.wd_hist[-(V2['wd_rises'] + 1):]
            h = self.wd_hist
            if sim_t > self.fb_until and len(h) == V2['wd_rises'] + 1 and all(h[i + 1] > h[i] for i in range(len(h) - 1)) and h[-1] >= V2['wd_q']:
                self.fb_until = sim_t + V2['fb_dur']; self.fb_count += 1
        if self.clearance(other):
            return
        amb = self.ambulance_group()
        if amb is not None:
            if amb != self.cur: self.begin_switch()
            return
        if sim_t <= self.fb_until:            # FALLBACK: optimised fixed plan
            g = V2['fb_splits'][0] if self.cur == 'A' else V2['fb_splits'][1]
            if self.t >= g: self.begin_switch()
            return
        if self.t < PARAMS['ming']:
            return
        qc, qo = self.queue(self.cur), self.queue(other)
        stalled = qc > 0 and recent == 0       # queue present but nothing leaving: blocked movement
        if qo > 0 and (self.t >= PARAMS['maxg'] or (qc == 0 and self.approaching(self.cur) == 0) or qo > PARAMS['ratio'] * qc + PARAMS['add'] or stalled):
            self.begin_switch()

    def step_coord(self, sim_t):
        """Coordinated-actuated: main-road green window anchored to the green-wave schedule;
        cross street gaps out early, is skipped when empty, may extend under a surge; siren overrides."""
        self.t += 1
        other = 'B' if self.cur == 'A' else 'A'
        C, gA = CO['C'], CO['gA']
        p = (sim_t + self.offset) % C            # position in the coordinated cycle; main green scheduled at [0, gA)
        if self.clearance(other):
            return
        if self.mode == 'flowsmart_coord':
            amb = self.ambulance_group()
            if amb is not None:
                if amb != self.cur: self.begin_switch()
                return
        if self.cur == 'A':
            # main ends at its yield point (p == gA) only if the cross street has demand
            if p >= gA and p < C - (YEL + AR) and (self.queue('B') > 0 or self.approaching('B') > 0) and self.t >= 8:
                self.begin_switch()
        else:
            qb = self.queue('B')
            sched_end = C - (YEL + AR)            # cross must clear in time for main to start at p = 0
            if self.t >= CO['minB'] and qb == 0 and self.approaching('B') == 0:
                self.begin_switch()               # early return to main
            elif p >= sched_end or p < gA:
                if qb > CO['qext'] and self.t < CO['gB'] + CO['ext']:
                    return                        # surge extension
                self.begin_switch()

def run(scenario, mode, seed, splits=(40, 40), scale=1.0, vtypes=None, tag='', offset=0, pattern='base'):
    os.makedirs('out', exist_ok=True)
    _rng.seed(seed)
    rou = f'out/{scenario}_{seed}{tag}.rou.xml'
    tri = f'out/{scenario}_{mode}_{splits[0]}_{splits[1]}_{offset}_{seed}{tag}.tripinfo.xml'
    with open(rou, 'w') as f:
        f.write(B.demandA(seed, scale, vtypes, pattern) if scenario == 'A' else B.demandB(seed, vtypes, pattern))
    netf = 'net/junction.net.xml' if scenario == 'A' else 'net/corridor.net.xml'
    traci.start([SUMO, '-n', netf, '-r', rou, '--seed', str(seed), '--no-step-log', '--no-warnings',
                 '--time-to-teleport', '300', '--end', '6000', '--device.emissions.probability', '1', '--tripinfo-output', tri])
    net = sumolib.net.readNet(netf)
    if scenario == 'A':
        sigs = [Signal(net, 'C', {'E_in', 'W_in'}, mode, splits)]
    else:
        sigs = []
        for i in range(5):
            west = 'W0' if i == 0 else f'J{i-1}'
            east = 'E0' if i == 4 else f'J{i+1}'
            off_i = (CO_OFFSET * i) if mode.startswith('flowsmart_coord') else offset * i
            sigs.append(Signal(net, f'J{i}', {f'{west}_J{i}', f'{east}_J{i}'}, mode, splits, off_i))
    idle_vs = co2 = fuel = idle_co2 = 0.0
    amb_dep = amb_arr = None
    arrived = 0
    tele_total = coll_total = 0
    resid_halt = resid_pending = resid_net = None
    t = 0
    while traci.simulation.getMinExpectedNumber() > 0 and t < 6000:
        traci.simulationStep(); t += 1
        arrived += traci.simulation.getArrivedNumber()
        tele_total += traci.simulation.getStartingTeleportNumber()
        coll_total += traci.simulation.getCollidingVehiclesNumber()
        for s in sigs:
            s.step(t)
        for v in traci.vehicle.getIDList():
            c = traci.vehicle.getCO2Emission(v)        # mg/s
            co2 += c; fuel += traci.vehicle.getFuelConsumption(v)
            if traci.vehicle.getSpeed(v) < 0.1:
                idle_vs += 1; idle_co2 += c
        if t == 3600 and scenario == 'A':
            resid_halt = sum(1 for v in traci.vehicle.getIDList() if traci.vehicle.getSpeed(v) < 0.1)
            resid_pending = len(traci.simulation.getPendingVehicles())
            resid_net = traci.vehicle.getIDCount()
        if scenario == 'B':
            if amb_dep is None and 'ambulance' in traci.simulation.getDepartedIDList():
                amb_dep = t
            if amb_arr is None and 'ambulance' in traci.simulation.getArrivedIDList():
                amb_arr = t
    teleports = tele_total   # FIX: accumulate over every step (previously only the last step was read)
    loaded = traci.simulation.getLoadedNumber() if hasattr(traci.simulation, 'getLoadedNumber') else None
    traci.close()
    trips = ET.parse(tri).getroot().findall('tripinfo')
    dd = [float(x.get('departDelay')) for x in trips]
    tl = [float(x.get('timeLoss')) for x in trips]
    ok_trips = len(trips)
    fbc = sum(getattr(x, 'fb_count', 0) for x in sigs)
    r = dict(scenario=scenario, mode=mode, seed=seed, fallbacks=fbc, collisions=coll_total, idle_veh_s=idle_vs, co2_kg=co2 / 1e6, idle_co2_kg=idle_co2 / 1e6,
             fuel_kg=fuel / 1e6, end_t=t, teleports=teleports, n_veh=arrived, trips_done=ok_trips,
             depart_delay_s=sum(dd), max_depart_delay=max(dd) if dd else 0, mean_timeloss=st.mean(tl) if tl else 0,
             resid_halt=resid_halt, resid_pending=resid_pending, resid_net=resid_net)
    if scenario == 'B':
        r['amb_min'] = (amb_arr - amb_dep) / 60 if amb_arr and amb_dep else None
    return r


if __name__ == '__main__':
    sc = sys.argv[1]
    res = []
    if sc == 'A':
        configs = [('fixed', (40, 40), 'fixed_equal'), ('fixed', (46, 34), 'fixed_tuned'), ('flowsmart', (40, 40), 'flowsmart')]
        seeds = range(1, 11)
    else:
        configs = [('fixed', (40, 40), 'fixed_equal'), ('flowsmart_priority', (40, 40), 'flowsmart_priority')]
        seeds = range(1, 21)
    for mode, sp, label in configs:
        for sd in seeds:
            r = run(sc, mode, sd, sp); r['label'] = label
            res.append(r); print(json.dumps(r), flush=True)
    json.dump(res, open(f'results_{sc}.json', 'w'), indent=1)
