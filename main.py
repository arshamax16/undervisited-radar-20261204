import json,os
from math import log
from statistics import median
NB,NF,NS=-.01564,2.0704,.0061087
B0,B1,BW,BF,BS=.021497,.78677,1.3689,.5602,.067614
LO,HI,FC,SC,SK=-.005218,.21663,.08,20,8
WD,WV,WN,TV,TN,TQ=-.013312,.022448,.0063812,.42026,.6029,.68932
def an(d):
 m=median(d)if d else 0
 w=[min(x,2*m)for x in d]
 p=[(i,log(v))for i,v in enumerate(w)if v>0]
 n=len(p)
 if n<2:return(w[-1]if w else 0),0.0,n
 a=sum(x for x,_ in p)/n
 b=sum(y for _,y in p)/n
 c=sum((x-a)**2 for x,_ in p)
 return(w[-1]if w else 0),(sum((x-a)*(y-b)for x,y in p)/c if c else 0.0),n
def rk(t):
 g=[]
 for e in t.get("games")or[]:
  v=int(e.get("visits")or 0)
  if v>=25000:continue
  a=max(1,int(e.get("days_since_release")or 1))
  y=e.get("daily_visits")or[]
  l,s,n=an(y[-min(a,len(y)):])
  g.append([e,a,l,s,n,v])
 if not g:return[]
 m=median([x[3]for x in g])
 if m<=WD:return[]
 if m>=WV:k,b,z=10,TV,1
 elif m>=WN:k,b,z=5,TN,0
 else:k,b,z=3,TQ,0
 o=[]
 for e,a,l,s,n,v in g:
  q=(s*n+m*SK)/(n+SK)
  f=min((e.get("favorites")or 0)/v,FC)if v else 0
  u=min(e.get("avg_session_min")or 0,SC)
  r=NB+NF*f+NS*u if a<=4 else B0+B1*s+BW*m+BF*f+BS*u/SC
  r=max(LO,min(HI,r))
  p=v+l*30 if abs(r)<1e-9 else v+l*((1+r)**30-1)/r
  h=p/100000
  if h>=b:o.append((h*(1+q),h,e.get("id"),a))
 o.sort(key=lambda t:(-t[0],-t[1],t[2]))
 if not z:o.sort(key=lambda t:t[3]<=4)
 return[t[2]for t in o[:k]]
G=os.getenv
I=G("MAKEFUN_INPUT_DIR")or G("INPUT_DIR","/input")
O=G("MAKEFUN_OUTPUT_DIR")or G("OUTPUT_DIR","/output")
os.makedirs(O,exist_ok=True)
for n in os.listdir(I):
 if n[-3:]==".in":
  with open(I+"/"+n)as f:t=json.load(f)
  with open(O+"/"+n[:-3]+".out","w")as f:json.dump({"ranked":rk(t)},f);f.write("\n")
