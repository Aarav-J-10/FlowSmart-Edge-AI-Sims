"""Build SUMO networks, vehicle types and demand for the FlowSmart experiments."""
import os, subprocess, random
SH = __import__('sumo').SUMO_HOME
NETCONVERT = os.path.join(SH, 'bin', 'netconvert')
os.makedirs('net', exist_ok=True)

VTYPES = '''
  <vType id="2w"   vClass="motorcycle" length="2.0" minGap="1.0" maxSpeed="16.7" accel="3.0" decel="5.0" sigma="0.6" emissionClass="HBEFA4/MC_4S_le250cc_Euro-4" color="1,0.6,0"/>
  <vType id="car"  vClass="passenger"  length="4.3" minGap="2.0" maxSpeed="16.7" accel="2.6" decel="4.5" sigma="0.5" emissionClass="HBEFA4/PC_petrol_Euro-4"/>
  <vType id="auto" vClass="passenger"  length="2.9" minGap="1.2" maxSpeed="12.5" accel="1.8" decel="4.0" sigma="0.6" emissionClass="HBEFA4/PC_CNG_petrol_Euro-4_(CNG)" color="0.2,0.8,0.2"/>
  <vType id="bus"  vClass="bus"        length="12"  minGap="2.5" maxSpeed="13.9" accel="1.2" decel="4.0" sigma="0.5" emissionClass="HBEFA4/UBus_Std_gt15-18t_Euro-IV_SCR"/>
  <vType id="lcv"  vClass="delivery"   length="6.0" minGap="2.5" maxSpeed="13.9" accel="1.5" decel="4.0" sigma="0.5" emissionClass="HBEFA4/LCV_diesel_N1-III_Euro-4"/>
  <vTypeDistribution id="mix" vTypes="2w car auto bus lcv" probabilities="0.45 0.28 0.17 0.04 0.06"/>
  <vType id="amb" vClass="emergency" length="5.5" minGap="2.0" maxSpeed="16.7" accel="2.5" decel="5.0" sigma="0.3" emissionClass="HBEFA4/LCV_diesel_N1-III_Euro-4" color="1,0,0"/>
'''


def netconvert(name, nodes, edges):
    with open(f'net/{name}.nod.xml', 'w') as f:
        f.write('<nodes>\n' + ''.join(f'  <node id="{i}" x="{x}" y="{y}" type="{t}"/>\n' for i, x, y, t in nodes) + '</nodes>\n')
    with open(f'net/{name}.edg.xml', 'w') as f:
        f.write('<edges>\n' + ''.join(f'  <edge id="{i}" from="{a}" to="{b}" numLanes="{n}" speed="{v}"/>\n' for i, a, b, n, v in edges) + '</edges>\n')
    subprocess.run([NETCONVERT, '-n', f'net/{name}.nod.xml', '-e', f'net/{name}.edg.xml', '-o', f'net/{name}.net.xml',
                    '--no-turnarounds', '--lefthand', '--tls.default-type', 'static', '--junctions.corner-detail', '0',
                    '--no-warnings'], check=True)


# ---------------- Scenario A: single junction ----------------
L = 300
nodesA = [('C', 0, 0, 'traffic_light'), ('N', 0, L, 'priority'), ('S', 0, -L, 'priority'), ('E', L, 0, 'priority'), ('W', -L, 0, 'priority')]
edgesA = []
for d, lanes in [('N', 1), ('S', 1), ('E', 2), ('W', 2)]:
    edgesA += [(f'{d}_in', d, 'C', lanes, 13.9), (f'{d}_out', 'C', d, lanes, 13.9)]
netconvert('junction', nodesA, edgesA)

OPP = {'N': 'S', 'S': 'N', 'E': 'W', 'W': 'E'}
LEFT = {'W': 'N', 'E': 'S', 'N': 'E', 'S': 'W'}   # left turn for traffic driving on the left (India)
RIGHT = {d: OPP[LEFT[d]] for d in LEFT}


def demandA(seed, scale=1.0, vtypes=None, pattern='base'):
    """One-hour evening peak with a surge in the middle 20 minutes (veh/h per approach)."""
    random.seed(seed)
    PAT = {'base': {'E': 760, 'W': 700, 'N': 300, 'S': 260},
           'cross_surge': {'E': 600, 'W': 560, 'N': 480, 'S': 440},   # event / festival traffic on the cross street
           'reverse_peak': {'E': 520, 'W': 940, 'N': 260, 'S': 300}}  # opposite-direction peak (morning vs evening)
    base = {k: v * scale for k, v in PAT[pattern].items()}
    profile = [(0, 1200, 0.75), (1200, 2400, 1.25), (2400, 3600, 0.85)]
    out = ['<routes>', vtypes or VTYPES]
    for (b, e, k) in profile:
        for d, q in base.items():
            for dest, share in [(OPP[d], 0.7), (LEFT[d], 0.15), (RIGHT[d], 0.15)]:
                out.append(f'  <flow id="f_{d}{dest}_{b}" type="mix" begin="{b}" end="{e}" from="{d}_in" to="{dest}_out" '
                           f'period="exp({q*k*share/3600:.5f})" departLane="best" departSpeed="max"/>')
    out.append('</routes>')
    return '\n'.join(out)


# ---------------- Scenario B: 5-signal corridor ----------------
SP = 400
nodesB = [('W0', -SP, 0, 'priority')] + [(f'J{i}', i * SP, 0, 'traffic_light') for i in range(5)] + [('E0', 5 * SP, 0, 'priority')]
nodesB += [(f'N{i}', i * SP, 250, 'priority') for i in range(5)] + [(f'S{i}', i * SP, -250, 'priority') for i in range(5)]
chain = ['W0'] + [f'J{i}' for i in range(5)] + ['E0']
edgesB = []
for a, b in zip(chain, chain[1:]):
    edgesB += [(f'{a}_{b}', a, b, 2, 13.9), (f'{b}_{a}', b, a, 2, 13.9)]
for i in range(5):
    for s in ('N', 'S'):
        edgesB += [(f'{s}{i}_J{i}', f'{s}{i}', f'J{i}', 1, 11.1), (f'J{i}_{s}{i}', f'J{i}', f'{s}{i}', 1, 11.1)]
netconvert('corridor', nodesB, edgesB)


def demandB(seed, vtypes=None, pattern='base'):
    side = 1.5 if pattern == 'cross_surge' else 1.0   # festival/event surge on every cross street
    random.seed(seed)
    out = ['<routes>', vtypes or VTYPES]
    out.append(f'  <flow id="ew" type="mix" begin="0" end="1500" from="W0_J0" to="J4_E0" period="exp(0.25)" departLane="best"/>')
    out.append(f'  <flow id="we" type="mix" begin="0" end="1500" from="E0_J4" to="J0_W0" period="exp(0.23611)" departLane="best"/>')
    for i in range(5):
        out.append(f'  <flow id="ns{i}" type="mix" begin="0" end="1500" from="N{i}_J{i}" to="J{i}_S{i}" period="exp({0.10556*side:.5f})" departLane="best"/>')
        out.append(f'  <flow id="sn{i}" type="mix" begin="0" end="1500" from="S{i}_J{i}" to="J{i}_N{i}" period="exp({0.09444*side:.5f})" departLane="best"/>')
    depart = 600 + random.randint(0, 300)   # ambulance enters once traffic has built up
    out.append(f'  <vehicle id="ambulance" type="amb" depart="{depart}" departLane="best"><route edges="W0_J0 J0_J1 J1_J2 J2_J3 J3_J4 J4_E0"/></vehicle>')
    out.append('</routes>')
    return '\n'.join(out)


# Emission-mapping sensitivity: model CNG autos with the two-wheeler class instead of the CNG-car proxy
VTYPES_AUTO_AS_MC = VTYPES.replace('emissionClass="HBEFA4/PC_CNG_petrol_Euro-4_(CNG)"', 'emissionClass="HBEFA4/MC_4S_le250cc_Euro-4"')
