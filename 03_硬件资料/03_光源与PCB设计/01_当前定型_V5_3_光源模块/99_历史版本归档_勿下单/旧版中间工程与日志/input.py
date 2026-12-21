from layout import *
c=make(3)[1];L=[]
for n,g,k,r in c:
 if n.endswith("MID"):continue
 x,y,X,Y=g.bounds;L.append([n,(x+X)/2,(y+Y)/2,(X-x)/2,(Y-y)/2,r=='tp' or r.startswith('J1_') and not n.startswith('MP')])
json.dump(L,open('in.json','w'))
