"""Runs the sound triggers through a pretend drive, and mixes the engine loops through a rev sweep to check for gaps."""
import sys,os,re,wave
import numpy as np,itertools
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import paths,sounds,xml.etree.ElementTree as ET
src=open(os.path.join(paths.REPO,'tools','check_package.py')).read()
ns={};exec('import re,math\n'+src[src.index('def tok'):src.index('EVENTS=')],ns)
run,tok=ns['run'],ns['tok']
BLINK='(L:BUS_Blink, bool) (A:ELECTRICAL MASTER BATTERY, bool) and'
first,code=sounds.triggers(BLINK);S={'A:BRAKE PARKING POSITION':1.,'L:BUS_DoorPos':0.};run(tok(first),S)
steps=[(2,{}),(1,{'A:ELECTRICAL MASTER BATTERY:1':1.}),(1,{'A:GENERAL ENG STARTER:1':1.}),(1,{'A:GENERAL ENG STARTER:1':0.,'A:GENERAL ENG COMBUSTION:1':1.,'L:BUS_RPM':660.}),(1,{'L:BUS_LightMode':1.}),
 (1.5,{'L:BUS_DoorTarget':1.,'L:BUS_DoorPos':50.}),(.5,{'L:BUS_DoorPos':100.}),(1,{'L:BUS_DoorTarget':0.,'L:BUS_DoorPos':50.}),(.5,{'L:BUS_DoorPos':0.}),(.65,{'L:BUS_Blink':1.}),(.45,{'L:BUS_Blink':0.}),(.65,{'L:BUS_Blink':1.}),(.45,{'L:BUS_Blink':0.}),
 (1,{'L:BUS_Selector':1.,'L:BUS_Gear':3.}),(1,{'A:BRAKE PARKING POSITION':0.}),(1,{'L:BUS_v':10.,'L:BUS_RPM':1500.}),(1,{'A:BRAKE LEFT POSITION':.3}),(1,{'L:BUS_v':0.,'A:BRAKE LEFT POSITION':0.}),(1,{'A:BRAKE PARKING POSITION':1.}),(1,{'L:BUS_Selector':0.}),(1,{'A:GENERAL ENG COMBUSTION:1':0.,'L:BUS_RPM':0.})]
t=0.;was={}
for d,ch in steps:
  S.update(ch);heard=[]
  for _ in range(round(d*60)):
    t+=1/60;S['E:SIMULATION TIME']=t;assert not run(tok(code),S)
    for k,v in list(S.items()):
      if k.startswith('L:BUS_Snd') and 'Was' not in k and 'Ready' not in k:
        if v>.5 and not was.get(k): heard.append(k[9:])
        was[k]=v>.5
  print(f'{str(ch)[:78]:80}',heard)
q=ET.fromstring(sounds.xml().split('\n',1)[1]);sr=44100;T=20;n=T*200
rpm=np.interp(np.arange(n)/200,(0,2,18,20),(600,660,2200,2200));dim=np.floor(100*np.log(rpm/600)/np.log(2200/600))
for view in('in','out'):
  mix=np.zeros(T*sr)
  for e in q.iter('Sound'):
    f=e.get('FileName')
    if not f.startswith('bus_engine_'+view+'_'): continue
    w=np.frombuffer(wave.open(paths.SOUNDS+f+'.wav').readframes(1<<30),np.int16)/32768
    g=np.ones(n)
    for k in e:
      P=np.array([[float(p.get('SimValue')),float(p.get('Output'))] for p in k.iter('Point')])
      if k.tag=='PitchCurve': pitch=np.interp(dim,P[:,0],P[:,1])
      elif k.tag=='VolumeCurve' and k.get('Index')==str(sounds.DIM_RPM): g=g*np.sqrt(np.interp(dim,P[:,0],P[:,1])/100)
    ts=np.arange(T*sr)/sr;ph=np.cumsum(np.interp(ts,np.arange(n)/200,pitch))%len(w);mix+=w[ph.astype(int)]*np.interp(ts,np.arange(n)/200,g)
  lv=[20*np.log10(np.sqrt((b**2).mean())+1e-9) for b in np.array_split(mix,40)];print(view,'loudness dB along the sweep',[round(x) for x in lv],'peak',round(abs(mix).max(),2))
  o=wave.open(paths.WORK+f'/preview_engine_{view}.wav','wb');o.setparams((1,2,sr,0,'NONE',''));o.writeframes((np.clip(mix*.6,-1,1)*32767).astype(np.int16).tobytes());o.close()

# ---- the bus's own control script at good and poor frame rates: doors, indicators and air must take the same time
C=next(os.path.join(d,'common') for d,x,_ in os.walk(paths.WORK+'/Enviro200MMC_Project/PackageSources') if 'common' in x)
u=[e.text for e in next(c for c in ET.parse(C+'/model/BUS_E200MMC.xml').iter('Component') if c.get('ID')=='BUS_Controls').iter('UPDATE_CODE')]
for fps in(60,30,12):
  S={'E:SIMULATION TIME':100.,'A:BRAKE PARKING POSITION':1.,'A:ELECTRICAL MASTER BATTERY:1':1.};run(tok(u[0]),S);S['L:BUS_RPM']=660.;S['A:GENERAL ENG COMBUSTION:1']=1.;S['A:GENERAL ENG RPM:1']=660.;S['L:BUS_Signal']=1.;S['L:BUS_DoorTarget']=1.
  opened=None;edges=[];last=0;beeps=[];lb=0;full=None
  for i in range(fps*240):
    S['E:SIMULATION TIME']+=1/fps;assert not run(tok(u[1]),S);now=S['E:SIMULATION TIME']-100
    if opened is None and S['L:BUS_DoorPos']>=100: opened=now
    if S['L:BUS_Blink']!=last: edges.append(now);last=S['L:BUS_Blink']
    b=S['L:BUS_SndTick']>.5
    if b and not lb: beeps.append(now)
    lb=b
    if full is None and not S['L:BUS_Compressor']: full=now
  on=[e for e in edges[2::2]];print(f'{fps} fps: doors open in {opened:.2f} s, flash every {(on[-1]-on[0])/(len(on)-1):.3f} s, sound behind lamp by at most {max(min(abs(x-y) for y in edges) for x in beeps[2:]):.3f} s, air full after {full and round(full)} s at idle, tanks {S["L:BUS_Air1"]:.1f} {S["L:BUS_Air2"]:.1f}')
# ---- the compressor is engine driven: the tanks may never rise with the engine stopped, whatever else says
for name,comb,rpm in(('engine off',0.,0.),('signal says running but the engine is not turning',1.,0.),('cranking on the starter',0.,250.),('running',1.,660.)):
  S={'E:SIMULATION TIME':100.,'A:BRAKE PARKING POSITION':1.,'A:ELECTRICAL MASTER BATTERY:1':1.};run(tok(u[0]),S);S.update({'L:BUS_RPM':660.,'A:GENERAL ENG COMBUSTION:1':comb,'A:GENERAL ENG RPM:1':rpm});a,b=S['L:BUS_Air1'],S['L:BUS_Air2']
  for i in range(30*60): S['E:SIMULATION TIME']+=1/30;run(tok(u[1]),S)
  rose=S['L:BUS_Air1']>a or S['L:BUS_Air2']>b;print(f"one minute, {name}: tanks {a:.2f} {b:.2f} -> {S['L:BUS_Air1']:.2f} {S['L:BUS_Air2']:.2f}");assert rose==(name=='running')
# ---- window and blinds: slow notches set every single percent, a fast spin covers the whole travel quickly
import html
x=open(C+'/model/BUS_E200MMC_INT.xml').read()
for nd,v in(('cab_window_int','Window'),('drivers_blind','BlindFront'),('drivers_blind_side','BlindSide')):
  code=html.unescape(re.search(r'<NODE_ID>'+nd+r'</NODE_ID>.*?<CALLBACKCODE>(.*?)</CALLBACKCODE>',x,re.S).group(1))
  def turn(S,ev,gap): S['E:SIMULATION TIME']+=gap;run(tok(code.replace("(M:Event) '"+ev+"' scmi 0 ==",'1').replace("(M:Event) 'WheelUp' scmi 0 ==",'0').replace("(M:Event) 'WheelDown' scmi 0 ==",'0').replace("(M:Event) 'LeftSingle' scmi 0 ==",'0')),S);return S[f'L:BUS_{v}T']
  S={'E:SIMULATION TIME':100.,f'L:BUS_{v}T':0.,f'L:BUS_{v}TLast':0.};slow=[turn(S,'WheelDown',.3) for _ in range(101)];assert slow==[min(i,100) for i in range(1,102)],slow
  down=[turn(S,'WheelUp',.3) for _ in range(100)];assert down[-1]==0
  n=0
  while turn(S,'WheelDown',.03)<100: n+=1
  a=turn(S,'LeftSingle',1);b=turn(S,'LeftSingle',1);assert (a,b)==(0,100);print(f'{nd}: 1% per slow notch, {n+1} fast notches for full travel, click {a:.0f}/{b:.0f}')
# ---- the master switch: whatever mix of batteries is on, one press must leave all three the same, the opposite of before
code=html.unescape(re.search(r'<NODE_ID>dashboard_button_1</NODE_ID>.*?<LEFT_SINGLE_CODE>(.*?)</LEFT_SINGLE_CODE>',x,re.S).group(1));T_=re.compile(r'\(A:ELECTRICAL MASTER BATTERY:(\d), bool\) \(L:BUS_Master, bool\) == ! if\{ (\d) \(>K:TOGGLE_MASTER_BATTERY\) \}')
hits=T_.findall(code);assert hits==[('1','1'),('2','2'),('3','3')],hits
for start in itertools.product((0,1),repeat=3):
  want=1-start[0];end=[b if b==want else 1-b for b in start];assert end==[want]*3
print('master switch: works all three batteries from every starting mix')

# ---- kneeling, with a simple front spring: 5 s down, stops where the button is let go, level again when the parking brake comes off
import suspension as SU
kn=[html.unescape(e.text) for e in next(c for c in ET.parse(C+'/model/BUS_E200MMC.xml').iter('Component') if c.get('ID')=='BUS_Kneeling').iter('UPDATE_CODE')];W='A:PAYLOAD STATION WEIGHT:1';K=SU.GROSS_KG*2.20462*8.646/21.22/SU.STATIC
def bus(load,park=1.):
  S={'E:SIMULATION TIME':100.,W:load,'A:BRAKE PARKING POSITION':park,'A:ELECTRICAL MASTER BATTERY:1':1.,'L:BUS_Air2':9.};spring(S);run(tok(kn[0]),S);return S
def spring(S):
  c=(SU.EMPTY+S[W]/K)/SU.TRAVEL*100;S['A:CONTACT POINT COMPRESSION:0']=S['A:CONTACT POINT COMPRESSION:1']=c;return c*SU.TRAVEL*10
def go(S,secs,btn=0,lag=False,**kw):
  S['L:BUS_KneelBtn']=float(btn)
  for _ in range(round(secs*12)):
    S['E:SIMULATION TIME']+=1/12;real=S[W];
    if lag: S[W]=S.get('old',real)
    seen=S[W];e=run(tok(kn[1]),S);assert not e,e
    if lag: new=S[W] if S[W]!=seen else real;S['old']=real;S[W]=new
    spring(S)
  return spring(S)
for load in(0.,2900.):
  S=bus(load);h=spring(S);full=h-go(S,6,-1);S2=bus(load);go(S2,2.5,-1);half=h-go(S2,3);up=h-go(S2,1.3,1);S['A:BRAKE PARKING POSITION']=0.;back=h-go(S,3);print(f'kneel with {load:.0f} lb in the front: sinks {-full:.0f} mm, let go halfway {-half:.0f} mm, raised again {-up:.0f} mm, brake off {-back:.0f} mm, air {S["L:BUS_Air2"]:.2f}, weight left behind {S[W]-load:.1f} lb')
  assert abs(back)<.5 and abs(up)<1 and abs(S[W]-load)<2
S=bus(0.);go(S,6,-1);S[W]=1500.;go(S,1);S['A:BRAKE PARKING POSITION']=0.;go(S,3);print('passengers loaded on the tablet while knelt: front area ends at',round(S[W]),'lb');assert abs(S[W]-1500)<2
S=bus(0.,0.);a=spring(S);assert abs(go(S,5,-1)-a)<.01;print('parking brake off: button does nothing')
S=bus(500.);go(S,6,-1,True);S['A:BRAKE PARKING POSITION']=0.;go(S,4,0,True);assert abs(S[W]-500)<3,S[W];print('slow readback: still returns to the right weight')
# ---- the stalk: a pretend sim that obeys LANDING_LIGHTS_SET a few frames late
class Bus:
  def __init__(s): s.S={'E:SIMULATION TIME':100.,'A:ELECTRICAL MASTER BATTERY:1':1.,'A:LIGHT LANDING:1':0.};run(tok(u[0]),s.S);s.q=[];s.sent=0;s.run(2)
  def run(s,secs):
    out=[]
    for _ in range(round(secs*60)):
      s.S['E:SIMULATION TIME']+=1/60;b0=s.S.get('L:BUS_BeamWait',0);run(tok(u[1]),s.S)
      if abs(s.S['L:BUS_BeamWait']-.4)<1e-9: s.q.append([4,s.S['L:BUS_Beam']]);s.sent+=1
      for x_ in s.q: x_[0]-=1
      while s.q and s.q[0][0]<=0: s.S['A:LIGHT LANDING:1']=float(s.q.pop(0)[1])
      out.append(s.S['A:LIGHT LANDING:1'])
    return out
  def ev(s,e):
    c=re.sub(r"\(M:Event\) '(\w+)' scmi 0 ==",lambda m:str(int(m.group(1)==e)),STK);assert not run(tok(c),s.S)
STK=html.unescape(re.search(r'<NODE_ID>indicator_stalk</NODE_ID>.*?<CALLBACKCODE_DEFAULT_IM>(.*?)</CALLBACKCODE_DEFAULT_IM>',x,re.S).group(1))
B=Bus();seq=[]
for e in('WheelDown','WheelDown','WheelUp','WheelUp','WheelUp','WheelDown','WheelDown'): B.ev(e);seq.append(int(B.S['L:BUS_Signal']))
assert seq==[1,1,0,2,2,0,1],seq;print('stalk: down, down, up, up, up, down, down gives',['off','left','right'][seq[0]],*[['off','left','right'][i] for i in seq[1:]])
B=Bus();B.ev('LeftSingle');a=B.run(.1);B.ev('LeftRelease');a+=B.run(2);print(f'quick click, lights off: main beam on for {sum(a)/60:.2f} s, ends {"on" if a[-1] else "off"}');assert .25<sum(a)/60<.6 and not a[-1]
B=Bus();B.ev('LeftSingle');a=B.run(1.5);B.ev('LeftRelease');a+=B.run(1);print(f'held 1.5 s: on for {sum(a)/60:.2f} s');assert 1.3<sum(a)/60<1.7 and not a[-1]
B=Bus();B.ev('LeftSingle');a=B.run(9);assert not a[-1];print(f'release never arrives: goes off by itself after {sum(a)/60:.1f} s')
B=Bus();B.ev('MiddleSingle');assert not any(B.run(1));B.S['L:BUS_LightMode']=2.;assert not any(B.run(1));B.ev('MiddleSingle');a=B.run(1);assert a[-1];B.ev('LeftSingle');B.run(.2);B.ev('LeftRelease');assert B.run(1)[-1];B.ev('MiddleSingle');assert not B.run(1)[-1]
B.ev('MiddleSingle');B.run(1);B.S['L:BUS_LightMode']=1.;assert not B.run(1)[-1];print('middle click: on and off with dipped beam only, survives a flash, cancelled when the headlights go off')
B=Bus();B.S['L:BUS_LightMode']=2.;B.run(1);B.S['A:LIGHT LANDING:1']=1.;assert B.run(1)[-1] and B.S['L:BUS_Main'];B.S['A:LIGHT LANDING:1']=0.;assert not B.run(1)[-1];n_=B.sent;B.run(5);assert B.sent==n_;print('landing light key still works it, and nothing is sent while idle')
# ---- wipers: speeds, one wipe on a click, six seconds between intermittent wipes, always parks, arms keep their order
WIP=html.unescape(re.search(r'<NODE_ID>HIT_wiper</NODE_ID>.*?<CALLBACKCODE_DEFAULT_IM>(.*?)</CALLBACKCODE_DEFAULT_IM>',x,re.S).group(1))
def wev(S,e): assert not run(tok(re.sub(r"\(M:Event\) '(\w+)' scmi 0 ==",lambda m:str(int(m.group(1)==e)),WIP)),S)
def wrun(S,secs):
  o=[]
  for _ in range(round(secs*60)): S['E:SIMULATION TIME']+=1/60;assert not run(tok(u[1]),S);o.append((S['L:BUS_WipeRPos'],S['L:BUS_WipeLPos'],S['L:BUS_WipeN'],S['L:BUS_WipeR'],S['L:BUS_WipeL']))
  return o
def fresh(): S={'E:SIMULATION TIME':100.,'A:ELECTRICAL MASTER BATTERY:1':1.};run(tok(u[0]),S);wrun(S,1);return S
count=lambda o:sum(a[2]!=b[2] for a,b in zip(o,o[1:]))
S=fresh();o=[S['L:BUS_WiperMode']]
for e in('WheelUp',)*4+('WheelDown',)*4: wev(S,e);o.append(S['L:BUS_WiperMode'])
assert o==[0,1,2,3,3,2,1,0,0];S=fresh();wev(S,'RightSingle');o=wrun(S,8);assert count([(0,0,0)]+o)==1 and max(a[0] for a in o)>99.9 and max(a[1] for a in o)>99.9 and o[-1][:2]==(0,0);one=sum(a[0]>0 for a in o)/60
for m,n in((1,'intermittent'),(2,'slow'),(3,'fast')):
  S=fresh();S['L:BUS_WiperMode']=float(m);o=wrun(S,61);k=count([(0,0,0)]+o)
  for r,l in((a[3],a[4]) for a in o): assert (l<=r+1e-6) if r<1 else (l>=r-1e-6 or r<1.12),(r,l)
  S['L:BUS_WiperMode']=0.;assert wrun(S,6)[-1][:2]==(0,0);print(f'wipers {n}: {k} wipes a minute, parks when switched off')
S=fresh();S['L:BUS_WiperMode']=2.;wrun(S,1);S['A:ELECTRICAL MASTER BATTERY:1']=0.;a=wrun(S,.1)[-1];assert wrun(S,2)[-1]==a and a[0]>0;print(f'one wipe takes {one:.1f} s; power off stops them where they are')
S=fresh();wev(S,'LeftSingle');o=wrun(S,2);p_=S['L:BUS_SndWasher'];wev(S,'LeftRelease');o+=wrun(S,15);k=count([(0,0,0)]+o);assert p_ and not S['L:BUS_SndWasher'] and o[-1][:2]==(0,0) and 2<=k<=4,k;print(f'washer held 2 s: pump sounds while held, {k} wipes in all, then parks')
S=fresh();wev(S,'LeftSingle');wrun(S,14);assert not S['L:BUS_SndWasher'];print('washer: release missed, stops by itself')
# ---- wheelchair ramp: refuses unless parked with doors open, then its outer edge must meet the road however the bus is sitting.
# The road height here comes from the wheel positions and the model's own ramp shape, not from the formula being tested.
ext_=open(C+'/model/BUS_E200MMC.xml').read();ctl=[e.text for e in next(c for c in ET.parse(C+'/model/BUS_E200MMC.xml').iter('Component') if c.get('ID')=='BUS_Controls').iter('UPDATE_CODE')];T0,T1=tok(ctl[0]),tok(ctl[1])
LIPS=((0,0),(.073,.001),(.651,.034),(.656,.018),(.656,.034))      # inward from the hinge, up, folded: from the model
def event(S,node,ev):
  m=re.search(r'<NODE_ID>'+node+r'</NODE_ID>.*?<CALLBACKCODE_DEFAULT_IM>(.*?)</CALLBACKCODE_DEFAULT_IM>',ext_,re.S).group(1);m=html.unescape(m)
  for e in('LeftSingle','WheelUp','WheelDown'): m=m.replace(f"(M:Event) '{e}' scmi 0 ==",'1' if e==ev else '0')
  e=run(tok(m),S);assert not e,e
def tick(S,secs,fps=60):
  S.pop('>K:PARKING_BRAKE_SET',None)
  for _ in range(round(secs*fps)):
    S['E:SIMULATION TIME']+=1/fps;assert not run(T1,S)
    if S.pop('K:PARKING_BRAKE_SET',0): S['A:BRAKE PARKING POSITION']=1.;S['held']=S.get('held',0)+1
def sit(S,fl,fr,rl,rr):
  for i,c in enumerate((fl,fr,rl,rr)): S[f'A:CONTACT POINT COMPRESSION:{i}']=float(c)
def gap(S):    # height of the lowest part of the ramp above the road, mm
  a=math.radians(S['L:BUS_RampTurn']*SU.RAMP_TURN/100);c=[S[f'A:CONTACT POINT COMPRESSION:{i}'] for i in range(4)];best=9
  for u_,v_ in LIPS:
    x=1.243-(u_*math.cos(a)-v_*math.sin(a));z=.397+u_*math.sin(a)+v_*math.cos(a)
    f=c[1]+(c[0]-c[1])*(x+1.084)/2.168;r=c[3]+(c[2]-c[3])*(x+.941)/1.882;comp=r+(f-r)*(4.081+3.705169)/(2.762766+3.705169)
    best=min(best,z-SU.WHEEL_EXTENDED-comp/100*SU.TRAVEL)
  return best*1000
import math
def parked(**k):
  S={'E:SIMULATION TIME':100.,'A:BRAKE PARKING POSITION':1.,'A:ELECTRICAL MASTER BATTERY:1':1.,'E:IS AVATAR':1.};run(T0,S);e_=SU.EMPTY/SU.TRAVEL*100;sit(S,e_,e_,e_,e_);S.update(k);tick(S,3);return S
S=parked();event(S,'HIT_ramp','LeftSingle');tick(S,3);assert S['L:BUS_RampPos']==0;print('ramp: doors shut, stays folded')
S=parked(**{'L:BUS_DoorTarget':1.,'A:BRAKE PARKING POSITION':0.});event(S,'HIT_ramp','LeftSingle');tick(S,3);assert S['L:BUS_RampPos']==0;print('ramp: parking brake off, stays folded')
S=parked(**{'L:BUS_DoorTarget':1.,'E:IS AVATAR':0.});event(S,'HIT_ramp','LeftSingle');tick(S,3);assert S['L:BUS_RampPos']==0 and '<NODE_ID>ramp_115<' not in ext_;print('ramp: does nothing from the driver\'s seat')
for fps in(60,20):
  S=parked(**{'L:BUS_DoorTarget':1.});event(S,'HIT_ramp','LeftSingle');event(S,'HIT_ramp','LeftSingle');tick(S,4,fps);assert S['L:BUS_RampPos']>=1;print(f'ramp out at {fps} fps, one click counted once')
E0=SU.EMPTY/SU.TRAVEL*100
for n_,c in(('empty, standing up',(E0,)*4),('empty, kneeling',(E0+44.4,E0+44.4,E0-6,E0-6)),('full',(66.7,)*4),('full, kneeling',(97,97,62,62)),('leaning to the kerb',(E0+8,E0-8,E0+8,E0-8)),('kneeling, leaning away',(80,90,35,45))):
  S2=parked(**{'L:BUS_DoorTarget':1.});sit(S2,*c);tick(S2,1);event(S2,'HIT_ramp','LeftSingle');tick(S2,5);sl=S2['L:BUS_RampTurn']*SU.RAMP_TURN/100-180;print(f'  {n_}: edge {gap(S2):+.1f} mm from the road, {sl:.0f} degrees down');assert abs(gap(S2))<3
worst=0                                                                # kneel with it out: follows all the way down
for i in range(300):
  q=min(i/300,1)*44.4;sit(S,E0+q,E0+q,E0,E0);tick(S,1/60);worst=max(worst,abs(gap(S)))
print(f'kneeling with the ramp out: edge never more than {worst:.0f} mm from the road');assert worst<8
for _ in range(6): event(S,'HIT_ramp','WheelUp')
tick(S,2);print(f'wheel up six notches for a kerb: edge {gap(S):.0f} mm up');assert abs(gap(S)-120)<5
S['L:BUS_DoorTarget']=0.;tick(S,2);assert S['L:BUS_DoorPos']==100
S['A:BRAKE PARKING POSITION']=0.;tick(S,.1);assert S['A:BRAKE PARKING POSITION']==1;print('doors and parking brake: both held while it is out')
event(S,'HIT_ramp','LeftSingle');tick(S,1);S['A:BRAKE PARKING POSITION']=0.;tick(S,.1);assert S['A:BRAKE PARKING POSITION']==1;tick(S,3);assert S['L:BUS_RampTurn']==0 and S['L:BUS_RampKerb']==0
S['A:BRAKE PARKING POSITION']=0.;S['L:BUS_DoorTarget']=0.;tick(S,3);assert S['A:BRAKE PARKING POSITION']==0 and S['L:BUS_DoorPos']==0;print('folded in again: doors shut and the brake comes off')
# ---- bells: signs and dash symbol light, stay lit, and go out when the doors open
from xml.etree import ElementTree
int_=open(C+'/model/BUS_E200MMC_INT.xml').read()
def shown(S,node,what):
  c=html.unescape(re.search(r'<Component ID="'+node+r'".*?<'+what+r'>(.*?)</'+what+'>',int_,re.S).group(1));return run(tok(c),S)[-1]
def lit(S): return tuple(bool(x) for x in(shown(S,'interior_cab_stopping_sign','EMISSIVE_CODE'),shown(S,'lawo_bus_stopping2','EMISSIVE_CODE'),shown(S,'dashboard_display_bell','VISIBILITY_CODE'),shown(S,'dashboard_display_bell_grey','VISIBILITY_CODE'),shown(S,'display_symbols_disabledbell','VISIBILITY_CODE')))
def heard(S,k,secs):
  n=0;was=S.get('L:BUS_Snd'+k,0)>.5
  for _ in range(round(secs*60)): tick(S,1/60);now=S['L:BUS_Snd'+k]>.5;n+=now and not was;was=now
  return n
S=parked();assert lit(S)==(False,)*5
event(S,'HIT_bells','LeftSingle');rings=0;pat='';was=False
for i in range(240):
  tick(S,1/60);now=S['L:BUS_SndBell']>.5;rings+=now and not was;was=now;l_=lit(S);assert l_[0] and l_[1] and l_[2]!=l_[3] and not l_[4]
  if i%30==15: pat+='G' if l_[2] else 'g'
print('bell: one ring, both signs lit, dash symbol every half second (G green, g grey):',pat,'rings',rings);assert rings==1 and pat=='GgGgGgGG'
event(S,'HIT_bells','LeftSingle');assert heard(S,'Bell',1)==1;print('second press rings again, signs stay lit')
tick(S,60);assert lit(S)==(True,True,True,False,False)
S['L:BUS_DoorTarget']=1.;tick(S,.1);assert lit(S)==(False,)*5;print('doors start to open: everything resets')
tick(S,3);event(S,'HIT_bells','LeftSingle');tick(S,.1);assert lit(S)==(False,)*5
S['L:BUS_DoorTarget']=0.;tick(S,4);assert lit(S)==(False,)*5
event(S,'HIT_bell_chair','LeftSingle');assert heard(S,'BellChair',1)==1 and lit(S)==(True,True,False,False,True);event(S,'HIT_bells','LeftSingle');tick(S,4);assert lit(S)==(True,True,True,False,True);print('wheelchair bell: its own sound and symbol, both can be lit together')
S['A:ELECTRICAL MASTER BATTERY:1']=0.;tick(S,.1);assert lit(S)==(False,)*5;event(S,'HIT_bells','LeftSingle');assert heard(S,'Bell',1)==0;print('master switch off: dark and silent')
# ---- doorway barrier, from the exported model: shut it closes the doorway, open it is inside the side wall and leaves the full width clear
import json,struct
g=json.load(open(C+'/model/BUS_E200MMC_LOD0.gltf'));bf=open(C+'/model/'+g['buffers'][0]['uri'],'rb').read();ix={n.get('name'):i for i,n in enumerate(g['nodes'])}
def data(i):
  A=g['accessors'][i];b=g['bufferViews'][A['bufferView']];n={'SCALAR':1,'VEC3':3,'VEC4':4}[A['type']];assert A['componentType']==5126;return [struct.unpack_from('<%df'%n,bf,b.get('byteOffset',0)+A.get('byteOffset',0)+k*b.get('byteStride',4*n)) for k in range(A['count'])]
def span(name):   # lengthways, forward positive, at rest
  A=g['accessors'][g['meshes'][g['nodes'][ix[name]]['mesh']]['primitives'][0]['attributes']['POSITION']];o_=0;k=ix[name]
  while k is not None: o_+=g['nodes'][k].get('translation',[0,0,0])[2];k=next((i for i,n in enumerate(g['nodes']) if k in n.get('children',[])),None)
  return A['min'][2]+o_,A['max'][2]+o_
an=next(a for a in g['animations'] if a['name']=='doorway_barrier');ch=an['channels'];assert len(ch)==1 and g['nodes'][ch[0]['target']['node']]['name']=='piv_doorway_barrier'
mv=data(an['samplers'][ch[0]['sampler']]['output']);move=mv[-1][2]-mv[0][2];shut=span('COL_doorway');wall=span('COL_left')
print(f'doorway barrier: shut {shut[0]:.2f} to {shut[1]:.2f} m, slides {move:.2f} m, open {shut[0]+move:.2f} to {shut[1]+move:.2f} m, side wall {wall[0]:.2f} to {wall[1]:.2f} m')
assert shut[0]<=3.43 and shut[1]>=4.75 and shut[1]+move<=wall[1] and shut[0]+move>=wall[0]
code=html.unescape(re.search(r'<ANIM_NAME>doorway_barrier</ANIM_NAME>\s*<ANIM_CODE>(.*?)</ANIM_CODE>',ext_,re.S).group(1))
print('  doors 0/20/40/60/100% open, barrier back',[run(tok(code),{'L:BUS_DoorPos':float(p)})[-1] for p in(0,20,40,60,100)])
# ---- getting out: every name the seat set-up uses must exist where it should
def cfg(p): return open(p,encoding='utf-8').read()
gph=cfg(C+'/navigation_graph/navigation_graph_pilot.cfg');root=C.split('/SimObjects/')[0]+'/SimObjects/AirplaneParts/Private_Enviro200MMC_Seat';sim=cfg(root+'/sim.cfg');st_=cfg(root+'/navigation_graph/navigation_graph_seat_bus.cfg');val=lambda k,s:re.findall(r'(?mi)^'+k+r' *= *(.+?) *$',s)
assert val('interactiveObject',gph)==val('title',sim) and os.path.exists(root+'/navigation_graph/'+val('graph',sim)[0]) and os.path.exists(root+'/model/model.cfg')
assert re.findall(r'TAG_TELEPORT:(\w+)',st_)==['SPAWN_EXTERIOR','SPAWN_EXTERIOR_SECOND'] and sorted(val('tag',gph))==['PILOT_SEAT','SPAWN_EXTERIOR','SPAWN_EXTERIOR_SECOND'] and val('massSection',gph)==val('name',gph)[-1:]
assert sorted(val('nodes',gph)[0].split(', '))==sorted(val('name',gph)[:3]) and val('stationLoadName',gph)[0] in cfg(C+'/config/flight_model.cfg') and 'massSections' not in gph
faces=lambda x,y,z,w:(round(2*(x*z+w*y),2),round(1-2*(x*x+y*y),2))
for f_ in('LOD0','LOD1','LOD2','INT_LOD0','INT_LOD1'):
  h_=json.load(open(C+f'/model/BUS_E200MMC_{f_}.gltf'))
  for i,n_ in enumerate(val('modelNode',gph)):
    q=[n for n in h_['nodes'] if n.get('name')==n_];assert len(q)==1,(f_,n_);T_=q[0]['translation'];P_=[float(v)*.3048 for v in val('pos',gph)[i].split(',')];assert max(abs(T_[0]+P_[0]),abs(T_[1]-P_[1]),abs(T_[2]-P_[2]))<.002
    if f_=='INT_LOD0': print('driver point',n_,'left, up, forward',[round(T_[0],2),round(T_[1]+.969375,2),round(T_[2],2)],'faces (left, forward)',faces(*q[0].get('rotation',(0,0,0,1))))
pk=cfg(paths.WORK+'/Enviro200MMC_Project/PackageDefinitions/private-aircraft-enviro200mmc.xml');assert 'AirplaneParts\\Private_Enviro200MMC_Seat' in pk;ET.fromstring(pk);tr_=re.findall(r'VARIABLE_TRIGGER:(\w+)',st_);assert tr_==['ENTER_AIRCRAFT','EXIT_AIRCRAFT','EXIT_AIRCRAFT_SECOND'] and all('L:1:'+v+',' in int_+ext_ for v in(tr_[0],tr_[2]))
print('seat, exit points, cab door and package entry all agree')
