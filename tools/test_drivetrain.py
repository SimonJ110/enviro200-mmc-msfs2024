"""Runs the real drivetrain XML code in a small RPN interpreter against a simple road model."""
# Runs the actual XML code in a small RPN interpreter against a simple road model
import os,sys,re,xml.etree.ElementTree as ET
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import paths
r=ET.parse(paths.DRIVETRAIN).getroot();codes=[c.text for c in r.iter('UPDATE_CODE')]
tk=lambda s:re.findall(r'\([^)]*\)|if\{|\}|[^\s]+',s)
def run(T,S):
  st=[];i=0
  def skip(i):
    d=1
    while d:
      i+=1;d+=(T[i]=='if{')-(T[i]=='}')
    return i
  while i<len(T):
    t=T[i]
    if t[0]=='(':
      n=t[1:-1].split(',')[0].strip()
      if n[0]=='>': S[n[1:]]=float(st.pop())
      else: st.append(S[n])
    elif t=='if{':
      if not st.pop(): i=skip(i)
    elif t=='}': pass
    elif t=='abs': st.append(abs(st.pop()))
    elif t=='!': st.append(float(not st.pop()))
    elif re.fullmatch(r'-?[\d.]+',t): st.append(float(t))
    else:
      b=st.pop();a=st.pop()
      st.append({'+':lambda:a+b,'-':lambda:a-b,'*':lambda:a*b,'/':lambda:a/b,'max':lambda:max(a,b),'min':lambda:min(a,b),'>':lambda:float(a>b),'<':lambda:float(a<b),'==':lambda:float(a==b),'and':lambda:float(bool(a and b)),'or':lambda:float(bool(a or b))}[t]())
    i+=1
  assert not st,st
def sim(ped,sel,T=90,v0=0,park=0,hz=20,grade=0,door=0,kg=8536):
  S={'E:SIMULATION TIME':0.,'A:VELOCITY BODY Z':v0,'A:GENERAL ENG THROTTLE LEVER POSITION:1':ped*100,'A:GENERAL ENG COMBUSTION:1':1.,'A:BRAKE PARKING POSITION':park,'A:SIM ON GROUND':1.,'L:BUS_DoorPos':float(door),'A:TOTAL WEIGHT':float(kg)}
  run(tk(codes[0]),S);S['L:BUS_Selector']=float(sel);M=tk(codes[1]);log=[];g=S['L:BUS_Gear'];n=0;marks={};mx=0;t=0
  while t<T:
    t+=1/hz;S['E:SIMULATION TIME']=t;v=S['A:VELOCITY BODY Z']
    d=(.007*9.81+.5*1.2*.6*7.2*v*v/kg)/hz+grade*9.81/hz   # assumed road + air drag
    S['A:VELOCITY BODY Z']=v-d*(1 if v>0 else -1 if v<0 else 0)
    if abs(v)<d: S['A:VELOCITY BODY Z']=0
    run(M,S);v=S['A:VELOCITY BODY Z']*3.6;mx=max(mx,S['L:BUS_RPM'])
    if S['L:BUS_Gear']!=g: n+=1;log.append(f"{int(g)}>{int(S['L:BUS_Gear'])} @{t:.1f}s {v:.0f}km/h");g=S['L:BUS_Gear']
    for k in(30,50,70):
      if abs(v)>=k and k not in marks: marks[k]=round(t,1)
  print(f'pedal {ped} door {door} park {park} sel {sel} kg {kg} grade {grade} hz {hz}: end {v:.1f} km/h, times {marks}, max rpm {mx:.0f}, shifts {n}',log[:8])
for p in(1,.7,.4,.2):sim(p,1)
sim(1,1,hz=10);sim(1,1,grade=.08);sim(1,2,20);sim(1,0,10);sim(1,1,10,park=1);sim(0,1,60,v0=22);sim(1,1,10,door=100);sim(1,1,kg=13998);sim(1,1,kg=13998,grade=.08)
