import run_sim as R, statistics as st, itertools, json
grid=[dict(ming=m,maxg=x,ratio=r,add=a) for m,x,r,a in itertools.product([8,12,15],[45,60,75],[1.5,2.5,4],[3,8])]
best=[]
tuned=[R.run('A','fixed',sd,(46,34))['idle_veh_s'] for sd in range(101,111)]
for p in grid:
    R.PARAMS.update(p)
    v=[R.run('A','flowsmart',sd)['idle_veh_s'] for sd in range(101,111)]
    d=[(a-b)/b*100 for a,b in zip(v,tuned)]
    best.append((st.mean(d),max(d),p)); print(round(st.mean(d),1),round(max(d),1),p,flush=True)
best.sort(key=lambda x:x[0]); print('BEST',best[:5]); json.dump(best,open('tune.json','w'))
