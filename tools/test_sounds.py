"""Runs the sound triggers through a pretend drive, and mixes the engine loops through a rev sweep to check for gaps."""
import sys,os,re,wave
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import paths,sounds,xml.etree.ElementTree as ET
src=open(os.path.join(paths.REPO,'tools','check_package.py')).read()
ns={};exec('import re,math\n'+src[src.index('def tok'):src.index('EVENTS=')],ns)
run,tok=ns['run'],ns['tok']
BLINK='(L:BUS_Hazard, bool) (L:BUS_Signal, number) 0 > or (E:SIMULATION TIME, second) 0.75 % 0.375 < and (A:ELECTRICAL MASTER BATTERY, bool) and'
first,code=sounds.triggers(BLINK);S={'A:BRAKE PARKING POSITION':1.,'L:BUS_DoorPos':0.};run(tok(first),S)
steps=[(2,{}),(1,{'A:ELECTRICAL MASTER BATTERY':1.}),(1,{'A:GENERAL ENG STARTER:1':1.}),(1,{'A:GENERAL ENG STARTER:1':0.,'A:GENERAL ENG COMBUSTION:1':1.,'L:BUS_RPM':660.}),(1,{'L:BUS_LightMode':1.}),
 (1.5,{'L:BUS_DoorTarget':1.,'L:BUS_DoorPos':50.}),(.5,{'L:BUS_DoorPos':100.}),(1,{'L:BUS_DoorTarget':0.,'L:BUS_DoorPos':50.}),(.5,{'L:BUS_DoorPos':0.}),(2.2,{'L:BUS_Signal':2.}),(.5,{'L:BUS_Signal':0.}),
 (1,{'L:BUS_Selector':1.,'L:BUS_Gear':3.}),(1,{'A:BRAKE PARKING POSITION':0.}),(1,{'L:BUS_v':10.,'L:BUS_RPM':1500.}),(1,{'A:BRAKE LEFT POSITION':.3}),(1,{'L:BUS_v':0.,'A:BRAKE LEFT POSITION':0.}),(1,{'A:BRAKE PARKING POSITION':1.}),(1,{'L:BUS_Selector':0.}),(1,{'A:GENERAL ENG COMBUSTION:1':0.,'L:BUS_RPM':0.})]
t=0.;was={}
for d,ch in steps:
  S.update(ch);heard=[]
  for _ in range(round(d*20)):
    t+=.05;S['E:SIMULATION TIME']=t;assert not run(tok(code),S)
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
