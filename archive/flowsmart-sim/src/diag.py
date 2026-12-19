import run_sim as R, build_nets as B, sumolib, libsumo as traci, json, sys
seed=int(sys.argv[1]); mode=sys.argv[2] if len(sys.argv)>2 else 'flowsmart'
open('out/diag.rou.xml','w').write(B.demandA(seed))
traci.start([R.SUMO,'-n','net/junction.net.xml','-r','out/diag.rou.xml','--seed',str(seed),'--no-step-log','--no-warnings','--time-to-teleport','300'])
net=sumolib.net.readNet('net/junction.net.xml')
s=R.Signal(net,'C',{'E_in','W_in'},mode,(42,23))
log=[]; greens=[]; t=0; last=None
while traci.simulation.getMinExpectedNumber()>0 and t<6000:
    traci.simulationStep(); t+=1; s.step(t)
    if s.stage=='G' and last!=s.cur: greens.append([t,s.cur,0]); 
    if s.stage=='G': greens[-1][2]+=1
    last=s.cur if s.stage=='G' else last
    if t%30==0:
        idle=sum(1 for v in traci.vehicle.getIDList() if traci.vehicle.getSpeed(v)<0.1)
        # per-lane halting at stop line
        lanes={g:[ (l, traci.lane.getLastStepHaltingNumber(l)) for l in sorted(s.in_lanes[g])] for g in 'AB'}
        log.append((t,s.cur,s.stage,s.queue('A'),s.queue('B'),idle,lanes))
traci.close()
for r in log[::2]: print(r[0],r[1],r[2],'qA',r[3],'qB',r[4],'idle',r[5],r[6])
print('green lengths', [(g[1],g[2]) for g in greens][:80])
