#!/usr/bin/env python3
import json,os,math
from statistics import*
nb,nf,ns,g0,g1,gw,gf,gs,lo,hi,fc,sc,sk,wd,wv,wn,tv,tn,tq=(-.01564,2.0704,.0061087,.021497,.78677,1.3689,.5602,.067614,-.005218,.21663,.08,20,8,-.013312,.022448,.0063812,.42026,.6029,.68932)
def G(d):
 l=[v for v in d if v>0];c=2*median(l)if l else 0
 return[v if v<=c else c for v in d]
def S(d):
 x=[i for i,v in enumerate(d)if v>0]
 return(linear_regression(x,[math.log(v)for v in d if v>0])[0]if len(x)>1 else 0),len(x)
def R(t):
 z=[]
 for y in t.get("games")or[]:
  v=int(y.get("visits")or 0)
  if v<25000:
   a=max(1,int(y.get("days_since_release")or 1));d=y.get("daily_visits")or[];d=G(d[-a:]);s,n=S(d);z.append([y,a,d[-1]if d else 0,s,n,v])
 if not z:return[]
 w=median([q[3]for q in z])
 if w<=wd:return[]
 k,b,V=(10,tv,1)if w>=wv else(5,tn,0)if w>=wn else(3,tq,0)
 o=[]
 for y,a,l,s,n,v in z:
  f=min(int(y.get("favorites")or 0)/v,fc)if v else 0;u=min(y.get("avg_session_min")or 0,sc);r=nb+nf*f+ns*u if a<=4 else g0+g1*s+gw*w+gf*f+gs*u/sc;r=lo if r<lo else hi if r>hi else r;q=(s*n+w*sk)/(n+sk);p=v+(l*((1+r)**30-1)/r if r>1e-9 else l*30)if l>0 else float(v);o.append((p/100000*(1+q),p/100000,y.get("id"),a))
 o=[x for x in o if x[1]>=b];o.sort(key=lambda x:(-x[0],-x[1],x[2]))
 if not V:o=[x for x in o if x[3]>4]+[x for x in o if x[3]<=4]
 return[x[2]for x in o[:k]]
E=os.getenv;I=E("MAKEFUN_INPUT_DIR")or E("INPUT_DIR","/input");O=E("MAKEFUN_OUTPUT_DIR")or E("OUTPUT_DIR","/output");os.makedirs(O,exist_ok=True)
for n in os.listdir(I):
 if n.endswith(".in"):
  with open(I+"/"+n)as f:t=json.load(f)
  with open(O+"/"+n[:-3]+".out","w")as f:json.dump({"ranked":R(t)},f);f.write("\n")
